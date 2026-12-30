# Mini Issue Tracker — ЛР1: Вимоги та проєктування з AI-асистентом

Один розробник. Мета — перетворити нечіткий запит замовника на **перевірювану специфікацію** невеликого сервісу обліку заявок, використовуючи AI-асистента **критично**, а не для безконтрольної генерації документації.

**Код у ЛР1 не реалізується** — це етап вимог і проєктування. Реалізація — у ЛР2, тестування — у ЛР3, AI-рекомендація — у ЛР4.

---

## Артефакти

| Файл | Що містить |
|---|---|
| [`docs/requirements.md`](docs/requirements.md) | Модель даних (User, Issue, Comment), матриця переходів 3×3, правила PATCH, каталог помилок, сортування, NFR |
| [`docs/user-stories.md`](docs/user-stories.md) | 7 user stories (FR-01…FR-07) + US-08 без реалізації, критерії приймання Given/When/Then |
| [`docs/api-contract.md`](docs/api-contract.md) | 9 API методів, приклади запитів/відповідей, приклади помилок (404/409/422) |
| [`docs/architecture.md`](docs/architecture.md) | 3 компоненти (routes, service, database), 3 сутності, точка підключення AI для ЛР4 |
| [`docs/adr.md`](docs/adr.md) | 2 ADR: SQLite + локальний запуск; ізоляція AI-компонента |
| [`docs/traceability.md`](docs/traceability.md) | Матриця простежуваності FR → US/AC → API → тест; покриття 100% |
| [`docs/ai-log.md`](docs/ai-log.md) | Журнал AI-взаємодій: Запис 0 (до AI), Запис 1 (критичний діалог з ChatGPT), Запис 2 (перехресна перевірка) |
| [`docs/ai-responses/`](docs/ai-responses/) | Повні тексти відповідей AI |

---

## Ключові рішення (з ai-log.md)

- **Порожній PATCH body `{}`** → `422` (немає що змінювати).
- **`null` для title/description/priority** → `422`; `null` дозволений лише для `assignee_id`.
- **Невідоме поле в PATCH** → `422` (суворо).
- **Атомарність PATCH:** одна некоректна зміна → `422`, жодна зміна не зберігається.
- **CLOSED→CLOSED** → `200` без зміни (не 409); **CLOSED→OPEN/IN_PROGRESS** → `409`.
- **Сортування:** `created_at ASC, id ASC` (tiebreaker за `id`).

---

## Що НЕ входить до обсягу

Реєстрація, паролі, OAuth, рольова авторизація, email-сповіщення, вкладення, видалення заявок, повнотекстовий пошук, пагінація, складний frontend, Docker, хмарне розгортання, векторна база. FR-08 (AI-рекомендація) — тільки ЛР4.

---

## Запуск коду

Код буде в ЛР2 (Python, FastAPI, SQLite, pytest). У ЛР1 — лише специфікація.

---

## Відео-захист

Посилання на відео:

## ЛР4 — AI-компонент (FR-08)

### Запуск без мережі

```bash
source .venv/Scripts/activate
TRIAGE_PROVIDER=disabled TRIAGE_ALGORITHM=base python -m uvicorn app.main:app --reload
```

### Тести (T1 + нові)

```bash
python -m pytest -q                              # 85 passed
python -m pytest tests/test_triage_agent.py -q   # 6 passed
```

### Оцінювач

```bash
python scripts/evaluate_triage.py --run-id rules-run2
# або: python -m scripts.evaluate_triage --run-id rules-run2
```

### Перемикач агента

- `TRIAGE_ALGORITHM=base` (дефолт) — базовий алгоритм;
- `TRIAGE_ALGORITHM=agent` — агентний режим (`finish` / `lookup_card`);
- `TRIAGE_PROVIDER=disabled|mock|llm` — режим провайдера.
