from fastapi.testclient import TestClient

from app import __version__
from app.main import create_app


def test_health_returns_ok_with_version() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == __version__


def test_unknown_api_route_returns_404() -> None:
    client = TestClient(create_app())

    response = client.get("/api/olmayan-yol")

    assert response.status_code == 404
