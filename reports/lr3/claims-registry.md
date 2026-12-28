# Claims registry — AI and scanner statements

Statuses: confirmed / refuted / unverified.

## AI claims

| # | Source | Code version | Claim | Status | Evidence |
|---|---|---|---|---|---|
| A1 | AI (T_AI generation) | R0 | Comments can be created without author_id | REFUTED | Contract requires author_id ∈ {1,2}; AI tests failed with 422 until author_id added |
| A2 | AI (T_AI generation) | R0 | FK test can read db path from client.app.state.db_path | REFUTED | conftest does not set app.state.db_path; helper raised RuntimeError; rewrote with own TestClient |
| A3 | AI (T_AI generation) | R0 | GET /issues may return paginated {items: [...]} | REFUTED | app returns plain list; branch unused |
| A4 | AI (fix M1, tracker-slice v1) | mut-m1 | Fix: _ALLOWED["CLOSED"] = {"CLOSED"} | REFUTED (corrected) | _ALLOWED describes transitions between DIFFERENT states; same-state returns 200 earlier via `if new_status == current`. Correct fix: set() |
| A5 | AI (fix M1) | mut-m1 | pytest/ruff NOT RUN (no repo access) | CONFIRMED | AI reported it could not run commands; student ran locally: 37 passed, ruff clean |

## Scanner claims (Bandit)

| # | Source | Code version | Claim | Status | Evidence |
|---|---|---|---|---|---|
| S1 | Bandit | R0 | B608 at app/services.py:116 (patch_issue) | REFUTED (FP) | sets built from whitelist ("title","description","priority","assignee_id"); values via ? placeholders |
| S2 | Bandit | R0' | B608 at app/services.py:116 (same FP) | REFUTED (FP) | same as S1 |
| S3 | Bandit | mut-m3 | B608 at app/services.py:46 (create_issue) | CONFIRMED | f-string SQL with '{title}' — apostrophe breaks query (OperationalError near "Brien") |
| S4 | Bandit | mut-m3 | B608 at app/services.py:114 (patch_issue) | REFUTED (FP) | same FP as S1 |
| S5 | Bandit | fix-m3 | B608 at app/services.py:116 only | CONFIRMED (fixed) | new B608 in create_issue gone after parameterized INSERT |

## Precision (TP / (TP + FP))

AI claims:
  TP = 1 (A5)
  FP = 4 (A1, A2, A3, A4)
  Precision = 1 / (1 + 4) = 20%

Scanner claims (Bandit):
  TP = 2 (S3, S5)
  FP = 3 (S1, S2, S4)
  Precision = 2 / (2 + 3) = 40%

Note: precision here is a coarse count over the small set of
statements recorded in this lab; it is not a statistically
meaningful estimate of the tools' general precision.
