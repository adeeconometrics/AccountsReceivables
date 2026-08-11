"""FastAPI application factory for the AR module."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from src import models  # noqa: F401
from src.api.v1 import router as v1_router
from src.db import init_db
from src.frontend import router as pages_router

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Initialize the database on startup and tear down on shutdown."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure a FastAPI application instance.

    The factory pattern allows easy test isolation (multiple instances)
    and per-worktree configuration via env overrides.
    """
    app = FastAPI(
        title="AR Worktree Demo API",
        description="Accounts Receivable ERP module - git worktree showcase",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:8000", "http://localhost:8001", "http://localhost:8002"],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    app.include_router(v1_router)
    app.include_router(pages_router)
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/health")
    def health() -> dict[str, str]:
        """Liveness probe."""
        return {"status": "ok"}

    return app
