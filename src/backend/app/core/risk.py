"""Aşama 3 — model sonsalı ve risk.

- Model sonsalı: `P(model | F) ∝ P(F | model) · P(model)`; önsel altı model için eşittir.
- Birey riski: etkilenme ve taşıyıcılık olasılığı, genotip marjinallerinden.
- Varsayımsal çocuk: seçilen iki ebeveyne fenotipi bilinmeyen sanal bir oğul ve kız
  eklenir, onların marjinalleri hesaplanır. Fenotipi bilinmeyen çocuk olabilirliği
  değiştirmez; bu yüzden sonsallar asıl soyağacınınkiyle aynıdır.
- Model ortalamalı risk: `Σ_model P(model | F) · risk_model`.

Buradaki fonksiyonlar soyağacının yapısal olarak geçerli olduğunu varsayar
(`validate.ensure_valid` API katmanında çağrılır).
"""

from collections.abc import Iterable
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from app.core.constraints import Violation, propagate
from app.core.likelihood import DEFAULT_MAX_STATES, LikelihoodResult, TooComplexError, compute
from app.core.models import Individual, Pedigree, Phenotype, Sex
from app.core.modes import MODES, Distribution, InheritanceModel, Mode, display_genotype


class ModeStatus(StrEnum):
    CONSISTENT = "consistent"
    INCONSISTENT = "inconsistent"
    TOO_COMPLEX = "too_complex"


class ModeAnalysis(BaseModel):
    model_config = ConfigDict(frozen=True)

    mode: Mode
    name: str
    status: ModeStatus
    # Tutarsız modelde 0; `too_complex` modelde hesaplanamadığı için None.
    posterior: float | None
    violations: list[Violation]


class Analysis(BaseModel):
    model_config = ConfigDict(frozen=True)

    modes: list[ModeAnalysis]
    # Sonsalı en yüksek tutarlı model; hiçbiri tutarlı değilse None.
    best_mode: Mode | None


class GenotypeProbability(BaseModel):
    model_config = ConfigDict(frozen=True)

    genotype: str
    display: str
    probability: float


class RiskEstimate(BaseModel):
    model_config = ConfigDict(frozen=True)

    affected: float
    carrier: float
    # Model ortalamasında modellerin genotip alfabeleri farklı olduğu için boştur.
    genotypes: list[GenotypeProbability]


class Estimates(BaseModel):
    """Birey hedefinde `individual`, varsayımsal çocuk hedefinde `son` ve `daughter` dolar."""

    model_config = ConfigDict(frozen=True)

    individual: RiskEstimate | None = None
    son: RiskEstimate | None = None
    daughter: RiskEstimate | None = None


class ModeRisk(BaseModel):
    model_config = ConfigDict(frozen=True)

    mode: Mode
    status: ModeStatus
    posterior: float | None
    # Yalnızca tutarlı modelde dolu.
    estimates: Estimates | None


class RiskReport(BaseModel):
    model_config = ConfigDict(frozen=True)

    modes: list[ModeRisk]
    # Tutarlı modellerin sonsalla ağırlıklı ortalaması; tutarlı model yoksa None.
    average: Estimates | None


