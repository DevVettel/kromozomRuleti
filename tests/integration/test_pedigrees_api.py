"""/api/pedigrees: kaydet → paylaşım bağlantısıyla aç → güncelle → sil (issue #22)."""

from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.session import Database
from app.db.tables import IndividualRow
from helpers import fixture


def _body(title: str = "Kistik fibrozis ailesi") -> dict[str, Any]:
    return {
        "title": title,
        "description": "Ders 7 ödevi",
        "pedigree": fixture("analyze_request.json"),
    }


def _save(client: TestClient, body: dict[str, Any] | None = None) -> dict[str, Any]:
    response = client.post("/api/pedigrees", json=body or _body())
    assert response.status_code == 201
    return response.json()


def _individual_rows(client: TestClient) -> int:
    database: Database = client.app.state.database  # type: ignore[attr-defined]
    with database.session() as session:
        return session.scalar(select(func.count()).select_from(IndividualRow)) or 0


def test_saved_pedigree_opens_with_share_link(client: TestClient) -> None:
    saved = _save(client)

    response = client.get(f"/api/pedigrees/{saved['slug']}")

    assert response.status_code == 200
    body = response.json()
    assert body["title"] == "Kistik fibrozis ailesi"
    assert body["description"] == "Ders 7 ödevi"
    # Bireyler, ebeveyn bağları ve parametreler kaydedildiği sırayla ve aynen geri gelir.
    assert body["pedigree"] == fixture("analyze_request.json")


def test_saved_pedigree_can_be_analyzed_as_is(client: TestClient) -> None:
    saved = _save(client)
    opened = client.get(f"/api/pedigrees/{saved['slug']}").json()

    response = client.post("/api/analyze", json=opened["pedigree"])

    assert response.status_code == 200
    assert response.json()["best_mode"] == "AR"


def test_slugs_are_unique_and_unguessable(client: TestClient) -> None:
    slugs = {_save(client)["slug"] for _ in range(5)}

    assert len(slugs) == 5
    assert all(len(slug) == 12 for slug in slugs)


def test_labels_and_params_round_trip(client: TestClient) -> None:
    pedigree = {
        "individuals": [
            {"key": "I-1", "label": "Dede", "sex": "M", "phenotype": "affected"},
            {"key": "I-2", "label": "Babaanne", "sex": "F", "phenotype": "unaffected"},
            {"key": "II-1", "sex": "U", "phenotype": "unknown", "father": "I-1", "mother": "I-2"},
        ],
        "params": {"allele_freq": 0.05, "penetrance": 0.8},
    }

    saved = _save(client, {"title": "Etiketli", "pedigree": pedigree})

    assert saved["pedigree"] == {
        "individuals": [
            {**pedigree["individuals"][0], "father": None, "mother": None},
            {**pedigree["individuals"][1], "father": None, "mother": None},
            {**pedigree["individuals"][2], "label": None},
        ],
        "params": pedigree["params"],
    }
    assert saved["description"] == ""


def test_update_replaces_individuals(client: TestClient) -> None:
    saved = _save(client)
    smaller = {
        "title": "Yeni başlık",
        "pedigree": {
            "individuals": [
                {"key": "A", "sex": "M", "phenotype": "affected"},
                {"key": "B", "sex": "F", "phenotype": "unaffected"},
            ]
        },
    }

    response = client.put(f"/api/pedigrees/{saved['slug']}", json=smaller)

    assert response.status_code == 200
    body = response.json()
    assert body["slug"] == saved["slug"]
    assert body["title"] == "Yeni başlık"
    assert [p["key"] for p in body["pedigree"]["individuals"]] == ["A", "B"]
    assert body["created_at"] == saved["created_at"]
    assert body["updated_at"] >= saved["updated_at"]
    assert client.get(f"/api/pedigrees/{saved['slug']}").json() == body
    assert _individual_rows(client) == 2


def test_delete_removes_pedigree_and_its_individuals(client: TestClient) -> None:
    saved = _save(client)

    response = client.delete(f"/api/pedigrees/{saved['slug']}")

    assert response.status_code == 204
    assert client.get(f"/api/pedigrees/{saved['slug']}").status_code == 404
    assert _individual_rows(client) == 0


def test_unknown_slug_returns_404(client: TestClient) -> None:
    for method in ("get", "delete"):
        response = client.request(method, "/api/pedigrees/yok-boyle-bir-sey")
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "not_found"

    response = client.put("/api/pedigrees/yok-boyle-bir-sey", json=_body())
    assert response.status_code == 404


def test_structurally_invalid_pedigree_is_not_saved(client: TestClient) -> None:
    body = _body()
    body["pedigree"]["individuals"][0]["father"] = "yok"

    response = client.post("/api/pedigrees", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_pedigree"
    assert _individual_rows(client) == 0


def test_invalid_update_keeps_old_version(client: TestClient) -> None:
    saved = _save(client)
    body = _body("Bozuk")
    body["pedigree"]["individuals"][0]["father"] = "yok"

    response = client.put(f"/api/pedigrees/{saved['slug']}", json=body)

    assert response.status_code == 422
    assert client.get(f"/api/pedigrees/{saved['slug']}").json() == saved


def test_empty_title_returns_422(client: TestClient) -> None:
    response = client.post("/api/pedigrees", json=_body("   "))

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_without_database_returns_503(client_without_database: TestClient) -> None:
    response = client_without_database.post("/api/pedigrees", json=_body())

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"


def test_unreachable_database_returns_503() -> None:
    from conftest import make_client

    client = make_client("postgresql://kromozom:x@127.0.0.1:1/yok")

    response = client.get("/api/pedigrees/herhangi")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "database_unavailable"
