"""Invoice workflow: run all checks, set status, approve, release, pay."""
from __future__ import annotations

import json
from datetime import date

from app import config, db, rules

# Status flow:
#   new invoice -> REJECTED (blocking exception)
#               -> ON_HOLD (any hold exception) -> release -> PENDING_APPROVAL
#               -> PENDING_APPROVAL -> approve -> APPROVED -> payment run -> PAID


class WorkflowError(Exception):
    def __init__(self, message: str, status_code: int = 409):
        super().__init__(message)
        self.status_code = status_code


def _load_po(conn, po_number):
    if not po_number:
        return None, []
    row = conn.execute("SELECT * FROM purchase_orders WHERE po_number = ?", (po_number,)).fetchone()
    if row is None:
        return None, []
    po = {"po_number": row["po_number"], "vendor_id": row["vendor_id"], "lines": json.loads(row["lines"])}
    receipts = [
        {"grn_number": r["grn_number"], "lines": json.loads(r["lines"])}
        for r in conn.execute("SELECT * FROM goods_receipts WHERE po_number = ?", (po_number,))
    ]
    return po, receipts


def _already_invoiced(conn, po_number) -> dict[str, float]:
    totals: dict[str, float] = {}
    if not po_number:
        return totals
    for row in conn.execute(
        "SELECT lines FROM invoices WHERE po_number = ? AND status != 'REJECTED'", (po_number,)
    ):
        for line in json.loads(row["lines"]):
            totals[line["item_code"]] = totals.get(line["item_code"], 0) + line["quantity"]
    return totals


def create_invoice(data: dict, source: str = "api", engine: str | None = None) -> dict:
    """data: validated invoice dict (invoice_date as a date object)."""
    lines = [dict(l) for l in data["lines"]]
    subtotal, tax, total = rules.calculate_totals(lines)
    invoice = {**data, "lines": lines}

    with db.get_conn() as conn:
        if conn.execute("SELECT 1 FROM vendors WHERE vendor_id = ?", (data["vendor_id"],)).fetchone() is None:
            raise WorkflowError(f"Unknown vendor {data['vendor_id']}", 422)

        po, receipts = _load_po(conn, data.get("po_number"))
        previous = [
            dict(r) for r in conn.execute(
                "SELECT id, invoice_number, invoice_date, total FROM invoices "
                "WHERE vendor_id = ? AND status != 'REJECTED'", (data["vendor_id"],))
        ]
        history = [
            r["total"] for r in conn.execute(
                "SELECT total FROM invoices WHERE vendor_id = ? AND status = 'PAID'", (data["vendor_id"],))
        ]

        exceptions = []
        exceptions += rules.check_totals(data, lines)
        exceptions += rules.check_duplicates({**invoice, "total": total}, previous)
        exceptions += rules.three_way_match(invoice, po, receipts, _already_invoiced(conn, data.get("po_number")))
        exceptions += rules.check_amount_anomaly(total, history)
        exceptions += rules.check_dates(data["invoice_date"])

        if any(e["severity"] == "BLOCK" for e in exceptions):
            status = "REJECTED"
        elif exceptions:
            status = "ON_HOLD"
        else:
            status = "PENDING_APPROVAL"

        cur = conn.execute(
            """INSERT INTO invoices (vendor_id, invoice_number, invoice_date, po_number, currency, lines,
               subtotal, tax, total, status, approval_level, exceptions, source, extraction_engine)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (data["vendor_id"], data["invoice_number"], data["invoice_date"].isoformat(),
             data.get("po_number"), data.get("currency", "CAD"), json.dumps(lines),
             subtotal, tax, total, status, rules.approval_level(total), json.dumps(exceptions),
             source, engine),
        )
        invoice_id = cur.lastrowid
    return get_invoice(invoice_id)


def get_invoice(invoice_id: int) -> dict:
    with db.get_conn() as conn:
        row = conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,)).fetchone()
    if row is None:
        raise WorkflowError(f"Invoice {invoice_id} not found", 404)
    return db.row_to_invoice(row)


def list_invoices(status: str | None = None) -> list[dict]:
    query = "SELECT * FROM invoices WHERE source != 'history'"
    params: tuple = ()
    if status:
        query += " AND status = ?"
        params = (status,)
    with db.get_conn() as conn:
        rows = conn.execute(query + " ORDER BY id DESC", params).fetchall()
    return [db.row_to_invoice(r) for r in rows]


def approve(invoice_id: int, role: str, name: str) -> dict:
    invoice = get_invoice(invoice_id)
    if invoice["status"] != "PENDING_APPROVAL":
        raise WorkflowError(f"Only PENDING_APPROVAL invoices can be approved (status is {invoice['status']})")
    if role not in config.ROLE_RANK:
        raise WorkflowError(f"Unknown approver role {role}", 422)
    if config.ROLE_RANK[role] < config.ROLE_RANK[invoice["approval_level"]]:
        raise WorkflowError(
            f"{role} cannot approve {invoice['total']:.2f}; requires {invoice['approval_level']} or higher", 403)
    with db.get_conn() as conn:
        conn.execute("UPDATE invoices SET status = 'APPROVED', approved_by = ? WHERE id = ?",
                     (f"{name} ({role})", invoice_id))
    return get_invoice(invoice_id)


def release_hold(invoice_id: int, reason: str) -> dict:
    invoice = get_invoice(invoice_id)
    if invoice["status"] != "ON_HOLD":
        raise WorkflowError(f"Only ON_HOLD invoices can be released (status is {invoice['status']})")
    with db.get_conn() as conn:
        conn.execute("UPDATE invoices SET status = 'PENDING_APPROVAL', hold_release_reason = ? WHERE id = ?",
                     (reason, invoice_id))
    return get_invoice(invoice_id)


def reject(invoice_id: int) -> dict:
    invoice = get_invoice(invoice_id)
    if invoice["status"] in {"PAID", "REJECTED"}:
        raise WorkflowError(f"Invoice is already {invoice['status']}")
    with db.get_conn() as conn:
        conn.execute("UPDATE invoices SET status = 'REJECTED' WHERE id = ?", (invoice_id,))
    return get_invoice(invoice_id)


def run_payments() -> dict:
    """Pay every APPROVED invoice in one payment run."""
    with db.get_conn() as conn:
        rows = conn.execute("SELECT id, total FROM invoices WHERE status = 'APPROVED'").fetchall()
        total_paid = round(sum(r["total"] for r in rows), 2)
        cur = conn.execute("INSERT INTO payment_runs (run_date, invoice_count, total_paid) VALUES (?, ?, ?)",
                           (date.today().isoformat(), len(rows), total_paid))
        run_id = cur.lastrowid
        conn.executemany("UPDATE invoices SET status = 'PAID', payment_run_id = ? WHERE id = ?",
                         [(run_id, r["id"]) for r in rows])
    return {"run_id": run_id, "paid_count": len(rows), "total_paid": total_paid,
            "invoice_ids": [r["id"] for r in rows]}


def dashboard_counts() -> dict:
    with db.get_conn() as conn:
        rows = conn.execute(
            "SELECT status, COUNT(*) AS n, ROUND(SUM(total), 2) AS amount FROM invoices "
            "WHERE source != 'history' GROUP BY status").fetchall()
    return {r["status"]: {"count": r["n"], "amount": r["amount"]} for r in rows}
