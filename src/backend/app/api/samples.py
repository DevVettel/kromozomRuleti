"""GET /api/samples: ders kitabı örnek soyağaçları (core/samples.py'den, salt okunur)."""

from fastapi import APIRouter

from app.api.errors import ApiError
from app.api.schemas import ErrorResponse, SampleDetail, SampleListResponse, SampleSummary
from app.core.samples import SAMPLES, get_sample

router = APIRouter(prefix="/api/samples", tags=["örnekler"])


@router.get("", response_model=SampleListResponse)
def list_samples() -> SampleListResponse:
    return SampleListResponse(samples=[SampleSummary.build(sample) for sample in SAMPLES])


@router.get(
    "/{sample_id}",
    response_model=SampleDetail,
    responses={404: {"model": ErrorResponse, "description": "Örnek bulunamadı"}},
)
def sample_detail(sample_id: str) -> SampleDetail:
    sample = get_sample(sample_id)
    if sample is None:
        raise ApiError(404, "not_found", f"'{sample_id}' kimlikli örnek bulunamadı.")
    return SampleDetail.build(sample)
