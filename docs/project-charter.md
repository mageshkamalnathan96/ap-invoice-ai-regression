# Project Charter: AI-Assisted Invoice Processing (AP Automation Pilot)

> Portfolio project. Maple Ridge Distribution Inc. and all data are fictional.

| Item | Detail |
|---|---|
| Project name | AP Automation Pilot: AI-assisted invoice capture and controls |
| Sponsor | Finance Controller (fictional) |
| Project lead / QA lead | Magesh Kamalanathan |
| Methodology | Scrum, 4 two-week sprints |
| Start / target finish | Sprint 1 to Sprint 4 (8 weeks) |

## Business problem
The AP team keys supplier invoices by hand and checks them against purchase orders in spreadsheets.
This causes slow processing, keying errors, missed duplicate invoices and late-payment penalties.

## Objectives (measurable)
1. Capture invoice data from PDFs automatically with **at least 90% field accuracy**, and **98% on money fields**.
2. Run three-way match, duplicate, tax and anomaly checks on **100% of invoices** before approval.
3. Route every invoice to the correct approver according to the delegation of authority matrix.
4. Provide an automated regression suite that runs **on every change and nightly** with release-ready reports.

## Scope
**In scope:** PDF invoice upload, AI/rules extraction, three-way match (PO, goods receipt, invoice), duplicate
detection, tax validation, amount anomaly detection, approval routing, hold/release, payment run, web UI,
REST API, automated tests (pytest, Postman/Newman, Cucumber/Selenium/RestAssured), CI pipeline.

**Out of scope:** ERP integration, bank file (EFT) generation, multi-currency revaluation, scanned image OCR
(planned for phase 2), production hosting.

## Deliverables
- Working demo app (FastAPI) with REST API and web UI
- Labelled golden dataset (60 invoices, 4 layouts) and accuracy evaluation report
- Regression suites: 65 pytest checks, 20-request Postman collection, Cucumber BDD features (API + UI)
- Jenkins and GitHub Actions pipelines with smoke and nightly regression runs
- Test strategy, RTM, risk register and release readiness (go/no-go) report

## Milestones
| Milestone | Sprint | Exit criteria |
|---|---|---|
| M1: Requirements and test strategy approved | 1 | User stories with acceptance criteria; test strategy signed off |
| M2: Core AP rules complete | 2 | Three-way match, duplicates, approval routing pass unit tests |
| M3: AI extraction meets accuracy target | 3 | Golden-set accuracy ≥ 90% overall, ≥ 98% money fields |
| M4: Regression automated in CI | 4 | Smoke on every commit, nightly regression, reports archived |
| M5: Go/no-go decision | 4 | Release readiness report presented to sponsor |

## Key stakeholders
| Stakeholder | Interest | Engagement |
|---|---|---|
| Finance Controller (sponsor) | Cost, control, audit compliance | Sprint reviews, go/no-go |
| AP Manager | Throughput, fewer exceptions | Backlog refinement, UAT |
| AP Clerks | Ease of use | UAT, training |
| Internal Audit | Segregation of duties, approvals | Reviews approval matrix and logs |
| IT Security | Data privacy for invoice data sent to AI | Approves AI provider choice |

## Success measures
- Extraction accuracy (measured nightly in CI)
- Exceptions caught before payment (duplicates, price, quantity)
- Regression pass rate and defect escape rate per release

## Constraints and assumptions
- AI must run locally (Ollama) or through an approved provider. No real invoice data leaves the company.
- The app must keep working when AI is unavailable (rules fallback).
