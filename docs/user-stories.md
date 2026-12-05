# User Stories та критерії приймання

Кожна історія має ідентифікатор US-xx, роль, дію, користь, посилання на FR та щонайменше два критерії: позитивний і граничний/негативний. Критерії описують **спостережувану поведінку** (HTTP-код, стан даних), а не внутрішній код.

---

## US-01. Створення заявки

**Як** учасник команди, **я хочу** створити заявку з назвою й описом, **щоб** зафіксувати проблему.
**FR:** FR-01

- **AC-01-01 (позитивний):** Given валідні `title="Bug login"` і `description="не працює"`, When `POST /issues`, Then `201`, `status=OPEN`, `priority=medium`, `assignee_id=null`, `created_at` у UTC.
- **AC-01-02 (негативний):** Given `title="ab"` (2 символи після trim), When `POST /issues`, Then `422`, заявка не створена.
- **AC-01-03 (граничний):** Given `title="abc"` (3 символи) і `description` відсутній, When `POST /issues`, Then `201`, `description=""`.

---

## US-02. Перегляд і фільтрація

**Як** учасник команди, **я хочу** бачити список заявок з фільтрами status і priority, **щоб** швидко знаходити потрібні.
**FR:** FR-02

- **AC-02-01 (позитивний):** Given є заявки з різними статусами, When `GET /issues?status=OPEN`, Then `200` і лише OPEN.
- **AC-02-02 (AND):** Given є OPEN+high і OPEN+low, When `GET /issues?status=OPEN&priority=high`, Then `200` і лише OPEN+high.
- **AC-02-03 (порожній):** Given немає заявок зі `status=CLOSED`, When `GET /issues?status=CLOSED`, Then `200` і `[]`.

---

## US-03. Часткове редагування

**Як** учасник команди, **я хочу** змінити частину полів заявки, **щоб** виправити дані без перезапису всього.
**FR:** FR-03

- **AC-03-01 (позитивний):** Given заявка OPEN, When `PATCH /issues/1 {"title":"New"}`, Then `200`, `title` змінено, інші поля без змін.
- **AC-03-02 (null assignee):** Given `assignee_id=1`, When `PATCH {"assignee_id":null}`, Then `200`, `assignee_id=null`.
- **AC-03-03 (атомарність):** Given валідний `title` і невалідний `priority="urgent"`, When `PATCH`, Then `422`, `title` **НЕ** змінився.
- **AC-03-04 (закрита):** Given `status=CLOSED`, When `PATCH {"title":"X"}`, Then `409`, `title` без змін (PATCH заборонено для CLOSED).
- **AC-03-05 (порожній body):** Given `{}`, When `PATCH /issues/1`, Then `422`, без змін (порожній body — немає що змінювати).
- **AC-03-06 (null для title):** Given `{"title":null}`, When `PATCH`, Then `422`, без змін (null не допускається для title).
- **AC-03-07 (невідоме поле):** Given `{"status":"CLOSED"}` через PATCH (не через `/status`), When `PATCH`, Then `422`, без змін (status змінюється лише через /status).

---

## US-04. Керування статусом

**Як** учасник команди, **я хочу** змінювати статус заявки, **щоб** відобразити її поточний стан.
**FR:** FR-04

- **AC-04-01 (позитивний):** Given OPEN, When `PATCH /issues/1/status {"status":"IN_PROGRESS"}`, Then `200`, `status=IN_PROGRESS`.
- **AC-04-02 (заборонений):** Given CLOSED, When `PATCH status {"status":"OPEN"}`, Then `409`, `status` залишається CLOSED.
- **AC-04-03 (той самий):** Given CLOSED, When `PATCH status {"status":"CLOSED"}`, Then `200` без зміни (успіх, не 409).
- **AC-04-04 (OPEN→CLOSED):** Given OPEN, When `PATCH status {"status":"CLOSED"}`, Then `200`, `status=CLOSED` (закриття без проміжного IN_PROGRESS).

---

## US-05. Призначення виконавця

**Як** учасник команди, **я хочу** призначити або зняти виконавця, **щоб** знати, хто працює над заявкою.
**FR:** FR-05

- **AC-05-01 (позитивний):** Given `assignee_id=null`, When `PATCH {"assignee_id":2}`, Then `200`, `assignee_id=2`.
- **AC-05-02 (невідомий):** Given `assignee_id=null`, When `PATCH {"assignee_id":99}`, Then `422`, без змін.

---

## US-06. Коментарі

**Як** учасник команди, **я хочу** додавати і читати коментарі до заявки, **щоб** обговорювати проблему.
**FR:** FR-06

- **AC-06-01 (позитивний):** Given заявка існує, When `POST /issues/1/comments {"author_id":1,"text":"ok"}`, Then `201`, коментар з `created_at`.
- **AC-06-02 (закрита — дозволено):** Given `status=CLOSED`, When `POST comments`, Then `201`, коментар додано.
- **AC-06-03 (порожній текст):** Given `text=""`, When `POST comments`, Then `422`, коментар не створено.

---

## US-07. Збереження та валідація

**Як** учасник команди, **я хочу** щоб дані зберігалися після перезапуску і некоректні запити відхилялися, **щоб** система була надійною.
**FR:** FR-07

- **AC-07-01 (персистентність):** Given створено заявку, When перезапуск сервера, Then `GET /issues/1` повертає ту ж заявку.
- **AC-07-02 (невалідний JSON):** Given body не є JSON, When `POST /issues`, Then `422`.
- **AC-07-03 (неіснуюча заявка):** When `GET /issues/999`, Then `404`.
- **AC-07-04 (порядок):** Given створено 3 заявки, When `GET /issues`, Then вони в порядку `created_at ASC, id ASC`.

---

## US-08 (майбутня, ЛР4 — БЕЗ реалізації зараз). AI-рекомендація

**Як** учасник команди, **я хочу** отримати рекомендацію категорії/пріоритету від AI, **щоб** швидше тріажити заявку.
**FR:** FR-08

**Статус:** не реалізується в ЛР1–ЛР3. У ЛР1 лише точка підключення в архітектурі (`AI classifier`), без виклику моделі. Рекомендація **не змінює заявку автоматично** — людина підтверджує застосування.
