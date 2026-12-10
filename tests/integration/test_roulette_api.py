import pytest
from fastapi.testclient import TestClient

from helpers import fixture, without_elapsed


def test_roulette_matches_published_example(client: TestClient) -> None:
    response = client.post("/api/roulette", json=fixture("roulette_request.json"))

    assert response.status_code == 200
    assert without_elapsed(response.json()) == without_elapsed(fixture("roulette_response.json"))


def test_same_seed_same_children_over_http(client: TestClient) -> None:
    body = {**fixture("roulette_request.json"), "n": 500, "seed": 7}

    first = client.post("/api/roulette", json=body).json()
    second = client.post("/api/roulette", json=body).json()

    assert first["children"] == second["children"]


def test_missing_seed_is_generated_and_reproducible(client: TestClient) -> None:
    body = fixture("roulette_request.json")
    del body["seed"]

    first = client.post("/api/roulette", json=body).json()
    replay = client.post("/api/roulette", json={**body, "seed": first["seed"]}).json()

    assert 0 <= first["seed"] <= 2**31 - 1
    assert replay["children"] == first["children"]


def test_carriers_converge_to_one_quarter(client: TestClient) -> None:
    body = {**fixture("roulette_request.json"), "n": 10_000, "seed": 2026}

    result = client.post("/api/roulette", json=body).json()

    assert result["mode"] == "AR"
    assert result["expected_affected"] == pytest.approx(0.25, abs=1e-9)
    assert result["affected_count"] / 10_000 == pytest.approx(0.25, abs=0.02)


def test_unknown_parent_returns_404(client: TestClient) -> None:
    body = {**fixture("roulette_request.json"), "father": "IX-9"}

    response = client.post("/api/roulette", json=body)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "unknown_individual"


def test_inconsistent_mode_returns_422(client: TestClient) -> None:
    body = {**fixture("roulette_request.json"), "mode": "AD"}

    response = client.post("/api/roulette", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "mode_inconsistent"


@pytest.mark.parametrize("n", [0, 10_001])
def test_child_count_out_of_range_returns_422(client: TestClient, n: int) -> None:
    body = {**fixture("roulette_request.json"), "n": n}

    response = client.post("/api/roulette", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_structurally_invalid_pedigree_returns_422(client: TestClient) -> None:
    body = fixture("roulette_request.json")
    body["pedigree"]["individuals"][0]["father"] = "yok"

    response = client.post("/api/roulette", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_pedigree"
