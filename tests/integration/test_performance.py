"""40 bireylik sınırda bir soyağacının analizi ve riski HTTP üzerinden 2 sn'nin altında kalmalı.

Süre ölçümü CI makinesine göre oynar; bütçe bu yüzden gözlenenin çok üstünde tutuldu.
"""

import time

import pytest
from fastapi.testclient import TestClient

from app.core.models import Individual, Sex
from helpers import large_family

BUDGET_SECONDS = 2.0


def _timed_post(client: TestClient, path: str, body: dict) -> tuple[int, dict, float]:
    started = time.perf_counter()
    response = client.post(path, json=body)
    return response.status_code, response.json(), time.perf_counter() - started


def test_forty_person_analysis_is_under_budget(client: TestClient) -> None:
    family = large_family().model_dump(mode="json")
    assert len(family["individuals"]) == 40

    status, body, seconds = _timed_post(client, "/api/analyze", family)

    assert status == 200
    assert seconds < BUDGET_SECONDS
    assert body["elapsed_ms"] < BUDGET_SECONDS * 1000
    assert all(m["status"] != "too_complex" for m in body["modes"])


@pytest.mark.parametrize("parents", [("I-1", "I-2"), ("III-2", "E3-1")])
def test_forty_person_child_risk_is_under_budget(
    client: TestClient, parents: tuple[str, str]
) -> None:
    family = large_family()
    people = family.by_key()
    father, mother = sorted(parents, key=lambda k: people[k].sex is not Sex.MALE)
    target = {"type": "child", "father": father, "mother": mother}

    status, _, seconds = _timed_post(
        client, "/api/risk", {"pedigree": family.model_dump(mode="json"), "target": target}
    )

    assert status == 200
    assert seconds < BUDGET_SECONDS


def test_forty_first_individual_is_rejected_before_any_work(client: TestClient) -> None:
    family = large_family()
    extra = Individual(key="V-1", sex=Sex.FEMALE)
    body = family.model_copy(update={"individuals": [*family.individuals, extra]})

    status, error, seconds = _timed_post(client, "/api/analyze", body.model_dump(mode="json"))

    assert status == 422
    issues = error["error"]["details"]["issues"]
    assert [issue["code"] for issue in issues] == ["too_many_individuals"]
    assert seconds < 0.5
