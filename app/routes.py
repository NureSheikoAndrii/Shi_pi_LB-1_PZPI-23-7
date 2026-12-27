"""HTTP layer: converts service results to HTTP responses."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from . import services
from .schemas import IssueCreate

router = APIRouter()


def _db(request: Request) -> str:
    return request.app.state.db_path


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/users")
def users(request: Request):
    return services.list_users(_db(request))


@router.post("/issues", status_code=201)
def create_issue(payload: IssueCreate, request: Request):
    return services.create_issue(_db(request), payload.model_dump())


@router.get("/issues")
def list_issues(request: Request):
    return services.list_issues(_db(request))


@router.get("/issues/{issue_id}")
def get_issue(issue_id: int, request: Request):
    issue = services.get_issue(_db(request), issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")
    return issue