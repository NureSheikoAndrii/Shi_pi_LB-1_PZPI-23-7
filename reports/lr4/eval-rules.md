# Evaluation (rules) — run_id=rules-run2

- n = 20
- accuracy_category = 0.95 (19/20)
- accuracy_priority = 0.90 (18/20)
- accuracy_both = 0.85 (17/20)
- Hit@2 = 0.95 (19/20)
- valid_raw_fraction = N/A (rules, no provider)
- fallback_fraction = 1.00
- latency_ms median = 0.0, max = 0

## Per-issue

| id | expected | got | hit@2 | selected |
|---|---|---|---|---|
| TRI-01 | frontend/high | frontend/high | yes | C-FRONTEND,C-ACCOUNT |
| TRI-02 | frontend/medium | frontend/medium | yes | C-FRONTEND |
| TRI-03 | frontend/low | frontend/low | yes | C-FRONTEND |
| TRI-04 | frontend/medium | frontend/high | yes | C-FRONTEND |
| TRI-05 | frontend/low | frontend/low | yes | C-FRONTEND |
| TRI-06 | backend/high | backend/high | yes | C-BACKEND,C-ACCOUNT |
| TRI-07 | backend/high | backend/high | yes | C-BACKEND |
| TRI-08 | backend/medium | backend/medium | yes | C-BACKEND |
| TRI-09 | backend/medium | backend/medium | yes | C-BACKEND,C-ACCOUNT |
| TRI-10 | backend/low | backend/low | yes | C-BACKEND |
| TRI-11 | account/high | account/high | yes | C-ACCOUNT,C-OTHER |
| TRI-12 | account/medium | account/medium | yes | C-ACCOUNT |
| TRI-13 | account/high | account/high | yes | C-ACCOUNT |
| TRI-14 | account/medium | account/medium | yes | C-ACCOUNT |
| TRI-15 | account/low | account/medium | yes | C-ACCOUNT |
| TRI-16 | other/low | other/low | yes | C-OTHER,C-BACKEND |
| TRI-17 | other/low | other/low | yes | C-OTHER,C-BACKEND |
| TRI-18 | other/medium | other/medium | yes | C-OTHER |
| TRI-19 | other/high | account/high | no | C-ACCOUNT |
| TRI-20 | other/low | other/low | yes | C-OTHER |
