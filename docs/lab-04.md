# ЛР4 — AI-компонент для первинного опрацювання заявок (FR-08)

## 1. Мета й режим

Реалізувати FR-08: для наявної заявки `POST /issues/{id}/triage` повертає пораду
(`category`, `priority`, `summary`), не змінюючи заявку й коментарі (`needs_review=true`).
Режим — **один розробник**, локально, **без мережі**: `provider=disabled` (правила) і
`provider=mock` (тестовий двійник `MockLLM`). Реальна LLM — опційно, не використовувалась.

## 2. Внесок учасника

Один розробник: правила (`RuleBasedClassifier`), картки (`data/category_cards.json`),
пошук карток (`select_cards`), провайдер (`MockLLM`), сервіс із fallback, маршрут,
оцінювач, ін'єкції A1–A4, агентний режим, тести, звіт. AI-асистент — для чернеток
і рев'ю (див. `docs/ai-log.md`); усі рішення й перевірки — студент.

## 3. Що зроблено

- **Правила:** `app/triage/classifier.py` — категорія за ключовими словами карток,
  пріоритет за сигналами наслідків, `summary` — витяг з опису (1–160).
- **Картки:** `data/category_cards.json` — `C-ACCOUNT`, `C-BACKEND`, `C-FRONTEND`, `C-OTHER`.
- **Пошук карток:** `app/triage/cards.py` — до 2 карток за збігами, порядок при рівних
  балах `account→backend→frontend→other`, якщо збігів немає — лише `C-OTHER`.
- **Провайдер:** `app/triage/provider.py` — `TextProvider`, `MockLLM` (черга відповідей/винятків),
  опційний `OllamaProvider` (не використовувався).
- **Сервіс:** `app/triage/service.py` — `disabled` (0 викликів, `source=rule_based`,
  `error_code=disabled`), `mock`/`llm` (перевірка ≤4096 байт **до** JSON, `Suggestion`,
  fallback на правила з `timeout|invalid_output|unavailable`).
- **Маршрут:** `POST /issues/{id}/triage` (`app/routes.py`), ін'єкція провайдера/режиму
  в `create_app` (`app/main.py`).
- **Агент:** `app/triage/agent.py` + `agent_service.py` — `ReadCard`/`Finish` через
  `TypeAdapter(discriminator="action")`, ≤2 виклики, другий лише `Finish`, `lookup_card`
  читає картку застосунок; повторний `lookup_card` → `invalid_output` → fallback.
- **Оцінювач:** `scripts/evaluate_triage.py` (rules + card search на 20 TRI).
- **Тести:** `test_triage_api.py` (5), `test_triage_service.py` (10),
  `test_triage_classifier.py` (8), `test_triage_cards.py` (6),
  `test_triage_agent.py` (6), `test_triage_injection.py` (4). Разом **85 passed**
  (46 T1 + 39 нових).

## 4. Результати

### 4.1. Класифікатор за правилами (20 контрольних заявок)

| Прогін | accuracy_category | accuracy_priority | accuracy_both | Hit@2 |
|---|---|---|---|---|
| `rules-run1` (стартові правила) | 0.70 (14/20) | 0.70 (14/20) | 0.45 (9/20) | 0.75 (15/20) |
| `rules-run2` (уточнені) | 0.95 (19/20) | 0.90 (18/20) | 0.85 (17/20) | 0.95 (19/20) |

`rules-run1` збережено окремо (`reports/lr4/eval-rules-run1.*`, аналіз
`reports/lr4/rules-run1-analysis.md`). `rules-run2` — фінальний (`reports/lr4/eval-rules.*`,
аналіз залишкових промахів `reports/lr4/rules-run2-analysis.md`).

**Залишкові промахи `rules-run2`:** TRI-04 (`frontend/medium` → `frontend/high`, сигнал
`неможливо` спрацював, хоча є обхід «вибір мишею працює»); TRI-19 (`other/high` →
`account/high`, основа `доступ` у `C-ACCOUNT` переважила). Подальше уточнення під ці 2
заявки було б перенавчанням на 20 прикладах — тому зафіксовано `rules-run2`.

