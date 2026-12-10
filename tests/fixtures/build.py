"""Frontend'in sahte veri olarak kullandığı örnek istek/yanıtları üretir.

Yanıtlar elle yazılmaz; gerçek motor çıktısından üretilir. `tests/unit/test_fixtures.py`
dosyaların güncel olduğunu denetler. Şema ya da motor değişince yeniden üretin:

    python tests/fixtures/build.py
"""

import json
from pathlib import Path
from typing import Any

from app.api.schemas import (
    AnalyzeResponse,
    ChildTarget,
    ErrorBody,
    ErrorResponse,
    IndividualTarget,
    RiskRequest,
    RiskResponse,
    RouletteRequest,
    RouletteResponse,
    SampleDetail,
    SampleListResponse,
    SampleSummary,
)
from app.core.models import Individual, Pedigree, Sex
from app.core.risk import analyze, child_risk, individual_risk
from app.core.roulette import spin
from app.core.samples import SAMPLES, get_sample
from app.core.validate import validate_structure

FIXTURES = Path(__file__).parent
# Gerçek süre makineye göre değişir; örneklerde sabit tutulur.
ELAPSED_MS = 4


def _sample_pedigree(sample_id: str) -> Pedigree:
    sample = get_sample(sample_id)
    assert sample is not None
    return sample.pedigree


def _analyze(pedigree: Pedigree) -> AnalyzeResponse:
    return AnalyzeResponse.build(analyze(pedigree), pedigree.params, ELAPSED_MS)


def _structural_error() -> ErrorResponse:
    # Kendi kendinin atası: I-1'in babası II-1, II-1'in babası I-1.
    pedigree = Pedigree(
        individuals=[
            Individual(key="I-1", sex=Sex.MALE, father="II-1", mother="I-2"),
            Individual(key="I-2", sex=Sex.FEMALE),
            Individual(key="II-1", sex=Sex.MALE, father="I-1", mother="I-2"),
        ]
    )
    issues = validate_structure(pedigree)
    return ErrorResponse(
        error=ErrorBody(
            code="invalid_pedigree",
            message="Soyağacı yapısal olarak geçersiz; analiz yapılmadı.",
            details={"issues": [issue.model_dump(mode="json") for issue in issues]},
        )
    )


def build_fixtures() -> dict[str, Any]:
    """Dosya adı → JSON olarak yazılacak içerik."""
    cystic = _sample_pedigree("ar-kistik-fibrozis")
    hemophilia = _sample_pedigree("xlr-hemofili")

    individual = RiskRequest(
        pedigree=hemophilia, target=IndividualTarget(type="individual", key="III-2")
    )
    child = RiskRequest(
        pedigree=cystic, target=ChildTarget(type="child", father="I-1", mother="I-2")
    )
    roulette = RouletteRequest(pedigree=cystic, father="I-1", mother="I-2", n=20, seed=42)
    fixtures: dict[str, Any] = {
        "analyze_request.json": cystic,
        "analyze_response.json": _analyze(cystic),
        "analyze_response_multi.json": _analyze(_sample_pedigree("xld-hipofosfatemik-rasitizm")),
        "risk_request_individual.json": individual,
        "risk_response_individual.json": RiskResponse.build(
            individual.target, individual_risk(hemophilia, "III-2"), hemophilia.params, ELAPSED_MS
        ),
        "risk_request_child.json": child,
        "risk_response_child.json": RiskResponse.build(
            child.target, child_risk(cystic, "I-1", "I-2"), cystic.params, ELAPSED_MS
        ),
        "roulette_request.json": roulette,
        "roulette_response.json": RouletteResponse.build(
            spin(cystic, "I-1", "I-2", n=20, seed=42), 42, cystic.params, ELAPSED_MS
        ),
        "samples_response.json": SampleListResponse(
            samples=[SampleSummary.build(sample) for sample in SAMPLES]
        ),
        "sample_detail_response.json": SampleDetail.build(get_sample("xlr-hemofili")),
        "error_422_structural.json": _structural_error(),
        "error_404_not_found.json": ErrorResponse(
            error=ErrorBody(code="not_found", message="'yok' kimlikli örnek bulunamadı.")
        ),
    }
    return {name: model.model_dump(mode="json") for name, model in fixtures.items()}


def main() -> None:
    for name, content in build_fixtures().items():
        text = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
        (FIXTURES / name).write_text(text, encoding="utf-8")
        print(f"yazıldı: tests/fixtures/{name}")


if __name__ == "__main__":
    main()
