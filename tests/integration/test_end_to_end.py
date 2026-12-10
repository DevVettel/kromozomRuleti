"""Ders kitabı örnekleri, frontend'in izleyeceği yoldan uçtan uca: örneği aç → analiz et →
önerilen çiftin sonraki çocuğunun riskini hesapla. Değişmezler HTTP yanıtı üzerinden denetlenir.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.core.samples import SAMPLES, Sample

SAMPLE_IDS = [sample.id for sample in SAMPLES]


def _open(client: TestClient, sample_id: str) -> dict[str, Any]:
    response = client.get(f"/api/samples/{sample_id}")
    assert response.status_code == 200
    return response.json()


def _by_mode(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {mode["mode"]: mode for mode in body["modes"]}


@pytest.mark.parametrize("sample", SAMPLES, ids=SAMPLE_IDS)
def test_sample_analysis_finds_expected_mode(client: TestClient, sample: Sample) -> None:
    detail = _open(client, sample.id)

    response = client.post("/api/analyze", json=detail["pedigree"])

    assert response.status_code == 200
    body = response.json()
    assert body["best_mode"] == sample.expected_mode
    for mode, result in _by_mode(body).items():
        if mode in sample.impossible:
            assert result["status"] == "inconsistent", mode
            assert result["violations"], mode
            assert result["posterior"] == 0
        else:
            assert result["status"] == "consistent", mode
            assert result["violations"] == []


@pytest.mark.parametrize("sample", SAMPLES, ids=SAMPLE_IDS)
def test_consistent_posteriors_sum_to_one(client: TestClient, sample: Sample) -> None:
    detail = _open(client, sample.id)

    body = client.post("/api/analyze", json=detail["pedigree"]).json()

    posteriors = [m["posterior"] for m in body["modes"] if m["status"] == "consistent"]
    assert sum(posteriors) == pytest.approx(1.0, abs=1e-9)
    assert all(0 <= p <= 1 for p in posteriors)


@pytest.mark.parametrize("sample", SAMPLES, ids=SAMPLE_IDS)
def test_next_child_risk_matches_textbook(client: TestClient, sample: Sample) -> None:
    detail = _open(client, sample.id)
    father, mother = detail["risk_parents"]
    target = {"type": "child", "father": father, "mother": mother}

    response = client.post("/api/risk", json={"pedigree": detail["pedigree"], "target": target})

    assert response.status_code == 200
    expected = _by_mode(response.json())[sample.expected_mode]["estimates"]
    assert expected["son"]["affected"] == pytest.approx(sample.expected_son_risk, abs=1e-9)
    assert expected["daughter"]["affected"] == pytest.approx(
        sample.expected_daughter_risk, abs=1e-9
    )


@pytest.mark.parametrize("sample", SAMPLES, ids=SAMPLE_IDS)
def test_every_individual_risk_is_a_distribution(client: TestClient, sample: Sample) -> None:
    detail = _open(client, sample.id)

    for person in detail["pedigree"]["individuals"]:
        target = {"type": "individual", "key": person["key"]}
        body = client.post(
            "/api/risk", json={"pedigree": detail["pedigree"], "target": target}
        ).json()
        for mode in body["modes"]:
            if mode["status"] != "consistent":
                assert mode["estimates"] is None
                continue
            estimate = mode["estimates"]["individual"]
            total = sum(g["probability"] for g in estimate["genotypes"])
            assert total == pytest.approx(1.0, abs=1e-9), (person["key"], mode["mode"])
            assert 0 <= estimate["affected"] <= 1
            assert 0 <= estimate["carrier"] <= 1


# --- Yapısal hatalar: her biri 422 ve doğru sorun kodu -----------------------------------


def _person(key: str, sex: str, father: str | None = None, mother: str | None = None) -> dict:
    return {"key": key, "sex": sex, "phenotype": "unknown", "father": father, "mother": mother}


STRUCTURAL_CASES = {
    "duplicate_key": [_person("I-1", "M"), _person("I-1", "F")],
    "unknown_parent": [_person("I-1", "M"), _person("II-1", "F", "I-1", "yok")],
    "single_parent": [_person("I-1", "M"), _person("II-1", "F", father="I-1")],
    "self_parent": [_person("I-2", "F"), _person("I-1", "M", "I-1", "I-2")],
    "father_not_male": [
        _person("I-1", "F"),
        _person("I-2", "F"),
        _person("II-1", "M", "I-1", "I-2"),
    ],
    "mother_not_female": [
        _person("I-1", "M"),
        _person("I-2", "M"),
        _person("II-1", "M", "I-1", "I-2"),
    ],
    "cycle": [
        _person("I-1", "M", "II-1", "I-2"),
        _person("I-2", "F"),
        _person("II-1", "M", "I-1", "I-2"),
    ],
}


@pytest.mark.parametrize("code", STRUCTURAL_CASES)
def test_structural_issue_returns_422_with_its_code(client: TestClient, code: str) -> None:
    response = client.post("/api/analyze", json={"individuals": STRUCTURAL_CASES[code]})

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "invalid_pedigree"
    assert code in {issue["code"] for issue in error["details"]["issues"]}


def test_no_mode_fits_is_still_200(client: TestClient) -> None:
    # Birinci aile: etkilenmemiş ebeveynlerin etkilenmiş kızı → AD, XLD, XLR, YL, MT elenir.
    # İkinci aile: iki etkilenmiş ebeveynin etkilenmemiş çocuğu → AR de elenir.
    # Hiçbir model kalmaz, ama bu bir sonuçtur, hata değil (ADR-05).
    individuals = [
        {"key": "I-1", "sex": "M", "phenotype": "unaffected"},
        {"key": "I-2", "sex": "F", "phenotype": "unaffected"},
        {"key": "II-1", "sex": "F", "phenotype": "affected", "father": "I-1", "mother": "I-2"},
        {"key": "I-3", "sex": "M", "phenotype": "affected"},
        {"key": "I-4", "sex": "F", "phenotype": "affected"},
        {"key": "II-2", "sex": "M", "phenotype": "unaffected", "father": "I-3", "mother": "I-4"},
    ]
    response = client.post("/api/analyze", json={"individuals": individuals})

    assert response.status_code == 200
    body = response.json()
    assert body["best_mode"] is None
    for mode in body["modes"]:
        assert mode["status"] == "inconsistent", mode["mode"]
        assert mode["violations"], mode["mode"]
