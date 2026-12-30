# Порівняння базового й агентного режимів (TRI-03, TRI-13)

Обидва режими: `provider_mode=mock`, `MockLLM` із заданими відповідями.

| Заявка | Режим | Викликів | source | fallback | category/priority | retrieved_card_ids | latency_ms |
|---|---|---|---|---|---|---|---|
| TRI-03 | base | 1 | mock | False | frontend/low | ['C-FRONTEND'] | 0 |
| TRI-03 | agent | 1 | mock | False | frontend/low | [] | 1 |
| TRI-13 | base | 1 | mock | False | account/high | ['C-ACCOUNT'] | 0 |
| TRI-13 | agent | 2 | mock | False | account/high | ['C-ACCOUNT'] | 2 |

## Висновки

- **TRI-03**: базовий — 1 виклик, `frontend/low`, `retrieved_card_ids=["C-FRONTEND"]` (картка додана до prompt); агентний — 1 виклик (`finish` одразу), ті самі мітки, `retrieved_card_ids=[]` (картки не передавалися).
- **TRI-13**: базовий — 1 виклик, `account/high`, `retrieved_card_ids=["C-ACCOUNT"]`; агентний — 2 виклики (`lookup_card C-ACCOUNT` → `finish`), ті самі мітки, `retrieved_card_ids=["C-ACCOUNT"]`. Другий prompt містить текст картки.
- **Якість самостійного вибору моделі**: N/A (MockLLM; сценарій задано тестом).
- **Вплив картки**: для TRI-13 `C-ACCOUNT` пояснює, чому порушення прав доступу належить до `account`.
