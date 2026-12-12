"""Request and response models (validated by Pydantic)."""
from __future__ import annotations

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class InvoiceLine(BaseModel):
    item_code: str = Field(min_length=1)
    description: str = ""
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)


class InvoiceIn(BaseModel):
    vendor_id: str = Field(min_length=1)
    invoice_number: str = Field(min_length=1)
    invoice_date: date
    po_number: Optional[str] = None
    currency: str = "CAD"
    lines: list[InvoiceLine] = Field(min_length=1)
    # Optional: if supplied they are checked against the calculated values
    subtotal: Optional[float] = None
    tax: Optional[float] = None
    total: Optional[float] = None


class ApproveIn(BaseModel):
    approver_role: str
    approver_name: str = "demo.user"


class ReleaseIn(BaseModel):
    reason: str = Field(min_length=5)


class ExceptionItem(BaseModel):
    code: str
    severity: str  # BLOCK | HOLD
    message: str
