"""#28 uç durumları: her biri hata değil, tanımlı bir yanıt vermeli (5xx asla).

Kırk birey sınırı `test_performance.py`'de, yapısal hatalar `test_analyze_api.py`'de.
"""

import pytest
from fastapi.testclient import TestClient

from app.core.models import Pedigree
from helpers import pedigree, person, wide_family


def _body(family: Pedigree) -> dict:
    return family.model_dump(mode="json")


# Bilgi yoksa model ayırt edilemez: her model tutarlı ve sonsallar önsele (1/6) eşit.
ALL_UNKNOWN = pedigree(
    person("I-1", "M"),
    person("I-2", "F"),
    person("II-1", "F", father="I-1", mother="I-2"),
)

# Etkilenmiş × etkilenmiş → sağlıklı kız AR'yi, sağlıklı × sağlıklı → etkilenmiş çocuk
# AD/XLD'yi, etkilenmiş kız YL'yi, sağlıklı anneden etkilenmiş çocuk MT'yi eler; XLR de
# etkilenmiş babanın sağlıklı kızı (zorunlu taşıyıcı) ile etkilenmiş kızın sağlıklı babası
# yüzünden düşer.
NO_CONSISTENT_MODE = pedigree(
    person("I-1", "M", "affected"),
    person("I-2", "F", "affected"),
    person("II-1", "F", "unaffected", father="I-1", mother="I-2"),
    person("II-2", "M", "unaffected"),
    person("III-1", "M", "affected", father="II-2", mother="II-1"),
    person("III-2", "F", "affected", father="II-2", mother="II-1"),
)


def test_all_unknown_phenotypes_keep_every_mode_at_the_prior(client: TestClient) -> None:
    response = client.post("/api/analyze", json=_body(ALL_UNKNOWN))

    assert response.status_code == 200
    modes = response.json()["modes"]
    assert all(m["status"] == "consistent" for m in modes)
    assert [m["posterior"] for m in modes] == [pytest.approx(1 / 6, abs=1e-9)] * 6


def test_tie_is_broken_by_mode_order(client: TestClient) -> None:
    # Eşitlikte sabit sırada (AD, AR, XLD, XLR, YL, MT) ilk model seçilir; rulet de onu
    # kullanır. Eşitliği gösterip göstermemek frontend'in kararıdır.
    body = client.post("/api/analyze", json=_body(ALL_UNKNOWN)).json()

    assert body["best_mode"] == "AD"


def test_all_unknown_child_risk_and_roulette_work(client: TestClient) -> None:
    risk = client.post(
        "/api/risk",
        json={
            "pedigree": _body(ALL_UNKNOWN),
            "target": {"type": "child", "father": "I-1", "mother": "I-2"},
        },
    )
    roulette = client.post(
        "/api/roulette",
        json={"pedigree": _body(ALL_UNKNOWN), "father": "I-1", "mother": "I-2", "seed": 1},
    )

    assert risk.status_code == 200
    assert risk.json()["average"]["son"] is not None
    assert roulette.status_code == 200
    assert roulette.json()["mode"] == "AD"


@pytest.mark.parametrize(
    ("sex", "phenotype"), [("M", "affected"), ("F", "unaffected"), ("F", "unknown")]
)
def test_single_person_pedigree_is_analysed(client: TestClient, sex: str, phenotype: str) -> None:
    family = _body(pedigree(person("I-1", sex, phenotype)))

    analysis = client.post("/api/analyze", json=family)
    risk = client.post(
        "/api/risk", json={"pedigree": family, "target": {"type": "individual", "key": "I-1"}}
    )

    assert analysis.status_code == 200
    consistent = [m for m in analysis.json()["modes"] if m["status"] == "consistent"]
    assert sum(m["posterior"] for m in consistent) == pytest.approx(1.0, abs=1e-9)
    assert risk.status_code == 200
    assert risk.json()["average"]["individual"] is not None


def test_no_consistent_mode_is_a_result_not_an_error(client: TestClient) -> None:
    response = client.post("/api/analyze", json=_body(NO_CONSISTENT_MODE))

    assert response.status_code == 200
    body = response.json()
    assert body["best_mode"] is None
    for mode in body["modes"]:
        assert mode["status"] == "inconsistent"
        assert mode["posterior"] == 0.0
        assert mode["violations"], mode["mode"]


def test_no_consistent_mode_gives_no_average_risk(client: TestClient) -> None:
    response = client.post(
        "/api/risk",
        json={
            "pedigree": _body(NO_CONSISTENT_MODE),
            "target": {"type": "child", "father": "I-1", "mother": "I-2"},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["average"] is None
    assert all(m["estimates"] is None for m in body["modes"])


def test_no_consistent_mode_cannot_spin_the_roulette(client: TestClient) -> None:
    response = client.post(
        "/api/roulette",
        json={"pedigree": _body(NO_CONSISTENT_MODE), "father": "I-1", "mother": "I-2"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "no_consistent_mode"


def test_wide_family_with_reduced_penetrance_is_not_too_complex(client: TestClient) -> None:
    # Önceden AD ve AR `too_complex` dönüyor, sonsal kalan modellere bölündüğü için
    # XLD %99,98 görünüyordu (#28).
    response = client.post("/api/analyze", json=_body(wide_family(penetrance=0.8)))

    assert response.status_code == 200
    modes = {m["mode"]: m for m in response.json()["modes"]}
    assert all(m["status"] != "too_complex" for m in modes.values())
    assert modes["AD"]["posterior"] > 0.1
