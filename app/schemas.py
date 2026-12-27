"""Pydantic input schemas. Validates shape only; business rules live in services."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

Status = Literal["OPEN", "IN_PROGRESS", "CLOSED"]
Priority = Literal["low", "medium", "high"]


class IssueCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    priority: Priority = "medium"
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v


class IssuePatch(BaseModel):
    """PATCH /issues/{id}. Only allowed fields; null semantics enforced here."""
    model_config = ConfigDict(extra="forbid")

    title: Optional[str] = Field(default=None, min_length=3, max_length=120)
    description: Optional[str] = Field(default=None, max_length=2000)
    priority: Optional[Priority] = None
    assignee_id: Optional[int] = None

    @field_validator("title", mode="before")
    @classmethod
    def _title_trim(cls, v):
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("title", "description", "priority")
    @classmethod
    def _forbid_null(cls, v):
        # These fields may be omitted, but explicit null is 422.
        if v is None:
            raise ValueError("null is not allowed for this field")
        return v


class StatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Status


class IssueOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: str
    priority: str
    assignee_id: Optional[int]
    created_at: str