"""Category card retrieval: pick up to 2 cards by keyword hits (Hit@2)."""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

CARDS_PATH = Path(__file__).resolve().parents[2] / "data" / "category_cards.json"
CATEGORY_ORDER = ("account", "backend", "frontend", "other")
MAX_CARDS = 2

_WORD_RE = re.compile(r"[0-9A-Za-zА-Яа-яІіЇїЄєҐґ_]+")


@lru_cache(maxsize=1)
def load_cards() -> list[dict]:
    with open(CARDS_PATH, encoding="utf-8") as f:
        return json.load(f)["cards"]


def _words(text: str) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(text)]


def _hits(words: list[str], keywords: list[str]) -> int:
    hits = 0
    for kw in keywords:
        kw_low = kw.lower()
        if any(w.startswith(kw_low) for w in words):
            hits += 1
    return hits


def select_cards(title: str, description: str, k: int = MAX_CARDS) -> list[dict]:
    """Return up to k cards with highest positive hit counts.

    Ties follow CATEGORY_ORDER (account, backend, frontend, other).
    If no card has any hits, return only C-OTHER.
    """
    text_words = _words(f"{title} {description}")
    scored = []
    for card in load_cards():
        score = _hits(text_words, card["keywords"])
        scored.append((score, card))
    positive = [(s, c) for s, c in scored if s > 0]
    if not positive:
        return [c for c in load_cards() if c["id"] == "C-OTHER"]
    positive.sort(key=lambda sc: (-sc[0], CATEGORY_ORDER.index(sc[1]["category"])))
    return [c for _, c in positive[:k]]


def selected_card_texts(cards: list[dict]) -> list[str]:
    """Return texts of selected cards (rule + keywords) for the prompt."""
    return [
        f"{c['id']} ({c['category']}): {c['rule']} Ключові слова: {', '.join(c['keywords'])}."
        for c in cards
    ]
