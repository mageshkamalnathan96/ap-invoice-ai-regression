# Requirements Traceability Matrix (RTM)

| Req ID | Requirement (user story) | Acceptance criteria | pytest | Postman | Cucumber feature / scenario |
|---|---|---|---|---|---|
| AP-01 | As an AP clerk, I want invoices compared with the PO price | Price within ±2% passes; outside is ON_HOLD with PRICE_VARIANCE | `TestThreeWayMatch::test_price_*`, `test_price_variance_puts_invoice_on_hold` | 01 / Price 4% above PO | three_way_match / Unit price may differ… (5 examples) |
| AP-02 | As an AP clerk, I want to pay only for received goods | Cumulative billed qty > received is ON_HOLD with QTY_EXCEEDS_RECEIPT | `test_quantity_*`, `test_over_billing_across_two_invoices` | 01 / Quantity above receipt | three_way_match / Billing more than was received |
| AP-03 | Items not on the PO must be reviewed | ITEM_NOT_ON_PO raised | `test_item_not_on_po` | – | three_way_match / Item that is not on the PO |
| AP-04 | An invoice must match the PO's vendor | VENDOR_MISMATCH raised | `test_vendor_mismatch` | – | three_way_match / Another vendor's PO |
| AP-05 | Exact duplicates must never be paid | Same vendor + normalised number → REJECTED (BLOCK) | `TestDuplicates::*`, `test_exact_duplicate_is_rejected` | 02 / Same invoice number | duplicate_invoice / different format (3 examples) |
| AP-06 | Likely duplicates must be reviewed | Same vendor, same amount within 7 days → ON_HOLD | `test_same_amount_*` | – | duplicate_invoice / possible duplicate |
| AP-07 | Tax must be correct (13% HST) | Printed tax ≠ calculated → TAX_MISMATCH | `TestTotalsAndTax::*`, `test_wrong_printed_tax_is_held` | – | three_way_match / incorrect printed tax |
| AP-08 | Unusual amounts must be reviewed | Total > 3 std dev above vendor history → AMOUNT_ANOMALY | `TestAnomalyAndDates::*`, `test_amount_anomaly_*` | – | three_way_match / unusually large invoice |
| AP-09 | Approval follows the authority matrix | 4 levels by total incl. tax | `TestApprovalMatrix::test_boundaries` (7), `test_approval_routing` (4) | 03 / FINANCE_DIRECTOR | approval_and_payment / routed by total (4 examples) |
| AP-10 | Approvers cannot exceed their authority | Lower role → 403 | `test_approver_without_authority_gets_403` | 03 / AP_MANAGER cannot approve | approval_and_payment / below required level |
| AP-11 | Held invoices need a reason to release | Approve on hold → 409; release → PENDING_APPROVAL | `test_end_to_end_hold_release_approve_pay` | 03 / held, release | approval_and_payment / on hold cannot be approved |
| AP-12 | Payment run pays approved invoices only | Only APPROVED → PAID | `test_end_to_end_*` | 04 / payment run | approval_and_payment / pays approved only |
| AP-13 | Invoices can be uploaded as PDF | Fields read, checks run, status shown | `test_upload_*` | – | ui_invoice_upload (3 scenarios) |
| AP-14 | Invalid input is refused clearly | 422 / 404 / 415 | `test_invalid_payload_*`, `test_unknown_vendor_*`, `test_upload_non_pdf_*` | 05 / Negative tests | – |
| AI-01 | AI extraction accuracy is measured | Overall ≥ 90%, money fields ≥ 98%, each layout ≥ 80% | `test_extraction_accuracy.py` | – | – |
| AI-02 | App works when AI is unavailable | Falls back to rules engine | `test_upload_valid_pdf` (engine = rules) | – | – |
