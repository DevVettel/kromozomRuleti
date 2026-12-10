from conftest import make_client
from fastapi.testclient import TestClient

from app import __version__


def test_health_reports_database_ok(client: TestClient) -> None:
    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__
    assert body["database"] == "ok"


def test_health_without_database_is_still_ok(client_without_database: TestClient) -> None:
    # Docker CI işi ve DB'siz yerel çalıştırma: analiz uçları DB'siz de çalışır.
    response = client_without_database.get("/health")

    assert response.status_code == 200
    assert response.json()["database"] == "not_configured"


def test_health_returns_503_when_database_unreachable() -> None:
    client = make_client("postgresql://kromozom:x@127.0.0.1:1/yok")

    response = client.get("/health")

    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"


def test_unknown_api_route_returns_404(client: TestClient) -> None:
    response = client.get("/api/olmayan-yol")

    assert response.status_code == 404
