# AI-Assisted AP Invoice Processing & Regression Test Suite

![CI](https://github.com/YOUR-GITHUB-USERNAME/ap-invoice-ai-regression/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue) ![Java](https://img.shields.io/badge/Java-17-orange)
![Cucumber](https://img.shields.io/badge/BDD-Cucumber-brightgreen) ![Selenium](https://img.shields.io/badge/UI-Selenium-43B02A)
![Postman](https://img.shields.io/badge/API-Postman%20%2F%20Newman-FF6C37) ![Jenkins](https://img.shields.io/badge/CI-Jenkins-D24939)

An Accounts Payable (AP) app that **reads supplier invoice PDFs with AI**, runs the financial controls an AP
team relies on (three-way match, duplicate prevention, tax, anomaly detection, approval authority) and is
protected by a **multi-layer automated regression suite** running in Jenkins and GitHub Actions.

> Portfolio project. "Maple Ridge Distribution Inc.", its vendors, POs and invoices are fictional.

![Invoice queue](docs/screenshots/invoice-queue.png)

## What it does
1. **Upload** a supplier invoice PDF (or post JSON to the API).
2. **Extract** vendor, invoice number, date, PO, line items and totals: with an AI model (Ollama or an
   OpenAI-compatible API) or the built-in rules engine. If AI is off or fails, the rules engine takes over.
3. **Check** the invoice:

   | Check | Result if it fails |
   |---|---|
   | Three-way match: price vs PO (±2% tolerance), quantity vs goods receipt (cumulative) | `ON_HOLD` |
   | Item not on PO / PO belongs to another vendor / PO missing | `ON_HOLD` |
   | Exact duplicate (same vendor, invoice number normalised: `INV-0042` = `inv 42`) | `REJECTED` |
   | Possible duplicate (same vendor and amount within 7 days) | `ON_HOLD` |
   | Printed subtotal, 13% HST or total doesn't add up | `ON_HOLD` |
   | Amount more than 3 standard deviations above the vendor's history | `ON_HOLD` |
   | Future-dated or older than one year | `ON_HOLD` |

4. **Route** for approval by amount: AP Clerk ≤ $5,000 · AP Manager ≤ $25,000 · Finance Director ≤ $100,000 · CFO above.
5. **Release** holds with a reason, **approve** (authority enforced), and **pay** approved invoices in a payment run.

![Invoice on hold](docs/screenshots/invoice-on-hold.png)

## Architecture
```mermaid
flowchart LR
    PDF[Invoice PDF] --> EX[Extraction<br/>AI model or rules]
    API[REST API / Web UI] --> SVC
    EX --> SVC[Invoice service]
    SVC --> R1[Three-way match]
    SVC --> R2[Duplicate checks]
    SVC --> R3[Tax and totals]
    SVC --> R4[Amount anomaly]
    SVC --> R5[Approval routing]
    SVC --> DB[(SQLite)]
    subgraph Tests
      T1[pytest<br/>unit + API]
      T2[Postman / Newman]
      T3[Cucumber BDD<br/>RestAssured + Selenium]
      T4[AI accuracy gate<br/>60 labelled invoices]
    end
    Tests -.-> API
    CI[Jenkins / GitHub Actions] --> Tests
```

## Test automation at a glance
| Layer | Tool | Count | Location |
|---|---|---|---|
| Unit tests (rules, boundaries) | pytest | 37 | `tests/test_rules.py` |
| API workflow tests | pytest + TestClient | 22 | `tests/test_api.py` |
| AI accuracy gate | pytest + evaluation script | 6 | `tests/test_extraction_accuracy.py`, `eval/` |
| API regression | Postman + Newman | 20 requests, 37 assertions | `postman/` |
| BDD acceptance (API + UI) | Cucumber 7, RestAssured, Selenium 4, Page Object Model | 4 features, 102 steps | `java-tests/` |

Test design techniques used: boundary value analysis (±2.00% vs ±2.08%; $5,000.00 vs $5,000.01),
equivalence partitioning, state transition testing, negative testing. See the [test strategy](docs/test-strategy.md)
and the [requirements traceability matrix](docs/requirements-traceability-matrix.md).

### AI extraction accuracy (rules engine, 60 invoices, 4 layouts)
| Field | Accuracy |
|---|---|
| Invoice number, date, PO, subtotal, tax, total, line items | 100% |
| Vendor ID | 90% (layout D hides it in the vendor name line; AI mode handles it) |
| **Overall** | **98.8%** (CI fails below 90%) |

## Run it locally
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m data.generate_invoices                       # sample + golden PDFs
uvicorn app.main:app --reload                          # http://localhost:8000
```
Upload a PDF from `data/samples/` at http://localhost:8000/invoices/upload. API docs: http://localhost:8000/docs

### Turn on AI extraction (free, local)
```bash
# install Ollama from https://ollama.com, then:
ollama pull llama3.1:8b
cp .env.example .env          # set LLM_PROVIDER=ollama
python -m eval.evaluate_extraction    # compare AI vs rules accuracy
```

### Run the tests
```bash
pytest                                   # unit + API + AI accuracy gate
pytest -m smoke                          # fast smoke set

# API and BDD suites need the app running in test mode:
APP_ENV=test uvicorn app.main:app --port 8000
npx newman run postman/AP_Invoice_API.postman_collection.json -e postman/local.postman_environment.json
cd java-tests && mvn test -Dcucumber.filter.tags="@smoke"          # or @regression, @ui, @api
```
Cucumber HTML report: `java-tests/target/cucumber-reports/cucumber.html`

## CI/CD
- **Jenkinsfile:** smoke suite on every commit, full regression nightly (`SUITE` parameter), JUnit and HTML
  reports archived, accuracy gate fails the build if extraction gets worse.
- **GitHub Actions:** the same pipeline on every push and nightly.

## Project management artifacts
| Document | Purpose |
|---|---|
| [Project charter](docs/project-charter.md) | Problem, objectives, scope, milestones, stakeholders |
| [WBS and schedule](docs/wbs-and-schedule.md) | Work breakdown, sprint Gantt chart, critical path |
| [Risk register](docs/risk-register.md) | Scored risks including AI risks, and issues log |
| [Test strategy](docs/test-strategy.md) | Risk-based regression approach, smoke vs full suite |
| [RTM](docs/requirements-traceability-matrix.md) | Every requirement linked to its tests |
| [Release readiness report](docs/release-readiness-report.md) | Results, defects and go/no-go recommendation |

## Project structure
```
app/            FastAPI app: rules, extraction (AI + rules), workflow, web UI
data/           invoice PDF generator, golden set with labels, sample invoices
eval/           AI extraction accuracy evaluation
tests/          pytest suites
postman/        Postman collection + environment
java-tests/     Cucumber BDD suite (RestAssured API + Selenium UI, Page Object Model)
docs/           project management and QA documents
Jenkinsfile, .github/workflows/ci.yml
```

## Author
**Magesh Kamalanathan** · ISTQB Certified Tester · Certified Scrum Master · Mississauga, ON
