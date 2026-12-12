"""FastAPI app: REST API (/api/...) and a simple web UI for AP analysts."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError

from app import config, db, extraction, services
from app.models import ApproveIn, InvoiceIn, ReleaseIn

app = FastAPI(title="Maple Ridge AP Invoice Processing (demo)", version="1.0.0")
templates = Jinja2Templates(directory=str(Path(__file__).parent / "templates"))
db.init_db()


@app.exception_handler(services.WorkflowError)
async def workflow_error_handler(_request: Request, exc: services.WorkflowError):
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


# ----------------------------------------------------------------- API --------
@app.get("/api/health")
def health():
    return {"status": "UP", "llm_provider": config.LLM_PROVIDER, "env": config.APP_ENV}


@app.get("/api/vendors")
def vendors():
    with db.get_conn() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM vendors ORDER BY vendor_id")]


@app.get("/api/purchase-orders/{po_number}")
def purchase_order(po_number: str):
    with db.get_conn() as conn:
        po, receipts = services._load_po(conn, po_number)
    if po is None:
        raise HTTPException(404, f"PO {po_number} not found")
    return {**po, "goods_receipts": receipts}


@app.get("/api/invoices")
def list_invoices(status: str | None = None):
    return services.list_invoices(status)


@app.post("/api/invoices", status_code=201)
def create_invoice(body: InvoiceIn):
    return services.create_invoice(body.model_dump(), source="api")


def _process_pdf(pdf_bytes: bytes) -> dict:
    text = extraction.pdf_to_text(pdf_bytes)
    fields, engine = extraction.extract(text)
    missing = extraction.missing_fields(fields)
    if missing:
        raise HTTPException(422, {"message": "Could not read required fields", "missing": missing,
                                  "extracted": fields, "engine": engine})
    try:
        body = InvoiceIn(**fields)
    except ValidationError as exc:
        raise HTTPException(422, {"message": "Extracted data failed validation",
                                  "errors": exc.errors(include_url=False, include_context=False),
                                  "extracted": fields, "engine": engine})
    return services.create_invoice(body.model_dump(), source="pdf", engine=engine)


@app.post("/api/invoices/upload", status_code=201)
async def upload_invoice(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(415, "Only PDF invoices are supported")
    return _process_pdf(await file.read())


@app.post("/api/extract")
async def extract_only(file: UploadFile = File(...)):
    """Preview what the extractor reads from a PDF without creating an invoice."""
    text = extraction.pdf_to_text(await file.read())
    fields, engine = extraction.extract(text)
    return {"engine": engine, "fields": fields, "missing": extraction.missing_fields(fields)}


@app.get("/api/invoices/{invoice_id}")
def get_invoice(invoice_id: int):
    return services.get_invoice(invoice_id)


@app.post("/api/invoices/{invoice_id}/approve")
def approve(invoice_id: int, body: ApproveIn):
    return services.approve(invoice_id, body.approver_role, body.approver_name)


@app.post("/api/invoices/{invoice_id}/release")
def release(invoice_id: int, body: ReleaseIn):
    return services.release_hold(invoice_id, body.reason)


@app.post("/api/invoices/{invoice_id}/reject")
def reject(invoice_id: int):
    return services.reject(invoice_id)


@app.post("/api/payment-runs")
def payment_run():
    return services.run_payments()


@app.post("/api/admin/reset")
def reset():
    """Reset demo data. Only available when APP_ENV=test (used by automated tests)."""
    if config.APP_ENV != "test":
        raise HTTPException(403, "Reset is only allowed when APP_ENV=test")
    db.init_db(reset=True)
    return {"status": "reset"}


# ------------------------------------------------------------------ UI --------
@app.get("/", response_class=HTMLResponse)
def ui_home(request: Request, status: str | None = None):
    return templates.TemplateResponse(request, "invoices.html", {
        "invoices": services.list_invoices(status),
        "counts": services.dashboard_counts(),
        "status_filter": status or "",
    })


@app.get("/invoices/upload", response_class=HTMLResponse)
def ui_upload_form(request: Request):
    return templates.TemplateResponse(request, "upload.html", {"error": None})


@app.post("/invoices/upload", response_class=HTMLResponse)
async def ui_upload(request: Request, file: UploadFile = File(...)):
    try:
        invoice = _process_pdf(await file.read())
    except HTTPException as exc:
        return templates.TemplateResponse(request, "upload.html", {"error": exc.detail}, status_code=exc.status_code)
    except services.WorkflowError as exc:
        return templates.TemplateResponse(request, "upload.html", {"error": str(exc)}, status_code=exc.status_code)
    return RedirectResponse(f"/invoices/{invoice['id']}", status_code=303)


@app.get("/invoices/{invoice_id}", response_class=HTMLResponse)
def ui_invoice(request: Request, invoice_id: int, message: str | None = None):
    return templates.TemplateResponse(request, "invoice_detail.html", {
        "inv": services.get_invoice(invoice_id), "roles": list(config.ROLE_RANK), "message": message})


@app.post("/invoices/{invoice_id}/approve")
def ui_approve(invoice_id: int, approver_role: str = Form(...)):
    try:
        services.approve(invoice_id, approver_role, "ui.user")
        msg = "Invoice approved"
    except services.WorkflowError as exc:
        msg = str(exc)
    return RedirectResponse(f"/invoices/{invoice_id}?message={quote(msg)}", status_code=303)


@app.post("/invoices/{invoice_id}/release")
def ui_release(invoice_id: int, reason: str = Form(...)):
    try:
        services.release_hold(invoice_id, reason)
        msg = "Hold released"
    except services.WorkflowError as exc:
        msg = str(exc)
    return RedirectResponse(f"/invoices/{invoice_id}?message={quote(msg)}", status_code=303)
