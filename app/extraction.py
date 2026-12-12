"""Invoice data extraction from PDF files.

Two engines:
  rules - regular expressions tuned to common invoice layouts (fast, offline, deterministic)
  llm   - a language model reads the invoice text and returns JSON (handles unfamiliar layouts)

The LLM engine falls back to the rules engine if the model is unavailable or returns bad JSON,
so the app keeps working when AI is switched off.
"""
from __future__ import annotations

import io
import re
from datetime import datetime

import pdfplumber

from app import llm

FIELDS = ["vendor_id", "invoice_number", "invoice_date", "po_number", "currency",
          "subtotal", "tax", "total", "lines"]

DATE_FORMATS = ["%Y-%m-%d", "%b %d, %Y", "%d-%b-%Y", "%B %d, %Y", "%d %B %Y"]

# [ \t] instead of \s so a label never matches across two lines
_SEP = r"[ \t]*[:#]?[ \t]*"
_AMOUNT = r"\$?[ \t]*([\d,]+\.\d{2})"
LABELS = {
    "vendor_id": r"\b(?:Vendor[ \t]*ID|Supplier[ \t]*(?:ID|No\.?|Number))" + _SEP + r"(V\d{4})\b",
    "invoice_number": r"\b(?:Invoice[ \t]*(?:Number|No\.?|#)|Inv\.?[ \t]*No\.?)" + _SEP + r"([A-Z0-9][A-Z0-9\-/]*)",
    "invoice_date": r"\b(?:Invoice[ \t]*Date|Date[ \t]*of[ \t]*Issue|Dated)" + _SEP + r"([^\n]+?)[ \t]*$",
    "po_number": r"\b(?:PO[ \t]*(?:Number|No\.?|#)|Purchase[ \t]*Order|Your[ \t]*Order)" + _SEP + r"(PO-\d+)",
    "currency": r"\bCurrency" + _SEP + r"([A-Z]{3})\b",
    "subtotal": r"\b(?:Subtotal|Sub-total|Net[ \t]*Amount)" + _SEP + _AMOUNT,
    "tax": r"\b(?:GST/HST|HST|GST|Tax)(?:[ \t]*\(\d+(?:\.\d+)?%\))?" + _SEP + _AMOUNT,
    "total": r"\b(?:Total[ \t]*Due|Amount[ \t]*Due|Invoice[ \t]*Total|Balance[ \t]*Due)" + _SEP + _AMOUNT,
}

LINE_RE = re.compile(
    r"^([A-Z]{2,4}-\d{3})\s+(.+?)\s+(\d+(?:\.\d+)?)\s+\$?([\d,]+\.\d{2})\s+\$?([\d,]+\.\d{2})\s*$"
)

LLM_SYSTEM_PROMPT = """You extract data from supplier invoices for an Accounts Payable team.
Return ONLY a JSON object with these keys:
vendor_id (like V1001), invoice_number, invoice_date (YYYY-MM-DD), po_number (like PO-50001),
currency (3 letters), subtotal (number), tax (number), total (number),
lines (list of {item_code, description, quantity, unit_price}).
Use null for anything not on the invoice. Never guess numbers."""


def pdf_to_text(pdf_bytes: bytes) -> str:
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        return "\n".join(page.extract_text() or "" for page in pdf.pages)


def _money(value: str | None) -> float | None:
    if value is None:
        return None
    return float(value.replace(",", "").replace("$", ""))


def parse_date(value: str | None) -> str | None:
    if not value:
        return None
    value = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def extract_with_rules(text: str) -> dict:
    result: dict = {}
    for field, pattern in LABELS.items():
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        result[field] = match.group(1).strip() if match else None
    result["invoice_date"] = parse_date(result["invoice_date"])
    for field in ("subtotal", "tax", "total"):
        result[field] = _money(result[field])
    if result["invoice_number"]:
        result["invoice_number"] = result["invoice_number"].upper()
    result["currency"] = (result["currency"] or "CAD").upper()

    lines = []
    for raw in text.splitlines():
        match = LINE_RE.match(raw.strip())
        if match:
            lines.append({
                "item_code": match.group(1),
                "description": match.group(2).strip(),
                "quantity": float(match.group(3)),
                "unit_price": _money(match.group(4)),
            })
    result["lines"] = lines
    return result


def extract_with_llm(text: str) -> dict:
    reply = llm.chat(LLM_SYSTEM_PROMPT, f"Invoice text:\n\n{text}")
    data = llm.extract_json(reply)
    data["invoice_date"] = parse_date(data.get("invoice_date")) or data.get("invoice_date")
    for field in ("subtotal", "tax", "total"):
        if isinstance(data.get(field), str):
            data[field] = _money(data[field])
    data["lines"] = [
        {
            "item_code": str(l.get("item_code", "")).strip(),
            "description": str(l.get("description", "")).strip(),
            "quantity": float(l.get("quantity") or 0),
            "unit_price": float(str(l.get("unit_price") or 0).replace(",", "").replace("$", "")),
        }
        for l in (data.get("lines") or [])
    ]
    return {field: data.get(field) for field in FIELDS}


def extract(text: str) -> tuple[dict, str]:
    """Return (fields, engine_used)."""
    if llm.is_enabled():
        try:
            return extract_with_llm(text), "llm"
        except Exception:  # model offline, timeout, bad JSON -> fall back safely
            pass
    return extract_with_rules(text), "rules"


def missing_fields(data: dict) -> list[str]:
    required = ["vendor_id", "invoice_number", "invoice_date", "lines"]
    return [f for f in required if not data.get(f)]
