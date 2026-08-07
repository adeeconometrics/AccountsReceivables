"""Baseline tests for the FastAPI app factory."""

from fastapi.testclient import TestClient

from src.app import create_app


def test_health_returns_ok() -> None:
    app = create_app()
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
