# Work Breakdown Structure and Schedule

## WBS
```
1.0 AP Automation Pilot
├── 1.1 Initiation
│   ├── 1.1.1 Project charter
│   └── 1.1.2 Stakeholder register
├── 1.2 Requirements and design
│   ├── 1.2.1 User stories and acceptance criteria (AP-01 … AP-14, AI-01, AI-02)
│   ├── 1.2.2 Approval matrix and AP control rules
│   └── 1.2.3 Test strategy and RTM
├── 1.3 Build
│   ├── 1.3.1 Data model and seed data
│   ├── 1.3.2 AP rules engine (match, duplicates, tax, anomaly, routing)
│   ├── 1.3.3 REST API and web UI
│   └── 1.3.4 Invoice extraction (rules + AI) and golden dataset
├── 1.4 Test automation
│   ├── 1.4.1 pytest unit and API suites
│   ├── 1.4.2 Postman collection and Newman runs
│   ├── 1.4.3 Cucumber BDD (RestAssured + Selenium, Page Object Model)
│   └── 1.4.4 AI accuracy evaluation and gate
├── 1.5 CI/CD
│   ├── 1.5.1 Jenkins pipeline (smoke + nightly regression)
│   └── 1.5.2 GitHub Actions workflow
└── 1.6 Release and close
    ├── 1.6.1 UAT with AP team
    ├── 1.6.2 Release readiness (go/no-go) report
    └── 1.6.3 Lessons learned
```

## Sprint schedule
```mermaid
gantt
    title AP Automation Pilot (4 x 2-week sprints)
    dateFormat  YYYY-MM-DD
    section Sprint 1
    Charter and stakeholders        :done, s1a, 2026-01-05, 3d
    User stories and test strategy  :done, s1b, after s1a, 5d
    Data model and seed data        :done, s1c, after s1a, 6d
    section Sprint 2
    AP rules engine                 :done, s2a, 2026-01-19, 7d
    REST API and UI                 :done, s2b, after s2a, 4d
    pytest suites                   :done, s2c, 2026-01-21, 8d
    section Sprint 3
    Extraction engine and golden set:done, s3a, 2026-02-02, 6d
    Postman collection              :done, s3b, 2026-02-02, 4d
    Cucumber BDD (API + UI)         :done, s3c, after s3b, 6d
    section Sprint 4
    Jenkins and GitHub Actions      :done, s4a, 2026-02-16, 4d
    UAT                             :active, s4b, after s4a, 4d
    Go/no-go report                 :milestone, m5, 2026-02-27, 0d
```

## Critical path
Requirements → AP rules engine → REST API → Cucumber BDD → CI pipeline → UAT → go/no-go.
The extraction engine and golden set run in parallel and have about 3 days of float.
