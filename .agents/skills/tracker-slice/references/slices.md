# Slices A-D — Mini Issue Tracker (LR2)

Contract source of truth: docs/requirements.md and docs/api-contract.md.

## Slice A — Create & Read issues
- Allowed files: app/routes.py, app/services.py, app/schemas.py, app/database.py, tests/test_issues.py
- Docs: requirements.md §Модель даних, §Каталог помилок, §Сортування;
        api-contract.md §3 POST /issues, §4 GET /issues, §5 GET /issues/{id}
- Acceptance:
  * POST /issues -> 201, full issue body; defaults: status=OPEN, priority=medium,
    description="", assignee_id=null; created_at in UTC.
  * title trimmed, length 3..120; 2 or 121 -> 422.
  * GET /issues -> 200, ORDER BY created_at ASC, id ASC; empty -> [].
  * GET /issues/{id} -> 200 or 404.
- Tests: T01, T02, T03

## Slice B — PATCH & status transitions
- Allowed files: app/routes.py, app/services.py, app/schemas.py, tests/test_issues.py
- Docs: requirements.md §PATCH-правила, §Матриця переходів статусів 3x3;
        api-contract.md §6 PATCH /issues/{id}, §7 PATCH /issues/{id}/status
- Acceptance:
  * PATCH allowed fields: title, description, priority, assignee_id.
  * Missing field -> unchanged. assignee_id: null -> unassign (allowed).
  * title/description/priority: null -> 422. Empty body {} -> 422.
  * Unknown field (e.g. status via PATCH) -> 422.
  * Valid + invalid in one body -> 422, atomic (nothing saved).
  * Issue CLOSED -> 409. Issue missing -> 404.
  * Status matrix 3x3: OPEN->OPEN/IN_PROGRESS/CLOSED ok;
    IN_PROGRESS->OPEN 409, ->IN_PROGRESS ok, ->CLOSED ok;
    CLOSED->OPEN/IN_PROGRESS 409, ->CLOSED ok.
- Tests: T07, T08, T09, T10, T14

## Slice C — Comments
- Allowed files: app/routes.py, app/services.py, app/schemas.py, tests/test_comments.py
- Docs: requirements.md §Модель даних (Comment), §Сортування;
        api-contract.md §8 POST /issues/{id}/comments, §9 GET /issues/{id}/comments
- Acceptance:
  * POST -> 201, body {"author_id": 1|2, "text": "..."}; text trimmed, 1..1000;
    empty/whitespace -> 422; unknown author_id -> 422; unknown issue -> 404.
  * Comment on CLOSED issue is ALLOWED (FR-06).
  * GET -> 200, ORDER BY created_at ASC, id ASC; unknown issue -> 404.
- Tests: T11, T12

## Slice D — Filters (status, priority, AND)
- Allowed files: app/services.py, tests/test_issues.py
- Docs: requirements.md §Сортування, §Каталог помилок;
        api-contract.md §4 GET /issues?status&priority
- Acceptance:
  * status only: exact match; 0 matches -> 200 [].
  * priority only: exact match; unknown value -> 422.
  * Both filters: AND (intersection), not union.
  * Pure functions matches_status(issue, value) and matches_priority(issue, value):
    value=None -> True (do not filter); else exact equality; no DB access, no mutation.
- Tests: T04, T05, T06

## Зріз E — Рекомендація FR-08 (ЛР4)

- **API:** `POST /issues/{id}/triage` (без body); відповідь — `TriageResponse`.
- **Критерії приймання:** AC-AI-01…AC-AI-09 (`docs/requirements.md`).
- **Дозволені файли:** `app/triage/*`, `app/routes.py`, `app/main.py`, `tests/test_triage_*.py`, `data/category_cards.json`, `scripts/evaluate_triage.py`.
- **Заборонено:** змінювати специфікацію ЛР1–ЛР3; мутувати заявку/коментарі; додавати залежності.
- **Тести:** `tests/test_triage_api.py`, `test_triage_service.py`, `test_triage_classifier.py`, `test_triage_cards.py`, `test_triage_agent.py`, `test_triage_injection.py`.
