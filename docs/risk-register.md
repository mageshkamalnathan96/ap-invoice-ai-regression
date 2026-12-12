# Risk Register

Scoring: Probability (P) and Impact (I) on a 1–5 scale. Score = P × I. High ≥ 15, Medium 8–14, Low ≤ 7.

| ID | Risk | Category | P | I | Score | Response | Owner | Status |
|---|---|---|---|---|---|---|---|---|
| R1 | AI model misreads invoice amounts, causing wrong payments | AI / Quality | 3 | 5 | 15 High | Mitigate: accuracy gate in CI (money fields ≥ 98%); totals re-checked by rules; human approval required | QA Lead | Open |
| R2 | Model "hallucinates" a value that is not on the invoice | AI / Quality | 2 | 5 | 10 Medium | Mitigate: prompt forbids guessing; missing fields → 422 for manual entry; three-way match catches mismatches | Developer | Open |
| R3 | Invoice data sent to an external AI provider (privacy) | Security / Compliance | 3 | 4 | 12 Medium | Avoid: default to local Ollama; external provider only after IT Security approval | Project Lead | Open |
| R4 | AI accuracy drifts after a model or prompt change | AI / Quality | 3 | 4 | 12 Medium | Mitigate: nightly evaluation on the golden set; build fails below threshold | QA Lead | Open |
| R5 | New supplier invoice layouts not covered by rules or golden set | Scope | 4 | 3 | 12 Medium | Mitigate: add samples of each new layout to the golden set before go-live | AP Manager | Open |
| R6 | Flaky UI tests reduce trust in the regression suite | Testing | 3 | 3 | 9 Medium | Mitigate: explicit waits, data-testid locators, reset data per scenario | QA Lead | Monitoring |
| R7 | Approval matrix changes without the tests being updated | Process | 2 | 4 | 8 Medium | Mitigate: matrix in one config file; boundary tests fail on any change | Finance Controller | Open |
| R8 | Key team member unavailable during Sprint 4 | Resource | 2 | 3 | 6 Low | Accept: documented runbooks and CI make hand-over easy | Project Lead | Open |
| R9 | Test environment differs from production (data, config) | Environment | 3 | 3 | 9 Medium | Mitigate: reset endpoint, seeded data, same config via environment variables | Developer | Open |

## Issues log (sample)
| ID | Issue | Raised | Action | Status |
|---|---|---|---|---|
| I1 | Regex matched "INVOICE / Northern…" across lines, reading the wrong invoice number for layout C | Sprint 3 | Labels restricted to one line; added to golden set | Closed |
| I2 | Tax regex read only the last digits of amounts | Sprint 3 | Pattern rewritten; accuracy rose from 85.4% to 98.8% | Closed |
