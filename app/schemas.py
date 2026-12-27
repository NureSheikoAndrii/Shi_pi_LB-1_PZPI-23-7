"""Pydantic input schemas. Validates shape only; business rules live in services."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _strip_title(v: str) -> str:
    if not isinstance(v, str):
        raise ValueError("title must be a string")
    return v.strip()


class IssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    priority: Literal["low", "medium", "high"] = "medium"
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v

class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: str
    priority: str
    assignee_id: Optional[int]
    created_at: str