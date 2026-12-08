from fastapi.testclient import TestClient

from helpers import fixture, without_elapsed


def test_analyze_matches_published_example(client: TestClient) -> None:
    response = client.post("/api/analyze", json=fixture("analyze_request.json"))

    assert response.status_code == 200
    body = response.json()
    assert without_elapsed(body) == without_elapsed(fixture("analyze_response.json"))
    assert body["elapsed_ms"] >= 0


def test_impossible_mode_is_a_result_not_an_error(client: TestClient) -> None:
    # Etkilenmemiş iki ebeveynin etkilenmiş kızı: AD elenir ama yanıt yine 200'dür (ADR-05).
    response = client.post("/api/analyze", json=fixture("analyze_request.json"))

    modes = {m["mode"]: m for m in response.json()["modes"]}
    assert modes["AD"]["status"] == "inconsistent"
    assert modes["AD"]["violations"]


def test_structural_error_returns_422_with_issues(client: TestClient) -> None:
    cyclic = {
        "individuals": [
            {"key": "I-1", "sex": "M", "father": "II-1", "mother": "I-2"},
            {"key": "I-2", "sex": "F"},
            {"key": "II-1", "sex": "M", "father": "I-1", "mother": "I-2"},
        ]
    }

    response = client.post("/api/analyze", json=cyclic)

    assert response.status_code == 422
    assert response.json() == fixture("error_422_structural.json")


def test_malformed_body_uses_common_error_shape(client: TestClient) -> None:
    response = client.post("/api/analyze", json={"individuals": [{"key": "I-1"}]})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"]["errors"][0]["loc"] == ["body", "individuals", "0", "sex"]


def test_out_of_range_params_are_rejected(client: TestClient) -> None:
    body = fixture("analyze_request.json") | {"params": {"allele_freq": 0.9, "penetrance": 1}}

    response = client.post("/api/analyze", json=body)

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
