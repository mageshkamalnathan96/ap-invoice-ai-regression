# Invoice extraction accuracy report

- Invoices evaluated: **60**
- LLM provider: `mock` · engines used: {'rules': 60}
- **Overall field accuracy: 98.8%**

| Field | Accuracy |
|---|---|
| vendor_id | 90.0% |
| invoice_number | 100.0% |
| invoice_date | 100.0% |
| po_number | 100.0% |
| subtotal | 100.0% |
| tax | 100.0% |
| total | 100.0% |
| lines | 100.0% |

| Layout | Accuracy |
|---|---|
| A | 100.0% |
| B | 100.0% |
| C | 100.0% |
| D | 87.5% |

## Failures (6)

| File | Field | Expected | Got |
|---|---|---|---|
| invoice_010_D.pdf | vendor_id | V1003 | None |
| invoice_020_D.pdf | vendor_id | V1005 | None |
| invoice_030_D.pdf | vendor_id | V1004 | None |
| invoice_040_D.pdf | vendor_id | V1004 | None |
| invoice_050_D.pdf | vendor_id | V1003 | None |
| invoice_060_D.pdf | vendor_id | V1003 | None |
