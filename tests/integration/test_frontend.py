from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import create_app

INDEX_HTML = "<!doctype html><title>Kromozom Ruleti</title><div id='root'></div>"


@pytest.fixture
def dist_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    (tmp_path / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "app.js").write_text("console.log('ok');", encoding="utf-8")
    monkeypatch.setenv("FRONTEND_DIST_DIR", str(tmp_path))
    get_settings.cache_clear()
    yield tmp_path
    get_settings.cache_clear()


def test_root_serves_index_html(dist_dir: Path) -> None:
    client = TestClient(create_app())

    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Kromozom Ruleti" in response.text


def test_static_asset_is_served(dist_dir: Path) -> None:
    client = TestClient(create_app())

    response = client.get("/assets/app.js")

    assert response.status_code == 200
    assert "console.log" in response.text


def test_client_side_route_falls_back_to_index(dist_dir: Path) -> None:
    client = TestClient(create_app())

    response = client.get("/paylas/abc123")

    assert response.status_code == 200
    assert "Kromozom Ruleti" in response.text


def test_health_is_not_shadowed_by_frontend(dist_dir: Path) -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_unknown_api_route_returns_json_404(dist_dir: Path) -> None:
    client = TestClient(create_app())

    response = client.get("/api/olmayan-uc")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_path_traversal_does_not_escape_dist(dist_dir: Path) -> None:
    (dist_dir.parent / "gizli.txt").write_text("gizli", encoding="utf-8")
    client = TestClient(create_app())

    response = client.get("/..%2Fgizli.txt")

    assert "gizli" not in response.text
