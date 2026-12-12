"""Generate fictional supplier invoice PDFs.

Creates:
  data/golden/*.pdf + data/golden/labels.json  -> labelled set used to measure extraction accuracy
  data/samples/*.pdf                           -> fixed invoices used by UI and API regression tests

Invoices use four different layouts on purpose, so the extractor is tested on label and
date-format variations like real supplier invoices. Layout D hides the vendor ID inside the
vendor name line, which the rules engine is expected to miss (an AI model can read it).

Run:  python -m data.generate_invoices
"""
from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

from app.db import PURCHASE_ORDERS, VENDORS

ROOT = Path(__file__).resolve().parent
TAX = 0.13
VENDOR_NAMES = {v[0]: v[1] for v in VENDORS}

LAYOUTS = {
    "A": dict(num="Invoice Number:", date="Invoice Date:", po="PO Number:", vendor="Vendor ID:",
              sub="Subtotal:", tax="HST (13%):", total="Total Due:", datefmt="%Y-%m-%d"),
    "B": dict(num="Invoice #", date="Date of Issue:", po="Purchase Order:", vendor="Supplier ID:",
              sub="Sub-total", tax="Tax", total="Amount Due", datefmt="%b %d, %Y"),
    "C": dict(num="Inv No.", date="Dated:", po="Your Order:", vendor="Supplier No.",
              sub="Net Amount", tax="GST/HST", total="Balance Due", datefmt="%d-%b-%Y"),
    "D": dict(num="Invoice No:", date="Invoice Date:", po="PO #", vendor=None,
              sub="Subtotal:", tax="HST:", total="Invoice Total:", datefmt="%d %B %Y"),
}


def money(x: float) -> str:
    return f"{x:,.2f}"


def draw_invoice(path: Path, inv: dict, layout_key: str) -> None:
    L = LAYOUTS[layout_key]
    c = canvas.Canvas(str(path), pagesize=LETTER)
    y = 740
    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, "INVOICE")
    c.setFont("Helvetica", 10)
    y -= 24
    if L["vendor"]:
        c.drawString(50, y, VENDOR_NAMES[inv["vendor_id"]]); y -= 14
        c.drawString(50, y, f"{L['vendor']} {inv['vendor_id']}"); y -= 14
    else:
        c.drawString(50, y, f"From: {VENDOR_NAMES[inv['vendor_id']]} (account {inv['vendor_id']})"); y -= 14
    c.drawString(50, y, "Bill to: Maple Ridge Distribution Inc., Mississauga, ON"); y -= 22
    c.drawString(50, y, f"{L['num']} {inv['invoice_number']}"); y -= 14
    c.drawString(50, y, f"{L['date']} {date.fromisoformat(inv['invoice_date']).strftime(L['datefmt'])}"); y -= 14
    c.drawString(50, y, f"{L['po']} {inv['po_number']}"); y -= 14
    c.drawString(50, y, f"Currency: {inv['currency']}"); y -= 26

    c.setFont("Helvetica-Bold", 10)
    for x, h in [(50, "Item"), (130, "Description"), (330, "Qty"), (390, "Unit Price"), (480, "Amount")]:
        c.drawString(x, y, h)
    c.setFont("Helvetica", 10)
    y -= 16
    for line in inv["lines"]:
        amount = line["quantity"] * line["unit_price"]
        c.drawString(50, y, line["item_code"])
        c.drawString(130, y, line["description"])
        c.drawString(330, y, f"{line['quantity']:g}")
        c.drawString(390, y, money(line["unit_price"]))
        c.drawString(480, y, money(amount))
        y -= 14
    y -= 14
    c.drawString(390, y, f"{L['sub']} {money(inv['subtotal'])}"); y -= 14
    c.drawString(390, y, f"{L['tax']} {money(inv['tax'])}"); y -= 14
    c.setFont("Helvetica-Bold", 10)
    c.drawString(390, y, f"{L['total']} ${money(inv['total'])}")
    c.setFont("Helvetica", 8)
    c.drawString(50, 60, "Payment terms: Net 30. Thank you for your business. (Fictional demo document)")
    c.save()


def build_invoice(po_number: str, number: str, inv_date: date, lines: list[tuple]) -> dict:
    vendor = PURCHASE_ORDERS[po_number][0]
    inv_lines = [{"item_code": c, "description": d, "quantity": q, "unit_price": p} for c, d, q, p in lines]
    subtotal = round(sum(l["quantity"] * l["unit_price"] for l in inv_lines), 2)
    tax = round(subtotal * TAX, 2)
    return {"vendor_id": vendor, "invoice_number": number, "invoice_date": inv_date.isoformat(),
            "po_number": po_number, "currency": "CAD", "subtotal": subtotal, "tax": tax,
            "total": round(subtotal + tax, 2), "lines": inv_lines}


def generate_golden(count: int = 60, seed: int = 42) -> None:
    rng = random.Random(seed)
    out = ROOT / "golden"
    out.mkdir(exist_ok=True)
    labels = []
    layout_cycle = ["A", "B", "C", "A", "B", "C", "A", "B", "C", "D"]  # ~10% hard layout
    for i in range(1, count + 1):
        po = rng.choice(list(PURCHASE_ORDERS))
        po_lines = PURCHASE_ORDERS[po][1]
        chosen = rng.sample(po_lines, k=rng.randint(1, len(po_lines)))
        lines = [(c, d, rng.randint(1, int(q)), p) for c, d, q, p in chosen]
        prefix = rng.choice(["INV-2026-", "SI-", "", "NS"])
        number = f"{prefix}{rng.randint(1000, 99999)}"
        inv_date = date(2026, 9, 1) + timedelta(days=rng.randint(0, 90))
        inv = build_invoice(po, number, inv_date, lines)
        layout = layout_cycle[(i - 1) % len(layout_cycle)]
        filename = f"invoice_{i:03d}_{layout}.pdf"
        draw_invoice(out / filename, inv, layout)
        labels.append({"file": filename, "layout": layout, "expected": inv})
    (out / "labels.json").write_text(json.dumps(labels, indent=2))
    print(f"Wrote {count} labelled invoices to {out}")


def generate_samples() -> None:
    """Fixed invoices for regression tests. Dates are relative so they never become 'future' or 'stale'."""
    out = ROOT / "samples"
    out.mkdir(exist_ok=True)
    recent = date.today() - timedelta(days=5)
    samples = {
        # Clean invoice: should pass all checks -> PENDING_APPROVAL / AP_CLERK
        "valid_invoice.pdf": ("A", build_invoice("PO-50001", "INV-UI-1001", recent,
                                                 [("STL-100", "Steel rods 10mm", 100, 12.50)])),
        # 8% over PO price -> ON_HOLD with PRICE_VARIANCE
        "price_variance_invoice.pdf": ("B", build_invoice("PO-50004", "PP-88120", recent,
                                                          [("PKG-002", "Stretch wrap roll", 40, 26.46)])),
        # Bills 10 toner but only 8 received -> ON_HOLD with QTY_EXCEEDS_RECEIPT
        "over_billed_invoice.pdf": ("C", build_invoice("PO-50002", "LOP-55021", recent,
                                                       [("OFF-020", "Toner cartridge", 10, 129.99)])),
    }
    for name, (layout, inv) in samples.items():
        draw_invoice(out / name, inv, layout)
    print(f"Wrote {len(samples)} sample invoices to {out}")


if __name__ == "__main__":
    generate_golden()
    generate_samples()
