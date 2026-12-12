# Release Readiness Report: AP Automation Pilot v1.0

**Recommendation: GO**, with one condition (see below).

## Test results
| Suite | Executed | Passed | Failed | Notes |
|---|---|---|---|---|
| pytest (unit + API + AI gate) | 65 | 65 | 0 | Includes 7 approval-limit boundary tests |
| Postman / Newman | 20 requests, 37 assertions | 37 | 0 | Schema and response-time checks included |
| Cucumber BDD (API + UI) | Run in CI | – | – | See `java-tests/target/cucumber-reports/cucumber.html` artifact |

## AI extraction quality (60 labelled invoices, 4 layouts)
| Measure | Result | Target | Status |
|---|---|---|---|
| Overall field accuracy | 98.8% | ≥ 90% | Met |
| Subtotal, tax, total, line items | 100% | ≥ 98% | Met |
| Layout D (vendor ID inside the vendor name) | 87.5% | ≥ 80% | Met, but weakest |

Full details: `reports/extraction_eval.md`.

## Open defects
| Severity | Open | Comment |
|---|---|---|
| Critical | 0 | |
| High | 0 | |
| Medium | 1 | Rules engine misses vendor ID on layout D. Mitigated: AI mode reads it; missing vendor stops the invoice for manual entry |
| Low | 0 | |

## Controls verified
- Duplicate invoices blocked (3 number formats) and likely duplicates held
- Price tolerance enforced at exactly ±2%
- Over-billing against goods receipts held, including across several invoices
- Approval authority enforced at all 4 levels; lower roles refused (403)
- Held invoices cannot be approved until released with a reason (409)

## Condition for go-live
Add at least 5 samples of every new supplier invoice layout to the golden set and confirm accuracy stays
above target before that supplier is switched to automatic capture.

## Sign-off
| Role | Name | Decision | Date |
|---|---|---|---|
| QA Lead | Magesh Kamalanathan | GO | |
| AP Manager | | | |
| Finance Controller (sponsor) | | | |
