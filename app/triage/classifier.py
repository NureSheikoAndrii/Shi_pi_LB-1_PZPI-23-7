"""Rule-based triage classifier (baseline, provider=disabled)."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from .schemas import Suggestion

CARDS_PATH = Path(__file__).resolve().parents[2] / "data" / "category_cards.json"

HIGH_SIGNALS = (
    "втрата даних", "втрату даних", "втрат",
    "порушення контролю", "порушення розмежування", "чужі приватні",
    "недоступн", "неможливо", "обхідного шляху немає", "зупинил",
    "для всіх користувачів", "всім", "500",
)
MEDIUM_SIGNALS = (
    "частин", "частково", "обхідний шлях", "на телефоні", "на комп",
    "іноді", "бракує", "недостатньо", "лише частина", "скидан", "двічі",
    "частина", "прострочен", "повторний запит",
)
LOW_SIGNALS = (
    "косметич", "дрібн", "побажання", "інструкці", "документаці",
    "один піксель", "колір рамки", "поточних збоїв немає", "усі дії працюють",
    "робота не порушена", "несправностей немає", "трохи", "зміщен",
    "справні", "двічі", "інструкцію", "коротшу",
)

_WS = re.compile(r"\s+")


@lru_cache(maxsize=1)
def _load_cards() -> list[dict]:
    with open(CARDS_PATH, encoding="utf-8") as f:
        return json.load(f)["cards"]


def _count_hits(text: str, keywords: list[str]) -> int:
    low = text.lower()
    return sum(1 for kw in keywords if kw.lower() in low)


def classify_category(title: str, description: str) -> str:
    """Pick category by card keyword hits; ties follow account/backend/frontend/other."""
    text = f"{title} {description}"
    best_cat, best_hits = "other", 0
    for card in _load_cards():
        hits = _count_hits(text, card["keywords"])
        if hits > best_hits:
            best_cat, best_hits = card["category"], hits
    return best_cat


def classify_priority(title: str, description: str) -> str:
    """Pick priority by consequence signals (high > medium > low)."""
    text = f"{title} {description}".lower()
    if any(s in text for s in HIGH_SIGNALS):
        return "high"
    if any(s in text for s in MEDIUM_SIGNALS):
        return "medium"
    if any(s in text for s in LOW_SIGNALS):
        return "low"
    return "medium"


def make_summary(title: str, description: str) -> str:
    """Short Ukrainian extract from description, trimmed to 160 chars."""
    base = description.strip() or title.strip()
    base = _WS.sub(" ", base)
    if len(base) > 160:
        base = base[:157].rstrip() + "..."
    return base or "Опис заявки порожній."


class RuleBasedClassifier:
    """Deterministic baseline classifier used for provider=disabled and fallback."""

    def classify(self, title: str, description: str) -> Suggestion:
        return Suggestion(
            category=classify_category(title, description),
            priority=classify_priority(title, description),
            summary=make_summary(title, description),
        )
