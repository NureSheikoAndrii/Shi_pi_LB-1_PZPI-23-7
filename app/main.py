"""App factory. Tests pass a tmp_path DB; prod uses data/app.db."""
from __future__ import annotations

import os

from fastapi import FastAPI

from .database import init_db
from .routes import router

DEFAULT_DB = "data/app.db"


def create_app(
    db_path: str = DEFAULT_DB,
    provider_mode: str | None = None,
    provider=None,
    algorithm: str | None = None,
) -> FastAPI:
    app = FastAPI(title="Mini Issue Tracker", version="0.1.0")
    app.state.db_path = db_path
    app.state.provider_mode = provider_mode or os.environ.get("TRIAGE_PROVIDER", "disabled")
    app.state.provider = provider
    app.state.algorithm = algorithm or os.environ.get("TRIAGE_ALGORITHM", "base")
    init_db(db_path)
    app.include_router(router)
    return app


app = create_app()
