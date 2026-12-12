"""Accounts Payable business rules.

Each check returns a list of exceptions: {"code", "severity", "message"}.
  BLOCK -> invoice is rejected (e.g. exact duplicate)
  HOLD  -> invoice is put on hold for an AP analyst to review
"""
from __future__ import annotations

import re
import statistics
from datetime import date, timedelta

from app import config


def _exc(code: str, severity: str, message: str) -> dict:
    return {"code": code, "severity": severity, "message": message}


def normalize_invoice_number(number: str) -> str:
    """'INV-000123', 'inv 123' and 'INV123' all normalise to 'INV123'."""
    cleaned = re.sub(r"[^A-Za-z0-9]", "", number or "").upper()
    letters = re.match(r"^[A-Z]*", cleaned).group(0)
    digits = cleaned[len(letters):].lstrip("0")
    return letters + digits


def calculate_totals(lines: list[dict]) -> tuple[float, float, float]:
    subtotal = round(sum(l["quantity"] * l["unit_price"] for l in lines), 2)
    tax = round(subtotal * config.TAX_RATE, 2)
    return subtotal, tax, round(subtotal + tax, 2)


def check_totals(invoice: dict, lines: list[dict]) -> list[dict]:
    """Compare totals printed on the invoice with what the lines add up to."""
    subtotal, tax, total = calculate_totals(lines)
    found = []
    tol = config.AMOUNT_TOLERANCE
    if invoice.get("subtotal") is not None and abs(invoice["subtotal"] - subtotal) > tol:
        found.append(_exc("SUBTOTAL_MISMATCH", "HOLD",
                          f"Invoice subtotal {invoice['subtotal']:.2f} does not equal line total {subtotal:.2f}"))
    if invoice.get("tax") is not None and abs(invoice["tax"] - tax) > tol:
        found.append(_exc("TAX_MISMATCH", "HOLD",
                          f"Invoice tax {invoice['tax']:.2f} does not equal expected {tax:.2f} "
                          f"({config.TAX_RATE:.0%})"))
    if invoice.get("total") is not None and abs(invoice["total"] - total) > tol:
        found.append(_exc("TOTAL_MISMATCH", "HOLD",
                          f"Invoice total {invoice['total']:.2f} does not equal expected {total:.2f}"))
    return found


def three_way_match(invoice: dict, po: dict | None, receipts: list[dict],
                    already_invoiced: dict[str, float]) -> list[dict]:
    """Match invoice lines to the purchase order (price) and goods receipts (quantity).

    already_invoiced: quantity per item already billed on earlier, non-rejected invoices for this PO.
    """
    if not invoice.get("po_number"):
        return [_exc("PO_MISSING", "HOLD", "Invoice has no PO number (non-PO invoice needs manual review)")]
    if po is None:
        return [_exc("PO_NOT_FOUND", "HOLD", f"PO {invoice['po_number']} does not exist")]

    found = []
    if po["vendor_id"] != invoice["vendor_id"]:
        found.append(_exc("VENDOR_MISMATCH", "HOLD",
                          f"PO {po['po_number']} belongs to vendor {po['vendor_id']}, "
                          f"not {invoice['vendor_id']}"))

    po_lines = {l["item_code"]: l for l in po["lines"]}
    received: dict[str, float] = {}
    for grn in receipts:
        for l in grn["lines"]:
            received[l["item_code"]] = received.get(l["item_code"], 0) + l["quantity_received"]

    for line in invoice["lines"]:
        code = line["item_code"]
        po_line = po_lines.get(code)
        if po_line is None:
            found.append(_exc("ITEM_NOT_ON_PO", "HOLD", f"Item {code} is not on PO {po['po_number']}"))
            continue

        # Price check (invoice vs PO) with percentage tolerance
        po_price = po_line["unit_price"]
        if po_price > 0:
            variance_pct = (line["unit_price"] - po_price) / po_price * 100
            if abs(variance_pct) > config.PRICE_TOLERANCE_PCT + 1e-9:
                found.append(_exc("PRICE_VARIANCE", "HOLD",
                                  f"{code}: invoiced at {line['unit_price']:.2f}, PO price {po_price:.2f} "
                                  f"({variance_pct:+.2f}%, tolerance {config.PRICE_TOLERANCE_PCT}%)"))

        # Quantity check (cumulative invoiced vs received)
        billed = already_invoiced.get(code, 0) + line["quantity"]
        got = received.get(code, 0)
        if billed > got + 1e-9:
            found.append(_exc("QTY_EXCEEDS_RECEIPT", "HOLD",
                              f"{code}: billed {billed:g} in total but only {got:g} received"))
    return found


def check_duplicates(invoice: dict, existing: list[dict]) -> list[dict]:
    """existing: earlier invoices from the same vendor that were not rejected."""
    found = []
    number = normalize_invoice_number(invoice["invoice_number"])
    inv_date = invoice["invoice_date"]
    for other in existing:
        if normalize_invoice_number(other["invoice_number"]) == number:
            return [_exc("DUPLICATE_INVOICE", "BLOCK",
                         f"Invoice number matches existing invoice #{other['id']} "
                         f"({other['invoice_number']})")]
        other_date = date.fromisoformat(other["invoice_date"])
        same_amount = abs(other["total"] - invoice["total"]) <= config.AMOUNT_TOLERANCE
        if same_amount and abs((inv_date - other_date).days) <= config.DUPLICATE_WINDOW_DAYS:
            found.append(_exc("POSSIBLE_DUPLICATE", "HOLD",
                              f"Same amount {invoice['total']:.2f} as invoice #{other['id']} "
                              f"within {config.DUPLICATE_WINDOW_DAYS} days"))
    return found


def check_amount_anomaly(total: float, history_totals: list[float]) -> list[dict]:
    """Statistical outlier check: flag totals far above this vendor's normal invoices."""
    if len(history_totals) < config.ANOMALY_MIN_HISTORY:
        return []
    mean = statistics.mean(history_totals)
    stdev = max(statistics.pstdev(history_totals), 0.05 * mean)  # floor avoids tiny-stdev false alarms
    z = (total - mean) / stdev
    if z > config.ANOMALY_Z_THRESHOLD:
        return [_exc("AMOUNT_ANOMALY", "HOLD",
                     f"Total {total:.2f} is {z:.1f} standard deviations above this vendor's "
                     f"average of {mean:.2f}")]
    return []


def check_dates(invoice_date: date, today: date | None = None) -> list[dict]:
    today = today or date.today()
    if invoice_date > today:
        return [_exc("FUTURE_DATED", "HOLD", f"Invoice date {invoice_date} is in the future")]
    if invoice_date < today - timedelta(days=365):
        return [_exc("STALE_INVOICE", "HOLD", f"Invoice date {invoice_date} is more than a year old")]
    return []


def approval_level(total: float) -> str:
    for limit, role in config.APPROVAL_MATRIX:
        if total <= limit:
            return role
    return "CFO"