class RiskTargetError(ValueError):
    """Risk hedefi soyağacında yok ya da rolüne uymuyor. API'de 404/422 olur."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


# --- Sonsal ---------------------------------------------------------------------------------


_NO_JOINT_ASSIGNMENT = Violation(
    individual=None,
    related=[],
    rule="no_joint_assignment",
    message=(
        "Her aile tek başına bu modelle açıklanabiliyor, ancak soyağacının tamamı için "
        "ortak bir genotip ataması yok."
    ),
)


def _run_mode(
    pedigree: Pedigree, model: InheritanceModel, targets: Iterable[str], max_states: int
) -> tuple[ModeStatus, list[Violation], LikelihoodResult | None]:
    constraints = propagate(pedigree, model)
    if not constraints.consistent:
        return ModeStatus.INCONSISTENT, list(constraints.violations), None
    try:
        result = compute(
            pedigree, model, constraints.domains, targets=list(targets), max_states=max_states
        )
    except TooComplexError:
        return ModeStatus.TOO_COMPLEX, [], None
    if result.likelihood == 0:
        # Kısıt yayılımı aileleri tek tek denetler; nadiren yalnızca bütünün çeliştiği olur.
        return ModeStatus.INCONSISTENT, [_NO_JOINT_ASSIGNMENT], None
    return ModeStatus.CONSISTENT, [], result


def _posteriors(results: dict[Mode, LikelihoodResult | None]) -> dict[Mode, float]:
    total = sum(r.likelihood for r in results.values() if r is not None)
    return {
        mode: r.likelihood / total if r is not None and total > 0 else 0.0
        for mode, r in results.items()
    }


def analyze(pedigree: Pedigree, max_states: int = DEFAULT_MAX_STATES) -> Analysis:
    """Altı modeli sırayla dener; her biri için durum, sonsal ve gerekçeler."""
    runs = {mode: _run_mode(pedigree, MODES[mode], (), max_states) for mode in Mode}
    posteriors = _posteriors({mode: run[2] for mode, run in runs.items()})
    modes = [
        ModeAnalysis(
            mode=mode,
            name=MODES[mode].name,
            status=status,
            posterior=None if status is ModeStatus.TOO_COMPLEX else posteriors[mode],
            violations=violations,
        )
        for mode, (status, violations, _) in runs.items()
    ]
    consistent = [m for m in modes if m.status is ModeStatus.CONSISTENT]
    best = max(consistent, key=lambda m: m.posterior or 0.0, default=None)
    return Analysis(modes=modes, best_mode=best.mode if best else None)


# --- Risk -------------------------------------------------------------------------------------


def individual_risk(
    pedigree: Pedigree, key: str, max_states: int = DEFAULT_MAX_STATES
) -> RiskReport:
    """Soyağacındaki bir bireyin her model altında etkilenme/taşıyıcılık olasılığı."""
    person = pedigree.by_key().get(key)
    if person is None:
        raise RiskTargetError("unknown_individual", f"'{key}' soyağacında yok.")
    return _report(pedigree, {"individual": person}, max_states)


def child_risk(
    pedigree: Pedigree, father: str, mother: str, max_states: int = DEFAULT_MAX_STATES
) -> RiskReport:
    """İki bireyin sonraki çocuğunun oğul ve kız için ayrı ayrı riski."""
    people = pedigree.by_key()
    require_parents(people, father, mother)
    son_key, daughter_key = _free_keys(people, 2)
    son = Individual(key=son_key, sex=Sex.MALE, father=father, mother=mother)
    daughter = Individual(key=daughter_key, sex=Sex.FEMALE, father=father, mother=mother)
    extended = pedigree.model_copy(update={"individuals": [*pedigree.individuals, son, daughter]})
    return _report(extended, {"son": son, "daughter": daughter}, max_states)


def require_parents(people: dict[str, Individual], father: str, mother: str) -> None:
    """Seçilen iki birey soyağacında var ve rollerine uygun cinsiyette mi?"""
    for key, sex, role in ((father, Sex.MALE, "baba"), (mother, Sex.FEMALE, "anne")):
        if key not in people:
            raise RiskTargetError("unknown_individual", f"'{key}' soyağacında yok.")
        if people[key].sex is not sex:
            raise RiskTargetError("wrong_parent_sex", f"{key} {role} olarak seçilemez.")


def _report(pedigree: Pedigree, slots: dict[str, Individual], max_states: int) -> RiskReport:
    keys = [person.key for person in slots.values()]
    runs = {mode: _run_mode(pedigree, MODES[mode], keys, max_states) for mode in Mode}
    posteriors = _posteriors({mode: run[2] for mode, run in runs.items()})

    modes: list[ModeRisk] = []
    for mode, (status, _, result) in runs.items():
        estimates = None
        if result is not None:
            model = MODES[mode]
            estimates = Estimates(
                **{
                    slot: _estimate(model, person, result.marginals[person.key], pedigree)
                    for slot, person in slots.items()
                }
            )
        modes.append(
            ModeRisk(
                mode=mode,
                status=status,
                posterior=None if status is ModeStatus.TOO_COMPLEX else posteriors[mode],
                estimates=estimates,
            )
        )
    return RiskReport(modes=modes, average=_average(modes, list(slots)))


def _estimate(
    model: InheritanceModel, person: Individual, marginal: Distribution, pedigree: Pedigree
) -> RiskEstimate:
    if person.phenotype is Phenotype.UNKNOWN:
        # Fenotip gözlenmemişse etkilenme, genotipe ve penetransa bağlı bir olasılıktır.
        affected = sum(
            prob * model.phenotype_likelihood(g, Phenotype.AFFECTED, pedigree.params.penetrance)
            for g, prob in marginal.items()
        )
    else:
        affected = 1.0 if person.phenotype is Phenotype.AFFECTED else 0.0
    carrier = sum(prob for g, prob in marginal.items() if g in model.carrier_genotypes)
    order = model.genotypes(person.sex)
    genotypes = [
        GenotypeProbability(genotype=g, display=display_genotype(g), probability=marginal[g])
        for g in order
        if g in marginal
    ]
    return RiskEstimate(affected=affected, carrier=carrier, genotypes=genotypes)


def _average(modes: list[ModeRisk], slots: list[str]) -> Estimates | None:
    weighted = [m for m in modes if m.estimates is not None and m.posterior]
    if not weighted:
        return None

    def mean(slot: str) -> RiskEstimate:
        parts = [(m.posterior or 0.0, getattr(m.estimates, slot)) for m in weighted]
        return RiskEstimate(
            affected=sum(w * e.affected for w, e in parts),
            carrier=sum(w * e.carrier for w, e in parts),
            genotypes=[],
        )

    return Estimates(**{slot: mean(slot) for slot in slots})


def _free_keys(people: dict[str, Individual], count: int) -> list[str]:
    """Kullanıcının anahtarlarıyla çakışmayan sanal birey anahtarları."""
    keys: list[str] = []
    n = 1
    while len(keys) < count:
        candidate = f"?cocuk-{n}"
        if candidate not in people:
            keys.append(candidate)
        n += 1
    return keys
