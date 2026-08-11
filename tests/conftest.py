"""Shared pytest fixtures for the AR module."""

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel


@pytest.fixture()
def db_engine():
    """Shared in-memory SQLite engine with FK enforcement for each test.

    ``StaticPool`` keeps a single connection so every session opened during a
    test sees the same in-memory database.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session(db_engine):
    """A database session bound to the in-memory engine."""
    with Session(db_engine) as session:
        yield session
