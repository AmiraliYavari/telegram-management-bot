from fastapi.testclient import TestClient

from dashboard.app import create_app
from core.persistence import ensure_schema


def test_dashboard_health_is_available():
    ensure_schema()
    client = TestClient(create_app())
    assert client.get("/health").status_code in {200, 503}


def test_dashboard_api_rejects_missing_or_invalid_token(monkeypatch):
    ensure_schema()
    monkeypatch.setenv("DASHBOARD_API_TOKEN", "a" * 40)
    client = TestClient(create_app())
    assert client.get("/api/summary").status_code == 401
    assert client.get("/api/summary", headers={"Authorization": "Bearer " + "b" * 40}).status_code == 401


def test_dashboard_api_requires_long_configured_token(monkeypatch):
    ensure_schema()
    monkeypatch.setenv("DASHBOARD_API_TOKEN", "short")
    client = TestClient(create_app())
    assert client.get("/api/summary", headers={"Authorization": "Bearer short"}).status_code == 401



def test_dashboard_summary_accepts_valid_token(monkeypatch):
    ensure_schema()
    monkeypatch.setenv("DASHBOARD_API_TOKEN", "safe-test-token-" + "x" * 40)
    with TestClient(create_app()) as client:
        response = client.get(
            "/api/summary",
            headers={"Authorization": "Bearer " + "safe-test-token-" + "x" * 40},
        )
        assert response.status_code == 200
        assert "metrics" in response.json()


def test_dashboard_sets_security_headers():
    ensure_schema()
    with TestClient(create_app()) as client:
        response = client.get("/")
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["Cache-Control"] == "no-store"
