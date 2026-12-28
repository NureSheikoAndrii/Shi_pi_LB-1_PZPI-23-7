# Лабораторна робота 03 — Тестування, діагностика та виправлення дефектів

## Мета
Перевірити, які порушення контракту виявляють тести ЛР2, доповнити їх
AI-пропозиціями та власними сценаріями, виміряти результат. Для двох
дефектів довести причину й перевірити виправлення. Для одного з них
застосувати Skill tracker-slice v1.

## Базові версії
- R0 = 0589629 (lab02-implemented)
- R0' = 6c0683b (виправлення assignee_id у POST /issues)
- T0 = 23 тести (lab02)
- T_AI = reports/lr3/t-ai-draft.txt (12 AI-тестів, перша відповідь)
- T1 = 37 тестів (T0 + 12 AI fixed + 2 own) = коміт 9457d88
- M1 = 7893fce (allow reopen CLOSED)
- M2 = 51dd0c5 (partial PATCH writes title before assignee validation)
- M3 = 6a6be9d (SQL f-string breaks apostrophe)
- fix M1 = c023fa4 (restore _ALLOWED[CLOSED] = set(), tracker-slice v1)
- fix M3 = 1017298 (parameterized INSERT)

## 1. Аудит прогалин
T0 (23 тести) не покривав:
- GET /issues/{id}/comments порожній список
- сортування коментарів
- text > 1000 → 422
- description > 2000 → 422
- невалідний priority при POST → 422
- assignee_id не в {1,2} при POST → 422
- title > 120 при PATCH → 422
- невідомий status → 422
- OPEN→CLOSED напряму
- IN_PROGRESS→OPEN → 409
- сортування заявок
- FK ON DELETE RESTRICT

## 2. AI-генерація (T_AI → T1)
- T_AI: 12 тестів у reports/lr3/t-ai-draft.txt
- AI помилився:
  * не передав author_id у коментарях (2 тести) → виправлено
  * вигадав client.app.state.db_path (FK-тест) → переписано на власний TestClient + tmp_path
  * зайва paginated-гілка в GET /issues → спрощено
- Додано власні: test_title_preserves_apostrophe, test_patch_atomic_with_assignee
- T1 = 46 тестів (37 + 9 parametrized status matrix); ruff clean

