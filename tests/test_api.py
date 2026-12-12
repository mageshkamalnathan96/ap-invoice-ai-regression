"""API regression tests: full invoice workflow through HTTP."""
import pytest

from tests.conftest import SAMPLES, codes

pytestmark = pytest.mark.regression


@pytest.mark.smoke
def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "UP"


@pytest.mark.smoke
def test_clean_invoice_goes_to_approval(client, make_invoice):
    r = client.post("/api/invoices", json=make_invoice())
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "PENDING_APPROVAL"
    assert body["exceptions"] == []
    assert body["total"] == 1412.50  # 1,250.00 + 13% HST
    assert body["approval_level"] == "AP_CLERK"


def test_price_variance_puts_invoice_on_hold(client, make_invoice):
    lines = [{"item_code": "STL-100", "quantity": 100, "unit_price": 13.00}]  # +4%
    body = client.post("/api/invoices", json=make_invoice(lines=lines)).json()
    assert body["status"] == "ON_HOLD"
    assert codes(body) == {"PRICE_VARIANCE"}


def test_exact_duplicate_is_rejected(client, make_invoice):
    client.post("/api/invoices", json=make_invoice(number="INV-0777"))
    lines = [{"item_code": "STL-200", "quantity": 1, "unit_price": 85.00}]
    body = client.post("/api/invoices", json=make_invoice(number="inv 777", lines=lines)).json()
    assert body["status"] == "REJECTED"
    assert "DUPLICATE_INVOICE" in codes(body)


def test_over_billing_across_two_invoices(client, make_invoice):
    first = [{"item_code": "STL-100", "quantity": 60, "unit_price": 12.50}]
    second = [{"item_code": "STL-100", "quantity": 50, "unit_price": 12.50}]
    client.post("/api/invoices", json=make_invoice(number="A-1", lines=first))
    body = client.post("/api/invoices", json=make_invoice(number="A-2", lines=second)).json()
    assert "QTY_EXCEEDS_RECEIPT" in codes(body)


def test_amount_anomaly_for_unusually_large_invoice(client, make_invoice):
    lines = [{"item_code": "STL-100", "quantity": 100, "unit_price": 12.50},
             {"item_code": "STL-200", "quantity": 20, "unit_price": 85.00}]
    body = client.post("/api/invoices", json=make_invoice(lines=lines)).json()
    assert body["total"] == 3333.50
    assert "AMOUNT_ANOMALY" in codes(body)


def test_wrong_printed_tax_is_held(client, make_invoice):
    body = client.post("/api/invoices", json=make_invoice(tax=200.00)).json()
    assert "TAX_MISMATCH" in codes(body)


def test_unknown_vendor_returns_422(client, make_invoice):
    r = client.post("/api/invoices", json=make_invoice(vendor="V9999"))
    assert r.status_code == 422


@pytest.mark.parametrize("field,value", [("lines", []), ("invoice_date", "not-a-date"), ("vendor_id", "")])
def test_invalid_payload_returns_422(client, make_invoice, field, value):
    body = make_invoice()
    body[field] = value
    assert client.post("/api/invoices", json=body).status_code == 422


@pytest.mark.parametrize("po,lines,level", [
    ("PO-50003", [{"item_code": "IT-500", "quantity": 1, "unit_price": 1450}], "AP_CLERK"),
    ("PO-50003", [{"item_code": "IT-500", "quantity": 10, "unit_price": 1450}], "AP_MANAGER"),
    ("PO-50003", [{"item_code": "IT-500", "quantity": 20, "unit_price": 1450},
                  {"item_code": "IT-510", "quantity": 20, "unit_price": 210}], "FINANCE_DIRECTOR"),
    ("PO-50006", [{"item_code": "IT-600", "quantity": 10, "unit_price": 9500}], "CFO"),
])
def test_approval_routing(client, make_invoice, po, lines, level):
    body = client.post("/api/invoices", json=make_invoice(vendor="V1003", po=po, lines=lines)).json()
    assert body["approval_level"] == level


def test_approver_without_authority_gets_403(client, make_invoice):
    lines = [{"item_code": "IT-500", "quantity": 10, "unit_price": 1450}]
    inv = client.post("/api/invoices", json=make_invoice(vendor="V1003", po="PO-50003", lines=lines)).json()
    r = client.post(f"/api/invoices/{inv['id']}/approve", json={"approver_role": "AP_CLERK"})
    assert r.status_code == 403


def test_end_to_end_hold_release_approve_pay(client, make_invoice):
    lines = [{"item_code": "STL-100", "quantity": 100, "unit_price": 13.00}]
    inv = client.post("/api/invoices", json=make_invoice(lines=lines)).json()
    assert inv["status"] == "ON_HOLD"

    # A held invoice cannot be approved
    r = client.post(f"/api/invoices/{inv['id']}/approve", json={"approver_role": "CFO"})
    assert r.status_code == 409

    r = client.post(f"/api/invoices/{inv['id']}/release", json={"reason": "Vendor price increase confirmed by buyer"})
    assert r.json()["status"] == "PENDING_APPROVAL"

    r = client.post(f"/api/invoices/{inv['id']}/approve", json={"approver_role": "AP_CLERK"})
    assert r.json()["status"] == "APPROVED"

    run = client.post("/api/payment-runs").json()
    assert run["paid_count"] == 1
    assert run["total_paid"] == inv["total"]
    assert client.get(f"/api/invoices/{inv['id']}").json()["status"] == "PAID"

    # Nothing left to pay
    assert client.post("/api/payment-runs").json()["paid_count"] == 0


def test_upload_valid_pdf(client):
    with open(SAMPLES / "valid_invoice.pdf", "rb") as f:
        r = client.post("/api/invoices/upload", files={"file": ("valid_invoice.pdf", f, "application/pdf")})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["source"] == "pdf"
    assert body["extraction_engine"] == "rules"
    assert body["invoice_number"] == "INV-UI-1001"
    assert body["status"] == "PENDING_APPROVAL"


@pytest.mark.parametrize("sample,expected_code", [
    ("price_variance_invoice.pdf", "PRICE_VARIANCE"),
    ("over_billed_invoice.pdf", "QTY_EXCEEDS_RECEIPT"),
])
def test_upload_pdf_with_exception(client, sample, expected_code):
    with open(SAMPLES / sample, "rb") as f:
        body = client.post("/api/invoices/upload", files={"file": (sample, f, "application/pdf")}).json()
    assert body["status"] == "ON_HOLD"
    assert expected_code in codes(body)


def test_upload_non_pdf_is_refused(client):
    r = client.post("/api/invoices/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert r.status_code == 415


def test_ui_pages_render(client, make_invoice):
    inv = client.post("/api/invoices", json=make_invoice()).json()
    assert "Invoice queue" in client.get("/").text
    assert 'data-testid="invoice-status">PENDING_APPROVAL' in client.get(f"/invoices/{inv['id']}").text
