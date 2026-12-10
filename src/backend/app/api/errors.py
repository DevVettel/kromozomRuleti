"""Ortak hata biçimi: her hata `{"error": {"code", "message", "details"}}` olarak döner.

Router'lar HTTP ayrıntısı bilmez; `core`'un istisnalarını ya da `ApiError`'u fırlatır,
burada kayıtlı işleyiciler bunları doğru durum koduna çevirir (ADR-05).
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.schemas import ErrorBody, ErrorResponse
from app.core.risk import RiskTargetError
from app.core.roulette import RouletteError
from app.core.validate import StructuralError

logger = logging.getLogger("kromozom_ruleti")

# Hedef birey yoksa kaynak bulunamamıştır; rolüne uymayan birey ise girdi hatasıdır.
_RISK_TARGET_STATUS = {"unknown_individual": 404, "wrong_parent_sex": 422}


class ApiError(Exception):
    def __init__(
        self, status_code: int, code: str, message: str, details: dict[str, Any] | None = None
    ) -> None:
        self.status_code = status_code
        self.body = ErrorBody(code=code, message=message, details=details or {})
        super().__init__(message)


def error_response(status_code: int, body: ErrorBody) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content=ErrorResponse(error=body).model_dump(mode="json")
    )


def _field_errors(exc: RequestValidationError) -> list[dict[str, Any]]:
    # pydantic'in ham hata nesnesi `ctx` içinde JSON'a çevrilemeyen değerler taşıyabilir.
    return [
        {"loc": [str(part) for part in err["loc"]], "message": err["msg"], "type": err["type"]}
        for err in exc.errors()
    ]


async def _api_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    return error_response(exc.status_code, exc.body)


async def _structural_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StructuralError)
    return error_response(
        422,
        ErrorBody(
            code="invalid_pedigree",
            message="Soyağacı yapısal olarak geçersiz; analiz yapılmadı.",
            details={"issues": [issue.model_dump(mode="json") for issue in exc.issues]},
        ),
    )


async def _risk_target_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RiskTargetError)
    status = _RISK_TARGET_STATUS.get(exc.code, 422)
    return error_response(status, ErrorBody(code=exc.code, message=exc.message))


async def _roulette_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RouletteError)
    return error_response(422, ErrorBody(code=exc.code, message=exc.message))


async def _database_unavailable(_: Request, exc: Exception) -> JSONResponse:
    # OperationalError: bağlantı kurulamadı, koptu ya da zaman aşımı. Diğer veritabanı
    # hataları (kısıt ihlali vb.) bir koddaki hatadır ve genel 500 işleyicisine düşer.
    assert isinstance(exc, OperationalError)
    logger.warning("Veritabanına ulaşılamadı: %s", exc.orig)
    return error_response(
        503,
        ErrorBody(
            code="database_unavailable",
            message="Veritabanına şu an ulaşılamıyor; biraz sonra tekrar deneyin.",
        ),
    )


async def _request_validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    return error_response(
        422,
        ErrorBody(
            code="validation_error",
            message="İstek gövdesi beklenen biçimde değil.",
            details={"errors": _field_errors(exc)},
        ),
    )


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    if exc.status_code == 404:
        body = ErrorBody(code="not_found", message="Kaynak bulunamadı.")
    elif exc.status_code == 405:
        body = ErrorBody(code="method_not_allowed", message="Bu yol bu metotla çağrılamaz.")
    else:
        body = ErrorBody(code="http_error", message=str(exc.detail))
    return error_response(exc.status_code, body)


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(StructuralError, _structural_error)
    app.add_exception_handler(RiskTargetError, _risk_target_error)
    app.add_exception_handler(RouletteError, _roulette_error)
    app.add_exception_handler(OperationalError, _database_unavailable)
    app.add_exception_handler(RequestValidationError, _request_validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
