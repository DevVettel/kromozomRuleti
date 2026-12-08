import pytest
from fastapi.testclient import TestClient

from helpers import fixture, without_elapsed


@pytest.mark.parametrize("kind", ["individual", "child"])
def test_risk_matches_published_example(client: TestClient, kind: str) -> None:
    response = client.post("/api/risk", json=fixture(f"risk_request_{kind}.json"))

    assert response.status_code == 200
    assert without_elapsed(response.json()) == without_elapsed(
        fixture(f"risk_response_{kind}.json")
    )


def test_two_carriers_have_one_in_four_affected_child(client: TestClient) -> None:
    response = client.post("/api/risk", json=fixture("risk_request_child.json"))

    average = response.json()["average"]
    assert average["son"]["affected"] == pytest.approx(0.25, abs=1e-9)
    assert average["daughter"]["affected"] == pytest.approx(0.25, abs=1e-9)


def test_unknown_individual_returns_404(client: TestClient) -> None:
    body = fixture("risk_request_individual.json")
    body["target"]["key"] = "IX-9"

    response = client.post("/api/risk", json=body)

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "unknown_individual"


def test_parent_with_wrong_sex_returns_422(client: TestClient) -> None:
    body = fixture("risk_request_child.json")
    body["target"] |= {"father": "I-2", "mother": "I-1"}

    response = client.post("/api/risk", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "wrong_parent_sex"


def test_unknown_target_type_is_rejected(client: TestClient) -> None:
    body = fixture("risk_request_individual.json")
    body["target"] = {"type": "grandchild", "key": "III-2"}

    response = client.post("/api/risk", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_structural_error_is_checked_before_target(client: TestClient) -> None:
    body = fixture("risk_request_individual.json")
    body["pedigree"]["individuals"][0]["mother"] = "olmayan"

    response = client.post("/api/risk", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_pedigree"
