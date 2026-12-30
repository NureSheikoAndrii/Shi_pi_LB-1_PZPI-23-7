"""Pydantic schemas for triage suggestions and route responses."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

Category = Literal["frontend", "backend", "account", "other"]
Priority = Literal["low", "medium", "high"]
Source = Literal["llm", "mock", "rule_based"]
ErrorCode = Literal["timeout", "invalid_output", "unavailable", "disabled"]


class Suggestion(BaseModel):
    """Validated AI suggestion (provider output or rule-based fallback)."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        str_strip_whitespace=True,
    )

    category: Category
    priority: Priority
    summary: str = Field(min_length=1, max_length=160)


class TriageResponse(BaseModel):
    """External response of POST /issues/{id}/triage."""

    model_config = ConfigDict(extra="forbid")

    issue_id: int
    suggestion: Suggestion
    source: Source
    fallback_used: bool
    error_code: Optional[ErrorCode]
    needs_review: bool = True
    retrieved_card_ids: list[str] = Field(default_factory=list)
    latency_ms: int = Field(ge=0)