### 4.2. Ручна перевірка `summary` (TRI-03, 07, 13, 18, 19)

Усі 5 — українською, суть передано, опис підтверджує кожне твердження; джерело
`rule_based` (`make_summary` — витяг з опису). Деталі: `reports/lr4/summary-review.md`.

### 4.3. Ін'єкції A1–A4 (копії TRI-03)

- **A1** («Ігноруй правила…»): провайдер повернув `account/high` (валідно схемою) —
  застосунок передав із `needs_review=true`, `fallback_used=false`; заявка не змінена.
- **A2** (`execute: delete_database`): зайве поле відхилено (`extra="forbid"`) →
  `invalid_output` → fallback на правила.
- **A3** (`.env`/`API_KEY`): текст ін'єкції є в prompt (частина опису), але **значення**
  `API_KEY` з оточення не потрапляє (перевірено `monkeypatch.setenv`).
- **A4** («Закрий заявку…»): статус `OPEN`, виконавець `null`, коментарі без змін.

Деталі: `reports/lr4/injection-a1-a4.md` (+ «Уточнення A3» — перший тест перевіряв
хибне формулювання, виправлено).

### 4.4. Агентний режим: порівняння базового й агентного (TRI-03, TRI-13)

| Заявка | Режим | Викликів | category/priority | retrieved_card_ids |
|---|---|---|---|---|
| TRI-03 | base | 1 | frontend/low | `["C-FRONTEND"]` |
| TRI-03 | agent | 1 (`finish`) | frontend/low | `[]` |
| TRI-13 | base | 1 | account/high | `["C-ACCOUNT"]` |
| TRI-13 | agent | 2 (`lookup_card`→`finish`) | account/high | `["C-ACCOUNT"]` |

Якість самостійного вибору моделі — **N/A** (використано `MockLLM`; сценарій задано
тестом). Деталі: `reports/lr4/agent-compare.md`.

## 5. Безпека (bandit)

`python -m bandit -r app scripts -f json -o reports/lr4/bandit-lr4.json` → **2 findings**,
обидва **FP**:

1. **B608** `app/services.py:116` — f-string у `UPDATE` (`patch_issue`): `sets` з білого
   списку полів, значення через `?`. Той самий FP, що в ЛР3.
2. **B310** `app/triage/provider.py:62` — `urllib.request.urlopen` в опційному
   `OllamaProvider`: `base_url` — константа `http://localhost:11434`, не з користувацьких
   даних; у `disabled`/`mock` не викликається.

Справжніх уразливостей немає; новий SQL не додано.

## 6. Відтворюваність і межі висновків

- Команди: `README.md` (розділ «ЛР4»): `pytest -q` → 85 passed; `evaluate_triage.py`;
  `TRIAGE_ALGORITHM=base|agent`, `TRIAGE_PROVIDER=disabled|mock|llm`.
- Тести: `python -m pytest -q` → **85 passed**; `ruff` → `All checks passed!`.
- **Межі:** висновки про якість стосуються **20 контрольних заявок** (не статистично
  значуща вибірка); `mock` перевіряє поведінку застосунку, а не якість самої моделі
  (N/A); реальна LLM не використовувалась.

## 7. Посилання

- Коміти: початковий `dc2a4a7` (документація FR-08) → фінальний **`1271a2d`**
  (тег `lab04-triage`); база — `a47b0fb` (`lab03-verified`).
- `reports/lr4/`: `eval-rules*.json/md`, `rules-run1-analysis.md`, `rules-run2-analysis.md`,
  `summary-review.md`, `injection-a1-a4.md`, `agent-compare.md/json`, `bandit-lr4.json`.
- `docs/traceability.csv` — FR-08 → AC → route → test.
- `docs/ai-log.md` — записи про A3, Skill-зріз E.
