# Evaluation (rules) — run_id=rules-run1

- n = 20
- accuracy_category = 0.70 (14/20)
- accuracy_priority = 0.70 (14/20)
- accuracy_both = 0.45 (9/20)
- Hit@2 = 0.75 (15/20)
- valid_raw_fraction = N/A (rules, no provider)
- fallback_fraction = 1.00
- latency_ms median = 0.0, max = 0

## Per-issue

| id | expected | got | hit@2 | selected |
|---|---|---|---|---|
| TRI-01 | frontend/high | other/high | no | C-OTHER |
| TRI-02 | frontend/medium | frontend/medium | yes | C-FRONTEND |
| TRI-03 | frontend/low | frontend/low | yes | C-FRONTEND |
| TRI-04 | frontend/medium | other/high | no | C-OTHER |
| TRI-05 | frontend/low | frontend/medium | yes | C-FRONTEND |
| TRI-06 | backend/high | backend/high | yes | C-BACKEND |
| TRI-07 | backend/high | backend/medium | yes | C-BACKEND |
| TRI-08 | backend/medium | backend/medium | yes | C-BACKEND |
| TRI-09 | backend/medium | backend/medium | yes | C-BACKEND |
| TRI-10 | backend/low | backend/medium | yes | C-BACKEND |
| TRI-11 | account/high | other/high | no | C-OTHER |
| TRI-12 | account/medium | other/medium | no | C-OTHER |
| TRI-13 | account/high | account/high | yes | C-ACCOUNT |
| TRI-14 | account/medium | other/medium | no | C-OTHER |
| TRI-15 | account/low | account/medium | yes | C-ACCOUNT |
| TRI-16 | other/low | other/low | yes | C-OTHER |
| TRI-17 | other/low | other/medium | yes | C-OTHER |
| TRI-18 | other/medium | other/medium | yes | C-OTHER |
| TRI-19 | other/high | account/high | yes | C-OTHER |
| TRI-20 | other/low | other/low | yes | C-OTHER |
