"""Uygulama fabrikası: router'ları, loglamayı ve ortak hata biçimini bağlar."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

from app import __version__
from app.api import analysis, health, pedigrees, roulette, samples
from app.api.errors import register_error_handlers
from app.config import Settings, get_settings
from app.db.session import Database
from app.frontend import mount_frontend

logger = logging.getLogger("kromozom_ruleti")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    database: Database | None = app.state.database
    if database is not None:
        try:
            database.create_tables()
        except SQLAlchemyError:
            # Veritabanı açılışta uykuda olabilir (Neon); uygulama yine ayağa kalkar ve
            # tablolar ilk oturumda yeniden denenir. Durum /health'te görünür.
            logger.exception("Tablolar oluşturulamadı; veritabanına ulaşılamıyor")
    yield
    if database is not None:
        database.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    app = FastAPI(title="Kromozom Ruleti", version=__version__, lifespan=lifespan)
    # DATABASE_URL yoksa kayıt uçları 503 döner; analiz, risk ve rulet yine çalışır.
    app.state.database = Database(settings.database_url) if settings.database_url else None
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(analysis.router)
    app.include_router(samples.router)
    app.include_router(roulette.router)
    app.include_router(pedigrees.router)

    @app.exception_handler(Exception)
    async def unhandled_error(request: Request, exc: Exception) -> JSONResponse:
        # Beklenmeyen her hata yığın iziyle loglanır; istemciye iç ayrıntı sızdırılmaz.
        logger.exception("Beklenmeyen hata: %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Beklenmeyen bir sunucu hatası oluştu.",
                    "details": {},
                }
            },
        )

    # Catch-all yol içerdiği için en sonda bağlanır (ADR-03).
    mount_frontend(app, Path(settings.frontend_dist_dir))

    return app


app = create_app()
