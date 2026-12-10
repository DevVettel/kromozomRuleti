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
from app.core.roulette import MAX_CHILDREN, RouletteResult
from app.core.samples import Sample
from app.db.repository import StoredPedigree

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


# --- POST /api/roulette ---------------------------------------------------------------------

# Seed JavaScript'in güvenli tam sayı aralığında kalsın diye 31 bitle sınırlı.
MAX_SEED = 2**31 - 1


class RouletteRequest(BaseModel):
    pedigree: Pedigree
    father: str
    mother: str
    # Verilmezse sonsalı en yüksek tutarlı model kullanılır.
    mode: Mode | None = None
    n: int = Field(default=1, ge=1, le=MAX_CHILDREN)
    # Verilmezse sunucu üretir ve yanıtta döner; aynı seed aynı çocukları verir.
    seed: int | None = Field(default=None, ge=0, le=MAX_SEED)


class RouletteResponse(RouletteResult):
    seed: int
    n: int
    params: AnalysisParams
    elapsed_ms: int

    @classmethod
    def build(
        cls, result: RouletteResult, seed: int, params: AnalysisParams, elapsed_ms: int
    ) -> "RouletteResponse":
        return cls(
            **result.model_dump(),
            seed=seed,
            n=len(result.children),
            params=params,
            elapsed_ms=elapsed_ms,
        )


# --- /api/pedigrees -------------------------------------------------------------------------


class SavePedigreeRequest(BaseModel):
    """POST ve PUT gövdesi. Kişisel veri saklanmaz: başlık ve açıklama serbest metindir,
    bireyler yalnızca etiket taşır (CLAUDE.md §7)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=80)
    description: str = Field(default="", max_length=500)
    pedigree: Pedigree


# Yanıt, kaydın kendisidir: slug, başlık, açıklama, soyağacı ve zaman damgaları.
PedigreeResponse = StoredPedigree
