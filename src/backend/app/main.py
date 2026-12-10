"""Uygulama fabrikası: router'ları, loglamayı ve ortak hata biçimini bağlar."""

import logging
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app import __version__
from app.api import analysis, health, roulette, samples
from app.api.errors import register_error_handlers
from app.config import get_settings
from app.frontend import mount_frontend

logger = logging.getLogger("kromozom_ruleti")


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )

    app = FastAPI(title="Kromozom Ruleti", version=__version__)
    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(analysis.router)
    app.include_router(samples.router)
    app.include_router(roulette.router)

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
