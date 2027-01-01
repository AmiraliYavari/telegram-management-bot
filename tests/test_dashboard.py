import os
from fastapi.testclient import TestClient

from dashboard.app import create_app


def test_dashboard_health_is_available():
    client = TestClient(create_app())
    assert client.get("/health").status_code in {200, 503}


def test_dashboard_api_rejects_missing_or_invalid_token(monkeypatch):
    monkeypatch.setenv("DASHBOARD_API_TOKEN", "a" * 40)
    client = TestClient(create_app())
    assert client.get("/api/summary").status_code == 401
    assert client.get("/api/summary", headers={"Authorization": "Bearer " + "b" * 40}).status_code == 401


def test_dashboard_api_requires_long_configured_token(monkeypatch):
    monkeypatch.setenv("DASHBOARD_API_TOKEN", "short")
    client = TestClient(create_app())
    assert client.get("/api/summary", headers={"Authorization": "Bearer short"}).status_code == 401