## 3. Виявлений реальний дефект (не мутація)
- POST /issues з assignee_id=999 → 500 IntegrityError (очікувалось 422)
- AC-ISS-03 (assignee_id ∈ {1,2,null})
- Причина: IssueCreate не мав валідатора assignee_id
- Виправлено: @field_validator("assignee_id") у IssueCreate (коміт 6c0683b = R0')
- Доказ: reports/lr3/defect-assignee-fail.txt (падіння), test_create_issue_invalid_assignee_returns_422 (проходить на R0')

## 4. Мутаційна матриця
| Мутація | T0 виявив? | T1 виявив? | Доказ |
|---|---|---|---|
| M1 allow reopen CLOSED | YES (1 failed, 22 passed) | YES (1 failed, 36 passed) | test_closed_cannot_reopen: 409→200 |
| M2 partial PATCH | NO (23 passed) | YES (1 failed, 36 passed) | test_patch_atomic_with_assignee: title Changed |
| M3 SQL f-string | NO (23 passed) | YES (1 failed, 36 passed) | test_title_preserves_apostrophe: OperationalError near "Brien" |
Note: T1 now also includes test_status_matrix_all_nine_pairs (9 parametrized cases),
covering all 9 status pairs explicitly. Mutation score unchanged (3/3): M1 is still
detected by test_closed_cannot_reopen; the parametrized test is supplementary.
Mutation score:
- T0: 1/3 = 33.3%
- T1: 3/3 = 100%

## 5. Картка дефекту M1
- Симптом: CLOSED → OPEN через PATCH /issues/{id}/status повертає 200 (мало 409)
- AC: матриця переходів, CLOSED→OPEN = 409
- Гіпотеза: _ALLOWED["CLOSED"] = {"OPEN","IN_PROGRESS"}
- AI (tracker-slice v1, slice B): запропонував {"CLOSED"} — відхилено студентом (same-state обробляється окремою гілкою `if new_status == current`)
- Патч: _ALLOWED["CLOSED"] = set()
- До патча: T10 падає (200 замість 409)
- Після патча: T10 проходить, 37 passed, ruff clean; verify: 409, CLOSED
- Skill: tracker-slice v1, slice B, allowed file app/services.py only
- Режим: chat (окремий чат), студент застосував патч і запустив перевірки
- Diff: коміт c023fa4

## 6. Картка дефекту M3
- Симптом: POST /issues з title "O'Brien" → OperationalError near "Brien"
- AC: title з апострофом зберігається й читається точно
- Гіпотеза: create_issue збирає SQL через f-string
- Патч: параметризований INSERT (як у lab02)
- До патча: test_title_preserves_apostrophe падає
- Після патча: 37 passed; verify: 201, stored title "O'Brien"
- Bandit до: 2 findings (B608 at create_issue:46 — справжня, B608 at patch_issue:114 — FP)
- Bandit після: 1 finding (тільки FP)
- Diff: коміт 1017298

## 7. M2 (без виправлення)
- Симптом: PATCH {"title":"Changed","assignee_id":999} → 422, але title стає "Changed"
- AC: атомарність PATCH
- Причина: title записується до валідації assignee_id
- T0 не виявив (test_patch_atomic з priority="bogus" ловиться Pydantic до сервісу)
- T1 виявив (test_patch_atomic_with_assignee)
- Виправлення не застосовано (методичка: достатньо виявити й пояснити)
- Як гарантувати атомарність: валідація всіх полів до UPDATE + один commit

## 8. Bandit
- R0: 1 finding B608 at services.py:116 — FP (sets з білого списку, значення через ?)
- R0': те саме
- M3: 2 findings — новий B608 at create_issue:46 (справжня) + FP at patch_issue:114
- fix M3: 1 finding (тільки FP)
- ruff: clean на фінальній версії
### R0 vs R0'
- R0 (`0589629`): 1 finding — B608 at `app/services.py:116` (patch_issue), FP.
- R0' (`6c0683b`): 1 finding — B608 at `app/services.py:116` (same FP).
  The assignee_id validator added in R0' (schemas.py) is not flagged by Bandit.

## 9. Реєстр висновків
Див. reports/lr3/claims-registry.md
- AI precision: 20% (1 TP / 5)
- Bandit precision: 40% (2 TP / 5)

## 10. Підсумкові метрики
| Метрика | T0 | T1 |
|---|---|---|
| passed / collected | 23 / 23 | 46 / 46 |
| lines coverage | 98% (270 stmts, 4 miss) | 97% (276 stmts, 5 miss) |
| branches coverage | 98% (60 / 3) | 97% (62 / 4 partial) |
| mutation score | 1/3 = 33.3% | 3/3 = 100% |
| time (pytest -q) | ~1.86s | ~4.28s |

## 11. Що додав AI, а що студент (T1 класифікація)

| # | Test | Origin | Notes |
|---|---|---|---|
| 1 | test_get_comments_returns_empty_list | AI accepted | no changes |
| 2 | test_get_comments_sorted_by_created_at_then_id | AI fixed | AI omitted author_id -> 422; added author_id=1 |
| 3 | test_create_comment_text_over_1000_returns_422 | AI fixed | same: author_id missing |
| 4 | test_create_issue_description_over_2000_returns_422 | AI accepted | no changes |
| 5 | test_create_issue_invalid_priority_returns_422 | AI accepted | no changes |
| 6 | test_create_issue_invalid_assignee_returns_422 | AI accepted | exposed real defect (500 -> 422 after fix) |
| 7 | test_update_issue_title_over_120_returns_422 | AI accepted | no changes |
| 8 | test_update_status_unknown_value_returns_422 | AI accepted | no changes |
| 9 | test_transition_open_to_closed_returns_200 | AI accepted | no changes |
| 10 | test_transition_in_progress_to_open_returns_409 | AI accepted | no changes |
| 11 | test_get_issues_sorted_by_created_at_then_id | AI accepted (simplified) | removed paginated branch |
| 12 | test_comment_issue_foreign_key_on_delete_restrict | AI fixed | AI used app.state.db_path (absent); rewrote with own TestClient + tmp_path |
| 13 | test_title_preserves_apostrophe | STUDENT | needed to catch M3 |
| 14 | test_patch_atomic_with_assignee | STUDENT | needed to catch M2 |
| 15 | test_status_matrix_all_nine_pairs (9 cases) | STUDENT | explicit 9/9 status matrix |

AI accepted: 8 tests (1,4,5,6,7,8,9,10,11 -> 9 actually)
AI fixed: 3 tests (2,3,12)
STUDENT own: 3 tests (13,14,15) = 1 + 1 + 9 parametrized cases

### Example of a weak AI check and its correction

Weak check: `test_get_comments_sorted_by_created_at_then_id` and
`test_create_comment_text_over_1000_returns_422` — AI sent
`{"text": "..."}` without `author_id`. The contract requires
`author_id ∈ {1,2}`. The tests would have failed with 422 for the
WRONG reason (missing author_id), not because of the property under
test (sorting / text length). Correction: added `"author_id": 1` to
the payload. This is a "test passes/fails for the wrong reason" defect.

Second weak check: `get_database_path()` assumed `client.app.state.db_path`
exists. It does not (conftest creates app but does not store the path
on app.state). The FK test would have raised RuntimeError before
reaching the assertion. Correction: rewrote the test with its own
`TestClient(create_app(tmp_path/"fk.db"))`, no conftest change.

Third weak check: `test_get_issues_sorted_by_created_at_then_id` had
an unused paginated branch (`data["items"]`) — the app always returns
a plain list. Simplified.

## 12. AI-бюджет

| # | Request | Mode | Purpose |
|---|---|---|---|
| 1 | T_AI generation | chat (separate) | 12 pytest tests for gaps |
| 2 | fix M1 | chat + tracker-slice v1, slice B | minimal fix for CLOSED->OPEN |
| 3 | fix M3 | none (manual) | parameterized INSERT |
| 4 | Bandit review | scanner (not AI) | static analysis |

Total AI requests: 2 (T_AI, fix M1) + 1 optional (fix M3 not used).
Agentic tasks: 1 (fix M1 with tracker-slice v1).
Within methodical budget (8-15 meaningful requests, up to 4 agentic).
All checks (pytest, ruff, bandit) run locally by student.

## 13. Traceability

AC → T1 tests: see `docs/traceability-lr3.md`.
Status matrix 9/9 explicitly covered by `test_status_matrix_all_nine_pairs`.

## Обмеження
- Один розробник, один репозиторій
- Мутації вибіркові (3), не повний mutation testing
- Bandit precision оцінена на малій вибірці (5 claims), не є статистично значущою
- AI не мав доступу до репозиторію, не запускав pytest/ruff

