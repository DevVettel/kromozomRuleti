"""POST /api/analyze ve POST /api/risk: doğrula → core'u çağır → döndür.

Uçlar `def` (async değil) tanımlıdır: sayım CPU'ya bağlıdır ve FastAPI bunları iş
parçacığı havuzunda çalıştırır, böylece uzun bir analiz olay döngüsünü kilitlemez.
"""

import time

from fastapi import APIRouter

from app.api.schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    ChildTarget,
    ErrorResponse,
    RiskRequest,
    RiskResponse,
)
from app.config import get_settings
from app.core.models import Pedigree
from app.core.risk import RiskReport, analyze, child_risk, individual_risk
from app.core.validate import ensure_valid

router = APIRouter(prefix="/api", tags=["analiz"])

_STRUCTURAL = {422: {"model": ErrorResponse, "description": "Yapısal olarak geçersiz soyağacı"}}


def _validated(pedigree: Pedigree) -> Pedigree:
    ensure_valid(pedigree, get_settings().max_individuals)
    return pedigree


def _elapsed_ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


@router.post("/analyze", response_model=AnalyzeResponse, responses=_STRUCTURAL)
def analyze_pedigree(body: AnalyzeRequest) -> AnalyzeResponse:
    started = time.perf_counter()
    pedigree = _validated(body)
    return AnalyzeResponse.build(analyze(pedigree), pedigree.params, _elapsed_ms(started))


@router.post(
    "/risk",
    response_model=RiskResponse,
    responses={
        **_STRUCTURAL,
        404: {"model": ErrorResponse, "description": "Hedef birey soyağacında yok"},
    },
)
def risk(body: RiskRequest) -> RiskResponse:
    started = time.perf_counter()
    pedigree = _validated(body.pedigree)
    target = body.target
    report: RiskReport
    if isinstance(target, ChildTarget):
        report = child_risk(pedigree, target.father, target.mother)
    else:
        report = individual_risk(pedigree, target.key)
    return RiskResponse.build(target, report, pedigree.params, _elapsed_ms(started))
