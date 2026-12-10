"""Rulet: seed'le tekrarlanabilirlik, aile düzeyinde örnekleme ve kabul ölçütü (issue #24)."""

import pytest

from app.core.constraints import propagate
from app.core.likelihood import joint_distribution
from app.core.models import AnalysisParams, Sex
from app.core.modes import MODES, Mode
from app.core.risk import RiskTargetError, analyze
from app.core.roulette import RouletteError, spin
from app.core.samples import get_sample
from helpers import pedigree, person


def _sample(sample_id: str):
    sample = get_sample(sample_id)
    assert sample is not None
    return sample.pedigree


def _carrier_parents():
    # İki etkilenmemiş ebeveynin etkilenmiş çocuğu: AR altında ikisi de kesin Dd.
    return pedigree(
        person("I-1", "M", "unaffected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "affected", father="I-1", mother="I-2"),
    )


def test_same_seed_gives_same_children() -> None:
    family = _sample("ar-kistik-fibrozis")

    first = spin(family, "I-1", "I-2", n=200, seed=42)
    second = spin(family, "I-1", "I-2", n=200, seed=42)

    assert first == second


def test_different_seeds_give_different_children() -> None:
    family = _sample("ar-kistik-fibrozis")

    first = spin(family, "I-1", "I-2", n=200, seed=1)
    second = spin(family, "I-1", "I-2", n=200, seed=2)

    assert first.children != second.children


def test_carrier_parents_converge_to_one_quarter() -> None:
    """Kabul ölçütü: Dd × Dd ailede 10.000 çocukta oran 0.25 ± 0.02."""
    result = spin(_carrier_parents(), "I-1", "I-2", n=10_000, seed=2026, mode=Mode.AR)

    assert (result.father.genotype, result.mother.genotype) == ("Dd", "Dd")
    assert result.expected_affected == pytest.approx(0.25, abs=1e-9)
    assert result.affected_count / 10_000 == pytest.approx(0.25, abs=0.02)
    assert result.children[-1].affected_ratio == pytest.approx(result.affected_count / 10_000)


def test_cumulative_ratio_matches_children_so_far() -> None:
    result = spin(_carrier_parents(), "I-1", "I-2", n=50, seed=3, mode=Mode.AR)

    affected = 0
    for i, child in enumerate(result.children, start=1):
        affected += child.affected
        assert child.affected_ratio == pytest.approx(affected / i, abs=1e-9)
    assert result.affected_count == affected


def test_siblings_share_one_parent_draw() -> None:
    """Ebeveyn genotipleri aile başına bir kez çekilir; çocuklar hep o çiftten gelir.

    q = 0.5'te etkilenmemiş bir kurucu 2/3 olasılıkla Dd'dir; bu yüzden bazı ailelerde
    beklenen oran 1/4, bazılarında 0 olmalıdır (her çocuk için yeniden çekilseydi hep
    aradaki bir değer çıkardı).
    """
    family = pedigree(
        person("I-1", "M", "unaffected"),
        person("I-2", "F", "unaffected"),
        params=AnalysisParams(allele_freq=0.5),
    )
    model = MODES[Mode.AR]
    expected = set()
    for seed in range(40):
        result = spin(family, "I-1", "I-2", n=30, seed=seed, mode=Mode.AR)
        father, mother = result.father.genotype, result.mother.genotype
        expected.add(round(result.expected_affected, 9))
        for child in result.children:
            assert child.genotype in model.transmission(father, mother, child.sex)

    assert expected == {0.0, 0.25}


def test_x_linked_recessive_only_sons_are_affected() -> None:
    # Taşıyıcı anne × sağlıklı baba: oğulların yarısı etkilenir, kızlar taşıyıcı olur.
    result = spin(_sample("xlr-hemofili"), "II-4", "II-2", n=2_000, seed=11, mode=Mode.XLR)

    assert (result.father.genotype, result.mother.genotype) == ("XdY", "XDXd")
    assert all(not c.affected for c in result.children if c.sex is Sex.FEMALE)
    sons = [c for c in result.children if c.sex is Sex.MALE]
    assert sum(c.affected for c in sons) / len(sons) == pytest.approx(0.5, abs=0.05)


def test_default_mode_is_best_mode() -> None:
    result = spin(_sample("ar-kistik-fibrozis"), "I-1", "I-2", n=1, seed=0)

    assert result.mode is Mode.AR


def test_incomplete_penetrance_lowers_affected_ratio() -> None:
    family = pedigree(
        person("I-1", "M", "unaffected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "affected", father="I-1", mother="I-2"),
        params=AnalysisParams(penetrance=0.5),
    )

    result = spin(family, "I-1", "I-2", n=10_000, seed=5, mode=Mode.AR)

    assert result.expected_affected == pytest.approx(0.125, abs=1e-9)
    assert result.affected_count / 10_000 == pytest.approx(0.125, abs=0.02)


def test_inconsistent_mode_is_rejected() -> None:
    # Etkilenmemiş ebeveynlerin etkilenmiş kızı AD ile açıklanamaz.
    with pytest.raises(RouletteError) as error:
        spin(_carrier_parents(), "I-1", "I-2", n=10, seed=1, mode=Mode.AD)

    assert error.value.code == "mode_inconsistent"


def test_no_consistent_mode_is_rejected() -> None:
    # II-1: etkilenmemiş ebeveynlerin etkilenmiş kızı → AD, XLD, MT, YL ve XLR elenir.
    # III-1: iki etkilenmiş ebeveynin etkilenmemiş oğlu → AR'de DD × DD'den dd çıkamaz.
    family = pedigree(
        person("I-1", "M", "unaffected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "affected", father="I-1", mother="I-2"),
        person("II-2", "M", "affected"),
        person("III-1", "M", "unaffected", father="II-2", mother="II-1"),
    )

    assert analyze(family).best_mode is None
    with pytest.raises(RouletteError) as error:
        spin(family, "II-2", "II-1", n=10, seed=1)

    assert error.value.code == "no_consistent_mode"


def test_wrong_parent_sex_is_rejected() -> None:
    with pytest.raises(RiskTargetError) as error:
        spin(_carrier_parents(), "I-2", "I-1", n=1, seed=1)

    assert error.value.code == "wrong_parent_sex"


@pytest.mark.parametrize("n", [0, 10_001])
def test_child_count_is_bounded(n: int) -> None:
    with pytest.raises(ValueError):
        spin(_carrier_parents(), "I-1", "I-2", n=n, seed=1, mode=Mode.AR)


# --- Ebeveyn çiftinin ortak dağılımı ---------------------------------------------------------


def test_joint_distribution_sums_to_one_and_couples_parents() -> None:
    """AD: etkilenmiş çocuğun D'si ebeveynlerden yalnızca birinden gelir.

    Marjinaller çarpılsaydı iki ebeveynin de dd olduğu (imkânsız) çifte olasılık kalırdı.
    """
    family = pedigree(
        person("I-1", "M", "unknown"),
        person("I-2", "F", "unknown"),
        person("II-1", "F", "affected", father="I-1", mother="I-2"),
    )
    model = MODES[Mode.AD]
    domains = propagate(family, model).domains

    joint = joint_distribution(family, model, domains, ("I-1", "I-2"))

    assert sum(joint.values()) == pytest.approx(1.0, abs=1e-9)
    assert ("dd", "dd") not in joint
    assert joint[("Dd", "dd")] == pytest.approx(joint[("dd", "Dd")], abs=1e-9)
