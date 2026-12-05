# Архітектура

Мінімальна архітектура Mini Issue Tracker: **3 компоненти**, **3 сутності**, точка підключення AI-класифікатора для ЛР4 (без реального виклику).

---

## 1. Схема компонентів (3 компоненти)

```mermaid
flowchart LR
    Client[Клієнт / REST API] --> Routes[HTTP routes<br/>FastAPI]
    Routes --> Schemas[schemas<br/>валідація входу]
    Routes --> Service[service<br/>бізнес-правила]
    Service --> DB[(database<br/>SQLite)]
    Service -.-> AI[AI classifier<br/>ЛР4, без виклику]
