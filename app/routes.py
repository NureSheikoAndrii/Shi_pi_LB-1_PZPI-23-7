"""HTTP layer: converts service results to HTTP responses."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from . import services
from .schemas import CommentCreate, IssueCreate, IssuePatch, StatusUpdate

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
def list_issues(
    request: Request,
    status: str | None = None,
    priority: str | None = None,
):
    # Validate filter values against the allowed sets (422 on unknown).
    if status is not None and status not in ("OPEN", "IN_PROGRESS", "CLOSED"):
        raise HTTPException(status_code=422, detail="Invalid status filter")
    if priority is not None and priority not in ("low", "medium", "high"):
        raise HTTPException(status_code=422, detail="Invalid priority filter")
    return services.list_issues_filtered(_db(request), status=status, priority=priority)

@router.get("/issues/{issue_id}")
def get_issue(issue_id: int, request: Request):
    issue = services.get_issue(_db(request), issue_id)
    if issue is None:
        raise HTTPException(status_code=404, detail="Issue not found")
    return issue


@router.patch("/issues/{issue_id}")
def patch_issue(issue_id: int, payload: IssuePatch, request: Request):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        # Empty body {} -> 422 per spec.
        raise HTTPException(status_code=422, detail="Empty patch body")
    outcome, issue = services.patch_issue(_db(request), issue_id, changes)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    if outcome == "conflict":
        raise HTTPException(status_code=409, detail="Issue is CLOSED")
    if outcome == "invalid_assignee":
        raise HTTPException(status_code=422, detail="Unknown assignee_id")
    return issue


@router.patch("/issues/{issue_id}/status")
def change_status(issue_id: int, payload: StatusUpdate, request: Request):
    outcome, issue = services.change_status(
        _db(request), issue_id, payload.status
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    if outcome == "conflict":
        raise HTTPException(status_code=409, detail="Forbidden status transition")
    return issue

@router.post("/issues/{issue_id}/comments", status_code=201)
def add_comment(issue_id: int, payload: CommentCreate, request: Request):
    outcome, comment = services.add_comment(
        _db(request), issue_id, payload.author_id, payload.text
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    return comment


@router.get("/issues/{issue_id}/comments")
def list_comments(issue_id: int, request: Request):
    outcome, comments = services.list_comments(_db(request), issue_id)
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    return comments


@router.post("/issues/{issue_id}/triage")
def triage_issue(issue_id: int, request: Request):
    algorithm = getattr(request.app.state, "algorithm", "base")
    if algorithm == "agent":
        from .triage.agent_service import triage_agent as _triage
    else:
        from .triage.service import triage_issue as _triage

    provider = getattr(request.app.state, "provider", None)
    mode = getattr(request.app.state, "provider_mode", "disabled")
    outcome, resp = _triage(
        request.app.state.db_path, issue_id, provider, mode
    )
    if outcome == "not_found":
        raise HTTPException(status_code=404, detail="Issue not found")
    return resp.model_dump()
