"""Her analiz `analysis_runs`'a süre, boyut ve sonuç özetiyle kaydedilir (issue #23)."""

from conftest import make_client
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.session import Database
from app.db.tables import AnalysisRunRow
from helpers import fixture


def _runs(client: TestClient) -> list[AnalysisRunRow]:
    database: Database = client.app.state.database  # type: ignore[attr-defined]
    with database.session() as session:
        return list(session.scalars(select(AnalysisRunRow)).all())


def test_analysis_is_recorded(client: TestClient) -> None:
    request = fixture("analyze_request.json")

    response = client.post("/api/analyze", json=request)

    assert response.status_code == 200
    [run] = _runs(client)
    assert run.individual_count == len(request["individuals"])
    assert run.duration_ms == response.json()["elapsed_ms"]
    assert run.pedigree_id is None
    assert run.summary["best_mode"] == "AR"
    assert run.summary["modes"]["AR"] == {"status": "consistent", "posterior": 1.0}
    assert run.summary["modes"]["AD"]["status"] == "inconsistent"


def test_structural_error_is_not_recorded(client: TestClient) -> None:
    request = fixture("analyze_request.json")
    request["individuals"][0]["father"] = "yok"

    response = client.post("/api/analyze", json=request)

    assert response.status_code == 422
    assert _runs(client) == []


def test_analysis_works_when_database_is_unreachable() -> None:
    client = make_client("postgresql://kromozom:x@127.0.0.1:1/yok")

    response = client.post("/api/analyze", json=fixture("analyze_request.json"))

    assert response.status_code == 200
    assert response.json()["best_mode"] == "AR"


def test_analysis_works_without_database(client_without_database: TestClient) -> None:
    response = client_without_database.post("/api/analyze", json=fixture("analyze_request.json"))

    assert response.status_code == 200
