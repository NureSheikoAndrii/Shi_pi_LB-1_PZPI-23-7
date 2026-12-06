# Матриця простежуваності

Кожен формалізований FR (FR-01…FR-07) має ланцюжок: **рішення замовника → формалізоване правило → user story / AC → API → майбутній тест**. FR-08 — окремо, без реалізації (ЛР4).

---

## 1. Матриця простежуваності

| FR | User Story / AC | Component / API | Future test |
|---|---|---|---|
| FR-01 | US-01 / AC-01-01, AC-01-02, AC-01-03 | `POST /issues` | `test_create_issue_defaults`, `test_create_issue_title_too_short`, `test_create_issue_min_title` |
| FR-02 | US-02 / AC-02-01, AC-02-02, AC-02-03 | `GET /issues?status&priority` | `test_filter_by_status`, `test_filter_and`, `test_filter_empty` |
| FR-03 | US-03 / AC-03-01…AC-03-07 | `PATCH /issues/{id}` | `test_patch_partial`, `test_patch_null_assignee`, `test_patch_atomic`, `test_patch_closed_409`, `test_patch_empty_body`, `test_patch_null_title`, `test_patch_unknown_field` |
| FR-04 | US-04 / AC-04-01…AC-04-04 | `PATCH /issues/{id}/status` | `test_status_transition`, `test_closed_cannot_reopen`, `test_closed_same_status_ok`, `test_open_to_closed_direct` |
| FR-05 | US-05 / AC-05-01, AC-05-02 | `PATCH /issues/{id}` | `test_assignee_set`, `test_assignee_unknown_422` |
| FR-06 | US-06 / AC-06-01, AC-06-02, AC-06-03 | `POST /issues/{id}/comments`, `GET /issues/{id}/comments` | `test_comment_create`, `test_comment_on_closed_ok`, `test_comment_empty_422` |
| FR-07 | US-07 / AC-07-01…AC-07-04 | SQLite + `schemas` | `test_persistence_after_restart`, `test_invalid_json_422`, `test_get_missing_404`, `test_ordering` |

**FR-08** (AI-рекомендація) — US-08, без реалізації в ЛР1–ЛР3. Точка підключення — `architecture.md`, розділ 3; ADR-02. Тест — у ЛР4.

---

## 2. Покриття вимог

**Формула:** число FR-01…FR-07, для яких є історія, критерій і майбутній тест / 7 × 100%.

| FR | Є US? | Є AC? | Є тест? |
|---|---|---|---|
| FR-01 | ✅ | ✅ | ✅ |
| FR-02 | ✅ | ✅ | ✅ |
| FR-03 | ✅ | ✅ | ✅ |
| FR-04 | ✅ | ✅ | ✅ |
| FR-05 | ✅ | ✅ | ✅ |
| FR-06 | ✅ | ✅ | ✅ |
| FR-07 | ✅ | ✅ | ✅ |

**Покриття = 7/7 × 100% = 100%.** Це метрика повноти **специфікації**, а не покриття програмного коду.

---

## 3. Наскрізний ланцюжок (приклад FR-04)

| Крок | Що | Де |
|---|---|---|
| 1. Рішення замовника | «Повернення до попереднього статусу не передбачене. Повторне встановлення вже поточного статусу не змінює заявку і не вважається помилкою. Після закриття статус не може бути змінений. Заявку також можна закрити без проміжного переходу до IN_PROGRESS.» | Методичка, розділ 3 |
| 2. Формалізоване правило | Матриця 3×3: `CLOSED→OPEN` = 409, `CLOSED→IN_PROGRESS` = 409, `CLOSED→CLOSED` = 200 без зміни | `requirements.md`, розділ 2 |
| 3. User Story / AC | US-04 / AC-04-02 (CLOSED→OPEN = 409), AC-04-03 (CLOSED→CLOSED = 200) | `user-stories.md` |
| 4. API | `PATCH /issues/{id}/status` | `api-contract.md`, розділ 7 |
| 5. Майбутній тест | `test_closed_cannot_reopen`, `test_closed_same_status_ok` | ЛР3 |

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
