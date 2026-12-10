from fastapi.testclient import TestClient

from helpers import fixture


def test_sample_list_matches_published_example(client: TestClient) -> None:
    response = client.get("/api/samples")

    assert response.status_code == 200
    assert response.json() == fixture("samples_response.json")


def test_sample_detail_matches_published_example(client: TestClient) -> None:
    response = client.get("/api/samples/xlr-hemofili")

    assert response.status_code == 200
    assert response.json() == fixture("sample_detail_response.json")


def test_unknown_sample_returns_404(client: TestClient) -> None:
    response = client.get("/api/samples/yok")

    assert response.status_code == 404
    assert response.json() == fixture("error_404_not_found.json")


def test_wrong_method_uses_common_error_shape(client: TestClient) -> None:
    response = client.delete("/api/samples")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
