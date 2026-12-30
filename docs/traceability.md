# Матриця простежуваності

Кожен формалізований FR (FR-01…FR-07) має ланцюжок: **рішення замовника → формалізоване правило → user story / AC → API → тест**. FR-08 — окремо, без реалізації (ЛР4).

---

## 1. Матриця простежуваності

| FR | User Story / AC | Component / API | Test (implemented, LR2) |
|---|---|---|---|
| FR-01 | US-01 / AC-01-01, AC-01-02, AC-01-03 | `POST /issues` | `test_create_issue_defaults`, `test_title_boundaries` |
| FR-02 | US-02 / AC-02-01, AC-02-02, AC-02-03 | `GET /issues?status&priority` | `test_filter_by_status`, `test_filter_and_intersection`, `test_filter_by_priority_and_unknown_value`, `test_empty_list_returns_empty_array` |
| FR-03 | US-03 / AC-03-01…AC-03-07 | `PATCH /issues/{id}` | `test_patch_partial_and_null_rules`, `test_patch_atomic`, `test_patch_invalid_bodies`, `test_closed_cannot_reopen` |
| FR-04 | US-04 / AC-04-01…AC-04-04 | `PATCH /issues/{id}/status` | `test_status_transitions_allowed_and_same`, `test_closed_cannot_reopen` |
| FR-05 | US-05 / AC-05-01, AC-05-02 | `PATCH /issues/{id}` | `test_assignee_rules` |
| FR-06 | US-06 / AC-06-01, AC-06-02, AC-06-03 | `POST /issues/{id}/comments`, `GET /issues/{id}/comments` | `test_comment_create_and_list`, `test_comment_unknown_issue_and_closed_allowed` |
| FR-07 | US-07 / AC-07-01…AC-07-04 | SQLite + `schemas` | `test_persistence_after_restart`, `test_list_and_get_issue` |

| FR-08 / AC-AI-01…09 | POST /issues/{id}/triage | tests/test_triage_api.py, tests/test_triage_service.py, tests/test_triage_classifier.py, tests/test_triage_cards.py, tests/test_triage_agent.py | scripts/evaluate_triage.py, reports/lr4/ |

**FR-08** (AI-рекомендація) — US-08, без реалізації в ЛР1–ЛР3. Точка підключення — `architecture.md`, розділ 3; ADR-02. Тест — у ЛР4.

---

## 2. Покриття вимог

**Формула:** число FR-01…FR-07, для яких є історія, критерій і тест / 7 × 100%.

| FR | Є US? | Є AC? | Є тест? (LR2) |
|---|---|---|---|
| FR-01 | ✅ | ✅ | ✅ |
| FR-02 | ✅ | ✅ | ✅ |
| FR-03 | ✅ | ✅ | ✅ |
| FR-04 | ✅ | ✅ | ✅ |
| FR-05 | ✅ | ✅ | ✅ |
| FR-06 | ✅ | ✅ | ✅ |
| FR-07 | ✅ | ✅ | ✅ |

**Покриття = 7/7 × 100% = 100%.** Це метрика повноти **специфікації**, а не покриття програмного коду.

**Реалізація в ЛР2:** `python -m pytest -q` → 23 passed; `ruff` → All checks passed!.

---

## 3. Наскрізний ланцюжок (приклад FR-04)

| Крок | Що | Де |
|---|---|---|
| 1. Рішення замовника | «Повернення до попереднього статусу не передбачене. Повторне встановлення вже поточного статусу не змінює заявку і не вважається помилкою. Після закриття статус не може бути змінений. Заявку також можна закрити без проміжного переходу до IN_PROGRESS.» | Методичка, розділ 3 |
| 2. Формалізоване правило | Матриця 3×3: `CLOSED→OPEN` = 409, `CLOSED→IN_PROGRESS` = 409, `CLOSED→CLOSED` = 200 без зміни | `requirements.md`, розділ 2 |
| 3. User Story / AC | US-04 / AC-04-02 (CLOSED→OPEN = 409), AC-04-03 (CLOSED→CLOSED = 200) | `user-stories.md` |
| 4. API | `PATCH /issues/{id}/status` | `api-contract.md`, розділ 7 |
| 5. Реалізований тест | `test_closed_cannot_reopen`, `test_status_transitions_allowed_and_same` | `tests/test_issues.py` (ЛР2) |

**Узгодженість:** назва статусу `CLOSED`, поле `status`, HTTP-код `409` — однакові на всіх кроках.

---

## 4. Перевірка узгодженості назв

| Сутність | Назви | Де перевірено |
|---|---|---|
| Статуси | `OPEN`, `IN_PROGRESS`, `CLOSED` | `requirements.md` (розділ 1, 2), `api-contract.md` (розділи 3, 4, 7), `user-stories.md` (US-02, US-04) |
| Пріоритети | `low`, `medium`, `high` | `requirements.md` (розділ 1), `api-contract.md` (розділи 3, 4, 6), `user-stories.md` (US-02) |
| Поля Issue | `title`, `description`, `status`, `priority`, `assignee_id`, `created_at` | `requirements.md` (розділ 1), `api-contract.md` (усі), `user-stories.md` (усі AC) |
| Поля Comment | `issue_id`, `author_id`, `text`, `created_at` | `requirements.md` (розділ 1), `api-contract.md` (розділи 8, 9) |
| Користувачі | `1` = Agent A, `2` = Agent B | `requirements.md` (розділ 1), `api-contract.md` (розділ 2) |

**Усі назви однакові.**

---

## 5. Перевірка «один HTTP-код на одну помилку»

| Ситуація | Код | Де зафіксовано |
|---|---|---|
| Заявки не існує | `404` | `requirements.md` розділ 4, `api-contract.md` розділи 5, 6, 8, 9 |
| Суперечність стану (заборонений перехід, PATCH на CLOSED) | `409` | `requirements.md` розділ 4, `api-contract.md` розділи 6, 7 |
| Некоректні дані | `422` | `requirements.md` розділ 4, `api-contract.md` розділи 3, 6, 7, 8 |

**Дублювання кодів немає.**

---

## 6. Оновлення ЛР2

У ЛР2 реалізовано FR-01…FR-07 і покрито тестами **T01–T14** (23 тести в `pytest`).
`Future test` з ЛР1 замінено на реальні назви тестів у `tests/test_issues.py` і `tests/test_comments.py`.
FR-08 залишається нереалізованим до ЛР4.
