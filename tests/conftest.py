import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pytest

# Must be set before the app is imported
os.environ["APP_ENV"] = "test"
os.environ["LLM_PROVIDER"] = "mock"
os.environ["DB_PATH"] = str(Path(tempfile.gettempdir()) / "ap_pytest.db")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient  # noqa: E402

from app import db  # noqa: E402
from app.main import app  # noqa: E402

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


@pytest.fixture()
def client():
    db.init_db(reset=True)
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def recent_date():
    return (date.today() - timedelta(days=3)).isoformat()


@pytest.fixture()
def make_invoice(recent_date):
    def _make(vendor="V1001", number="INV-T-1", po="PO-50001", lines=None, **extra):
        body = {
            "vendor_id": vendor,
            "invoice_number": number,
            "invoice_date": recent_date,
            "po_number": po,
            "lines": lines or [{"item_code": "STL-100", "description": "Steel rods 10mm",
                                "quantity": 100, "unit_price": 12.50}],
        }
        body.update(extra)
        return body
    return _make


def codes(invoice: dict) -> set[str]:
    return {e["code"] for e in invoice["exceptions"]}
