"""Derlenmiş React uygulamasını FastAPI'den statik olarak sunar (ADR-03).

`/api/*` ve `/health` dışındaki her yol, dosya olarak yoksa `index.html`'e düşer; böylece
istemci tarafı yönlendirme (ör. paylaşım bağlantısı) sayfa yenilendiğinde de çalışır.
"""

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse, Response

logger = logging.getLogger("kromozom_ruleti")


def _not_found() -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"error": {"code": "not_found", "message": "Kaynak bulunamadı.", "details": {}}},
    )


def mount_frontend(app: FastAPI, dist_dir: Path) -> None:
    """Router'lardan SONRA çağrılmalı: catch-all yol, tanımlı API yollarını gölgelememeli."""
    dist = dist_dir.resolve()
    index_html = dist / "index.html"
    if not index_html.is_file():
        # Yerel backend geliştirmesinde frontend derlenmemiş olabilir; API yine çalışır.
        logger.info("Frontend derlemesi bulunamadı (%s); yalnızca API sunuluyor.", dist)
        return

    @app.get("/{full_path:path}", include_in_schema=False)
    async def spa(full_path: str) -> Response:
        # Bilinmeyen API yolları HTML değil, ortak hata biçiminde 404 döner.
        if full_path == "api" or full_path.startswith("api/"):
            return _not_found()

        candidate = (dist / full_path).resolve()
        # Yol geçişi (../) ile dist dışına çıkan istekler dosya olarak sunulmaz.
        if full_path and candidate.is_file() and candidate.is_relative_to(dist):
            return FileResponse(candidate)
        return FileResponse(index_html)
