"""API istek/yanıt modelleri — frontend ile sözleşme.

Faz 3'teki uçlardan önce sabitlendi (issue #12) ki frontend `tests/fixtures/` altındaki
örnek yanıtlarla sahte veri üzerinde çalışabilsin. Buradaki bir alanı değiştirmek
frontend tiplerini de değiştirmek demektir; örnek yanıtları yeniden üretin
(`python tests/fixtures/build.py`) ve `docs/02_ARCHITECTURE.md` → API Özeti'ni güncelleyin.

Yanıtların gövdesi `core`'un sonuç modellerinden oluşur; burada yalnızca HTTP'ye özgü
alanlar (hedef, parametreler, süre) eklenir.
"""

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.models import AnalysisParams, Pedigree
from app.core.modes import Mode
from app.core.risk import Analysis, Estimates, ModeAnalysis, ModeRisk, RiskReport
from app.core.samples import Sample

# --- Ortak hata biçimi --------------------------------------------------------------------


class ErrorBody(BaseModel):
    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Her hata yanıtı: `{"error": {"code", "message", "details"}}`."""

    error: ErrorBody


# --- POST /api/analyze ----------------------------------------------------------------------

# İstek gövdesi doğrudan soyağacıdır: `{"individuals": [...], "params": {...}}`.
AnalyzeRequest = Pedigree


class AnalyzeResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    modes: list[ModeAnalysis]
    best_mode: Mode | None
    params: AnalysisParams
    elapsed_ms: int

    @classmethod
    def build(
        cls, analysis: Analysis, params: AnalysisParams, elapsed_ms: int
    ) -> "AnalyzeResponse":
        return cls(
            modes=analysis.modes,
            best_mode=analysis.best_mode,
            params=params,
            elapsed_ms=elapsed_ms,
        )


# --- POST /api/risk -------------------------------------------------------------------------


class IndividualTarget(BaseModel):
    """Soyağacındaki bir bireyin riski → yanıtta `estimates.individual`."""

    type: Literal["individual"]
    key: str


class ChildTarget(BaseModel):
    """İki bireyin sonraki çocuğu → yanıtta `estimates.son` ve `estimates.daughter`."""

    type: Literal["child"]
    father: str
    mother: str


RiskTarget = Annotated[IndividualTarget | ChildTarget, Field(discriminator="type")]


class RiskRequest(BaseModel):
    pedigree: Pedigree
    target: RiskTarget


class RiskResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    target: RiskTarget
    modes: list[ModeRisk]
    average: Estimates | None
    params: AnalysisParams
    elapsed_ms: int

    @classmethod
    def build(
        cls, target: RiskTarget, report: RiskReport, params: AnalysisParams, elapsed_ms: int
    ) -> "RiskResponse":
        return cls(
            target=target,
            modes=report.modes,
            average=report.average,
            params=params,
            elapsed_ms=elapsed_ms,
        )


# --- GET /api/samples, GET /api/samples/{sample_id} --------------------------------------


class SampleSummary(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    condition: str
    description: str
    expected_mode: Mode
    individual_count: int

    @classmethod
    def build(cls, sample: Sample) -> "SampleSummary":
        return cls(
            id=sample.id,
            title=sample.title,
            condition=sample.condition,
            description=sample.description,
            expected_mode=sample.expected_mode,
            individual_count=len(sample.pedigree.individuals),
        )


class SampleListResponse(BaseModel):
    samples: list[SampleSummary]


class SampleDetail(SampleSummary):
    pedigree: Pedigree
    # Risk panelinde önerilecek (baba, anne) çifti.
    risk_parents: tuple[str, str]

    @classmethod
    def build(cls, sample: Sample) -> "SampleDetail":
        return cls(
            **SampleSummary.build(sample).model_dump(),
            pedigree=sample.pedigree,
            risk_parents=sample.risk_parents,
        )
