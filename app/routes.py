"""HTTP layer: converts service results to HTTP responses."""
from __future__ import annotations

from fastapi import APIRouter, Request

from . import services

router = APIRouter()


def _db(request: Request) -> str:
    return request.app.state.db_path


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/users")
def users(request: Request):
    return services.list_users(_db(request))