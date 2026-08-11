"""API test fixtures: an app whose session dependency is overridden per test."""

from fastapi.testclient import TestClient
import pytest
from sqlmodel import Session

from src.app import create_app
from src.db import get_session


@pytest.fixture()
def client(db_engine):
    """A FastAPI TestClient bound to the in-memory test engine."""
    app = create_app()

    def override_get_session():
        with Session(db_engine) as session:
            yield session

    app.dependency_overrides[get_session] = override_get_session
    return TestClient(app)
