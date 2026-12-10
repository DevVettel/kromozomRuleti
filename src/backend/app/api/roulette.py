"""POST /api/roulette: seçilen iki ebeveynden `n` çocuk simüle eder (core/roulette.py)."""

import secrets
import time

from fastapi import APIRouter

from app.api.schemas import MAX_SEED, ErrorResponse, RouletteRequest, RouletteResponse
from app.config import get_settings
from app.core.roulette import spin
from app.core.validate import ensure_valid

router = APIRouter(prefix="/api", tags=["rulet"])


@router.post(
    "/roulette",
    response_model=RouletteResponse,
    responses={
        404: {"model": ErrorResponse, "description": "Seçilen ebeveyn soyağacında yok"},
        422: {
            "model": ErrorResponse,
            "description": "Yapısal hata, rolüne uymayan ebeveyn ya da modelle çelişen soyağacı",
        },
    },
)
def roulette(body: RouletteRequest) -> RouletteResponse:
    started = time.perf_counter()
    pedigree = body.pedigree
    ensure_valid(pedigree, get_settings().max_individuals)
    # Seed verilmediyse burada üretilir; core'a her zaman açık bir seed gider (CLAUDE.md §3.6).
    seed = body.seed if body.seed is not None else secrets.randbelow(MAX_SEED + 1)
    result = spin(pedigree, body.father, body.mother, n=body.n, seed=seed, mode=body.mode)
    elapsed_ms = round((time.perf_counter() - started) * 1000)
    return RouletteResponse.build(result, seed, pedigree.params, elapsed_ms)
