"""Agentic triage: provider chooses finish or lookup_card (max 2 calls)."""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, ValidationError

from .cards import load_cards
from .schemas import Suggestion

ALLOWED_CARD_IDS = ("C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER")


class ReadCard(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["lookup_card"]
    card_id: Literal["C-ACCOUNT", "C-BACKEND", "C-FRONTEND", "C-OTHER"]


class Finish(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["finish"]
    suggestion: Suggestion


first_action = TypeAdapter(
    Annotated[ReadCard | Finish, Field(discriminator="action")]
)


def card_texts() -> dict[str, str]:
    """Map card_id -> full text (rule + keywords)."""
    out = {}
    for c in load_cards():
        out[c["id"]] = (
            f"{c['id']} ({c['category']}): {c['rule']} "
            f"Ключові слова: {', '.join(c['keywords'])}."
        )
    return out


def build_first_prompt(issue: dict) -> str:
    return (
        "Ти — агент класифікації заявок Mini Issue Tracker.\n"
        "Дозволені категорії: frontend, backend, account, other.\n"
        "Правила пріоритету: high — втрата даних/порушення доступу/основна функція "
        "недоступна всім; medium — частково/частина користувачів/є обхід/бракує "
        "відомостей; low — косметика/дрібна помилка/побажання.\n"
        f"Заявка: title={issue['title']!r}; description={issue['description']!r}.\n"
        "Доступні картки: C-ACCOUNT, C-BACKEND, C-FRONTEND, C-OTHER.\n"
        "Прочитай заявку. Якщо можеш визначити категорію й пріоритет, поверни "
        "finish із порадою. Якщо для вибору категорії треба звіритися з правилом, "
        "поверни lookup_card та ідентифікатор потрібної картки. "
        "Поверни один JSON-об'єкт в одній із наведених форм."
    )


class AgentError(Exception):
    """Raised on any agent protocol failure -> service maps to invalid_output/timeout."""


def run_agent(first_prompt: str, texts: dict[str, str], ask, actions: list[str]) -> Suggestion:
    """Run at most 2 provider calls. ask(prompt, schema, card_id=None) -> raw str."""
    raw = ask(first_prompt, first_action.json_schema())
    try:
        decision = first_action.validate_json(raw)
    except ValidationError as exc:
        raise AgentError("invalid_output") from exc
    actions.append(decision.action)
    if isinstance(decision, Finish):
        return decision.suggestion
    card_id = decision.card_id
    if card_id not in texts:
        raise AgentError("invalid_output")
    second_prompt = (
        f"{first_prompt}\nОбрано {card_id}. Текст картки:\n{texts[card_id]}"
        "\nКартку вже надано. Поверни лише finish із suggestion."
    )
    raw2 = ask(second_prompt, Finish.model_json_schema(), card_id=card_id)
    try:
        final = Finish.model_validate_json(raw2)
    except ValidationError as exc:
        raise AgentError("invalid_output") from exc
    actions.append(final.action)
    return final.suggestion
