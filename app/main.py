"""App factory. Tests pass a tmp_path DB; prod uses data/app.db."""
from __future__ import annotations

from fastapi import FastAPI

from .database import init_db
from .routes import router

DEFAULT_DB = "data/app.db"


def create_app(db_path: str = DEFAULT_DB) -> FastAPI:
    app = FastAPI(title="Mini Issue Tracker", version="0.1.0")
    app.state.db_path = db_path
    init_db(db_path)
    app.include_router(router)
    return app


app = create_app()