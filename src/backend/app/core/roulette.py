"""Rulet — seçilen iki ebeveynden çocuk simülasyonu.

Çocuklar birbirinden bağımsız örneklenmez: önce ebeveyn genotipleri, soyağacının
gözlenen fenotiplerine koşullu ortak sonsaldan **bir kez** çekilir; sonra bütün kardeşler
bu genotiplerden Mendel aktarımıyla üretilir. Gerçek bir ailede kardeşler aynı ebeveyn
genotiplerini paylaşır; bu yüzden ebeveynler `Dd × Dd` çekilirse oran 1/4'e,
`DD × dd` çekilirse 0'a yakınsar.

Rastgelelik yalnızca burada ve yalnızca `random.Random(seed)` üzerinden kullanılır
(CLAUDE.md §3.6): aynı soyağacı, model, `n` ve `seed` her zaman aynı çocukları üretir.
"""

import random

from pydantic import BaseModel, ConfigDict

from app.core.constraints import propagate
from app.core.likelihood import DEFAULT_MAX_STATES, TooComplexError, joint_distribution
from app.core.models import Pedigree, Sex
from app.core.modes import MODES, Distribution, Genotype, InheritanceModel, Mode, display_genotype
from app.core.risk import analyze, require_parents

MAX_CHILDREN = 10_000


class RouletteError(ValueError):
    """Seçilen model altında simülasyon yapılamıyor. API'de 422 olur."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class DrawnParent(BaseModel):
    model_config = ConfigDict(frozen=True)

    key: str
    genotype: Genotype
    display: str


class SimulatedChild(BaseModel):
    model_config = ConfigDict(frozen=True)

    sex: Sex
    genotype: Genotype
    display: str
    affected: bool
    # Bu çocuğa kadar (dahil) etkilenmiş çocukların oranı; yakınsama grafiğinin verisi.
    affected_ratio: float


class RouletteResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    mode: Mode
    father: DrawnParent
    mother: DrawnParent
    # Çekilen ebeveyn genotipleri için bir çocuğun etkilenme olasılığı (cinsiyet 1/2).
    # Gözlenen oran buna yakınsar; grafikte referans çizgisidir.
    expected_affected: float
    affected_count: int
    children: list[SimulatedChild]


def spin(
    pedigree: Pedigree,
    father: str,
    mother: str,
    *,
    n: int,
    seed: int,
    mode: Mode | None = None,
    max_states: int = DEFAULT_MAX_STATES,
) -> RouletteResult:
    """`father` ile `mother`'ın `n` çocuğunu `mode` altında simüle eder.

    `mode` verilmezse soyağacına en uygun (sonsalı en yüksek) model kullanılır.
    """
    if not 1 <= n <= MAX_CHILDREN:
        raise ValueError(f"n 1 ile {MAX_CHILDREN} arasında olmalı")
    require_parents(pedigree.by_key(), father, mother)
    chosen = mode if mode is not None else _best_mode(pedigree, max_states)
    model = MODES[chosen]
    pairs = _parent_pairs(pedigree, model, (father, mother), max_states)

    rng = random.Random(seed)
    father_genotype, mother_genotype = _draw(rng, pairs)
    penetrance = pedigree.params.penetrance

    children: list[SimulatedChild] = []
    affected_count = 0
    for i in range(1, n + 1):
        sex = rng.choice((Sex.MALE, Sex.FEMALE))
        genotype = _draw(rng, model.transmission(father_genotype, mother_genotype, sex))
        # Penetrans < 1 ise hastalık genotipi her taşıyanda belirti vermez.
        affected = genotype in model.affected_genotypes and rng.random() < penetrance
        affected_count += affected
        children.append(
            SimulatedChild(
                sex=sex,
                genotype=genotype,
                display=display_genotype(genotype),
                affected=affected,
                affected_ratio=affected_count / i,
            )
        )

    return RouletteResult(
        mode=chosen,
        father=DrawnParent(
            key=father, genotype=father_genotype, display=display_genotype(father_genotype)
        ),
        mother=DrawnParent(
            key=mother, genotype=mother_genotype, display=display_genotype(mother_genotype)
        ),
        expected_affected=_expected_affected(model, father_genotype, mother_genotype, penetrance),
        affected_count=affected_count,
        children=children,
    )


def _best_mode(pedigree: Pedigree, max_states: int) -> Mode:
    best = analyze(pedigree, max_states).best_mode
    if best is None:
        raise RouletteError(
            "no_consistent_mode",
            "Bu soyağacını açıklayan bir kalıtım modeli yok; rulet çevrilemez.",
        )
    return best


def _parent_pairs(
    pedigree: Pedigree, model: InheritanceModel, pair: tuple[str, str], max_states: int
) -> dict[tuple[Genotype, Genotype], float]:
    # İki aşamalı motor korunur (ADR-01): sayım yalnızca daraltılmış kümelerde yapılır.
    constraints = propagate(pedigree, model)
    if not constraints.consistent:
        raise RouletteError(
            "mode_inconsistent", f"{model.mode} bu soyağacıyla çelişiyor; rulet çevrilemez."
        )
    try:
        pairs = joint_distribution(
            pedigree, model, constraints.domains, pair, max_states=max_states
        )
    except TooComplexError as exc:
        raise RouletteError(
            "too_complex", f"{model.mode} için soyağacı tam sayımla hesaplanamayacak kadar büyük."
        ) from exc
    if not pairs:
        raise RouletteError(
            "mode_inconsistent", f"{model.mode} bu soyağacıyla çelişiyor; rulet çevrilemez."
        )
    return pairs


def _draw[T](rng: random.Random, distribution: dict[T, float]) -> T:
    options = list(distribution)
    return rng.choices(options, weights=[distribution[o] for o in options])[0]


def _expected_affected(
    model: InheritanceModel, father: Genotype, mother: Genotype, penetrance: float
) -> float:
    def affected(child: Distribution) -> float:
        return sum(p for g, p in child.items() if g in model.affected_genotypes) * penetrance

    son = model.transmission(father, mother, Sex.MALE)
    daughter = model.transmission(father, mother, Sex.FEMALE)
    return (affected(son) + affected(daughter)) / 2
