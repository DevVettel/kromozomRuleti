"""GET /health: uygulama ve veritabanı durumu.

Veritabanı tanımlı değilse uygulama yine sağlıklıdır (analiz, risk ve rulet DB'siz çalışır);
tanımlı ama erişilemiyorsa `503` döner ki Render ve izleme araçları sorunu görsün.
"""

import logging
from typing import Literal

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.config import get_settings
from app.db.session import Database

router = APIRouter(tags=["health"])
logger = logging.getLogger("kromozom_ruleti")


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    environment: str
    database: Literal["ok", "unavailable", "not_configured"]


@router.get(
    "/health",
    response_model=HealthResponse,
    responses={503: {"model": HealthResponse, "description": "Veritabanına ulaşılamıyor"}},
)
def health(request: Request) -> HealthResponse | JSONResponse:
    database: Database | None = request.app.state.database
    state = _database_state(database)
    body = HealthResponse(
        status="degraded" if state == "unavailable" else "ok",
        version=__version__,
        environment=get_settings().app_env,
        database=state,
    )
    if state == "unavailable":
        return JSONResponse(status_code=503, content=body.model_dump())
    return body


def _database_state(database: Database | None) -> Literal["ok", "unavailable", "not_configured"]:
    if database is None:
        return "not_configured"
    try:
        database.ping()
    except SQLAlchemyError as exc:
        logger.warning("Sağlık kontrolü: veritabanına ulaşılamadı: %s", exc)
        return "unavailable"
    return "ok"
