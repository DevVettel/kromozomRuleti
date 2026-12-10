"""/api/pedigrees: soyağacını kaydet, paylaşım bağlantısıyla aç, güncelle, sil.

Slug paylaşım bağlantısıdır ve aynı zamanda tek yetkidir: bağlantıyı bilen herkes
soyağacını açabilir ve değiştirebilir. Kullanıcı hesabı kapsam dışıdır (PRD).
"""

from fastapi import APIRouter, Request, Response, status

from app.api.errors import ApiError
from app.api.schemas import ErrorResponse, PedigreeResponse, SavePedigreeRequest
from app.config import get_settings
from app.core.validate import ensure_valid
from app.db import repository
from app.db.session import Database

router = APIRouter(prefix="/api/pedigrees", tags=["kayıtlı soyağaçları"])

_NOT_FOUND = {404: {"model": ErrorResponse, "description": "Bu slug'a ait kayıt yok"}}
_INVALID = {422: {"model": ErrorResponse, "description": "Yapısal olarak geçersiz soyağacı"}}
_UNAVAILABLE = {503: {"model": ErrorResponse, "description": "Veritabanına ulaşılamıyor"}}


def _database(request: Request) -> Database:
    database: Database | None = request.app.state.database
    if database is None:
        raise ApiError(
            503,
            "database_unavailable",
            "Veritabanı yapılandırılmamış; kaydetme ve paylaşma şu an kullanılamıyor.",
        )
    return database


def _not_found(slug: str) -> ApiError:
    return ApiError(404, "not_found", f"'{slug}' bağlantısına ait kayıtlı soyağacı bulunamadı.")


def _validated(body: SavePedigreeRequest) -> SavePedigreeRequest:
    # Bozuk bir soyağacı kaydedilirse paylaşım bağlantısını açan herkes 422 alırdı.
    ensure_valid(body.pedigree, get_settings().max_individuals)
    return body


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=PedigreeResponse,
    responses={**_INVALID, **_UNAVAILABLE},
)
def create(body: SavePedigreeRequest, request: Request) -> PedigreeResponse:
    body = _validated(body)
    with _database(request).session() as session:
        return repository.create_pedigree(session, body.title, body.description, body.pedigree)


@router.get("/{slug}", response_model=PedigreeResponse, responses={**_NOT_FOUND, **_UNAVAILABLE})
def read(slug: str, request: Request) -> PedigreeResponse:
    with _database(request).session() as session:
        stored = repository.get_pedigree(session, slug)
    if stored is None:
        raise _not_found(slug)
    return stored


@router.put(
    "/{slug}",
    response_model=PedigreeResponse,
    responses={**_NOT_FOUND, **_INVALID, **_UNAVAILABLE},
)
def update(slug: str, body: SavePedigreeRequest, request: Request) -> PedigreeResponse:
    body = _validated(body)
    with _database(request).session() as session:
        stored = repository.update_pedigree(
            session, slug, body.title, body.description, body.pedigree
        )
    if stored is None:
        raise _not_found(slug)
    return stored


@router.delete(
    "/{slug}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**_NOT_FOUND, **_UNAVAILABLE},
)
def remove(slug: str, request: Request) -> Response:
    with _database(request).session() as session:
        deleted = repository.delete_pedigree(session, slug)
    if not deleted:
        raise _not_found(slug)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
