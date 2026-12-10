"""POST /api/analyze ve POST /api/risk: doğrula → core'u çağır → döndür.

Uçlar `def` (async değil) tanımlıdır: sayım CPU'ya bağlıdır ve FastAPI bunları iş
parçacığı havuzunda çalıştırır, böylece uzun bir analiz olay döngüsünü kilitlemez.
"""

import logging
import time
from typing import Any

from fastapi import APIRouter, BackgroundTasks, Request
from sqlalchemy.exc import SQLAlchemyError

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
from app.core.risk import Analysis, RiskReport, analyze, child_risk, individual_risk
from app.core.validate import ensure_valid
from app.db.repository import record_analysis_run
from app.db.session import Database

router = APIRouter(prefix="/api", tags=["analiz"])
logger = logging.getLogger("kromozom_ruleti")

_STRUCTURAL = {422: {"model": ErrorResponse, "description": "Yapısal olarak geçersiz soyağacı"}}


def _validated(pedigree: Pedigree) -> Pedigree:
    ensure_valid(pedigree, get_settings().max_individuals)
    return pedigree


def _elapsed_ms(started: float) -> int:
    return round((time.perf_counter() - started) * 1000)


@router.post("/analyze", response_model=AnalyzeResponse, responses=_STRUCTURAL)
def analyze_pedigree(
    body: AnalyzeRequest, request: Request, background: BackgroundTasks
) -> AnalyzeResponse:
    started = time.perf_counter()
    pedigree = _validated(body)
    analysis = analyze(pedigree)
    elapsed_ms = _elapsed_ms(started)
    individual_count = len(pedigree.individuals)
    logger.info(
        "analiz: %d birey, %d ms, en olası model %s",
        individual_count,
        elapsed_ms,
        analysis.best_mode,
    )
    database: Database | None = request.app.state.database
    if database is not None:
        # Yanıt gönderildikten sonra yazılır: kayıt analizi yavaşlatmaz, başarısızlığı onu bozmaz.
        background.add_task(_record_run, database, individual_count, elapsed_ms, analysis)
    return AnalyzeResponse.build(analysis, pedigree.params, elapsed_ms)


def _run_summary(analysis: Analysis) -> dict[str, Any]:
    return {
        "best_mode": analysis.best_mode,
        "modes": {
            m.mode.value: {"status": m.status.value, "posterior": m.posterior}
            for m in analysis.modes
        },
    }


def _record_run(
    database: Database, individual_count: int, duration_ms: int, analysis: Analysis
) -> None:
    try:
        with database.session() as session:
            record_analysis_run(session, individual_count, duration_ms, _run_summary(analysis))
    except SQLAlchemyError:
        logger.warning("Analiz kaydı yazılamadı; veritabanına ulaşılamıyor", exc_info=True)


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
