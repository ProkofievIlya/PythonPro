import pytest

from bookstore import health as health_module

pytestmark = [pytest.mark.unit, pytest.mark.django_db]


def test_health_ok(client):
    response = client.get("/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok", "cache": "ok"}


def test_health_ignores_unknown_host(client):
    response = client.get("/health/", HTTP_HOST="internal-10-0-0-1")

    assert response.status_code == 200


def test_health_returns_503_when_cache_fails(client, monkeypatch):
    monkeypatch.setattr(health_module, "_check_cache", lambda: "error: ConnectionError")

    response = client.get("/health/")

    assert response.status_code == 503
    assert response.json()["status"] == "error"
    assert response.json()["cache"] == "error: ConnectionError"


def test_health_returns_503_when_database_fails(client, monkeypatch):
    monkeypatch.setattr(health_module, "_check_database", lambda: "error: OperationalError")

    response = client.get("/health/")

    assert response.status_code == 503
    assert response.json()["database"] == "error: OperationalError"
