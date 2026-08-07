"""Database engine and session helpers for the AR module.

Follows the TiezAccountingWebApp ``src/db.py`` pattern, without the legacy
schema-compatibility migration monolith.
"""

from collections.abc import Generator
import os

from sqlmodel import Session, SQLModel, create_engine

DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///ar_demo.sqlite")
DATABASE_ECHO = os.environ.get("DATABASE_ECHO", "false").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
DB_DIALECT = DATABASE_URL.split(":", 1)[0]

engine_kwargs: dict[str, object] = {}
if DB_DIALECT == "sqlite":
    engine_kwargs["connect_args"] = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, echo=DATABASE_ECHO, **engine_kwargs)


def init_db() -> None:
    """Create all tables in the database."""
    SQLModel.metadata.create_all(engine)


def get_session() -> Generator[Session, None, None]:
    """Yield a database session (dependency-friendly)."""
    with Session(engine) as session:
        yield session
