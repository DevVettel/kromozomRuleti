import pytest

from app.core.constraints import propagate
from app.core.models import AnalysisParams
from app.core.modes import MODES, Mode
from helpers import pedigree, person


def run(mode: Mode, *individuals, penetrance: float = 1.0):
    family = pedigree(*individuals, params=AnalysisParams(penetrance=penetrance))
    return propagate(family, MODES[mode])


def trio(father: str, mother: str, child_sex: str, child: str):
    """Tek çekirdek aile: I-1 baba, I-2 anne, II-1 çocuk."""
    return (
        person("I-1", "M", father),
        person("I-2", "F", mother),
        person("II-1", child_sex, child, father="I-1", mother="I-2"),
    )


# --- Her model: bir tutarlı, bir tutarsız aile (CLAUDE.md §5) --------------------------------

AFF, UNA = "affected", "unaffected"

CASES = [
    # (model, baba, anne, çocuk cinsiyeti, çocuk, beklenen kural)
    (Mode.AD, UNA, UNA, "F", AFF, "affected_child_needs_affected_parent"),
    (Mode.AR, AFF, AFF, "M", UNA, "affected_parents_need_affected_children"),
    (Mode.XLD, UNA, UNA, "M", AFF, "affected_son_needs_affected_mother"),
    (Mode.XLD, UNA, UNA, "F", AFF, "affected_child_needs_affected_parent"),
    (Mode.XLD, AFF, UNA, "F", UNA, "affected_father_needs_affected_daughters"),
    (Mode.XLR, UNA, AFF, "M", UNA, "affected_mother_needs_affected_sons"),
    (Mode.XLR, UNA, UNA, "F", AFF, "affected_daughter_needs_affected_father"),
    (Mode.XLR, AFF, AFF, "F", UNA, "affected_parents_need_affected_children"),
    (Mode.YL, UNA, UNA, "M", AFF, "affected_son_needs_affected_father"),
    (Mode.YL, AFF, UNA, "M", UNA, "affected_father_needs_affected_sons"),
    (Mode.MT, AFF, UNA, "F", AFF, "affected_child_needs_affected_mother"),
    (Mode.MT, UNA, AFF, "M", UNA, "affected_mother_needs_affected_children"),
]


@pytest.mark.parametrize(("mode", "father", "mother", "sex", "child", "rule"), CASES)
def test_direct_violation_names_child_and_rule(mode, father, mother, sex, child, rule) -> None:
    result = run(mode, *trio(father, mother, sex, child))

    assert not result.consistent
    (violation,) = result.violations
    assert violation.rule == rule
    assert violation.individual == "II-1"
    assert "II-1" in violation.message
    # Gerekçenin işaret ettiği ebeveynler mesajda da adıyla geçer (çizimde vurgulanacaklar).
    assert violation.related
    assert all(key in violation.message for key in violation.related)


CONSISTENT = [
    (Mode.AD, AFF, UNA, "M", AFF),
    (Mode.AR, UNA, UNA, "F", AFF),
    (Mode.XLD, AFF, UNA, "M", UNA),
    (Mode.XLR, UNA, UNA, "M", AFF),
    (Mode.YL, AFF, UNA, "M", AFF),
    (Mode.MT, UNA, AFF, "F", AFF),
]


@pytest.mark.parametrize(("mode", "father", "mother", "sex", "child"), CONSISTENT)
def test_textbook_family_is_consistent(mode, father, mother, sex, child) -> None:
    result = run(mode, *trio(father, mother, sex, child))

    assert result.consistent
    assert result.violations == ()
    assert all(result.domains.values())


def test_yl_affected_woman_is_impossible_on_her_own() -> None:
    result = run(Mode.YL, person("I-1", "F", "affected"))

    assert not result.consistent
    (violation,) = result.violations
    assert violation.rule == "female_cannot_be_affected"
    assert violation.individual == "I-1"
    assert violation.related == []


def test_all_direct_violations_are_reported_together() -> None:
    # İki ayrı ailede aynı AD hatası: öğrenci ikisini de tek seferde görmeli.
    result = run(
        Mode.AD,
        *trio("unaffected", "unaffected", "F", "affected"),
        person("II-2", "M", "affected", father="I-1", mother="I-2"),
    )

    assert {v.individual for v in result.violations} == {"II-1", "II-2"}


# --- Daraltma ---------------------------------------------------------------------------------


def test_ar_parents_of_affected_child_are_narrowed_to_carriers() -> None:
    result = run(Mode.AR, *trio("unaffected", "unaffected", "F", "affected"))

    assert result.domains["I-1"] == ("Dd",)
    assert result.domains["I-2"] == ("Dd",)
    assert result.domains["II-1"] == ("DD",)


def test_xlr_daughter_of_affected_father_is_at_least_carrier() -> None:
    # Baba tek X'ini (Xᴰ) kızına verir; etkilenmemiş kız bu yüzden kesin taşıyıcıdır.
    result = run(Mode.XLR, *trio("affected", "unaffected", "F", "unaffected"))

    assert result.domains["II-1"] == ("XDXd",)


def test_narrowing_travels_through_unknown_generation() -> None:
    # I kuşağı etkilenmemiş → II-1 (bilinmiyor) AD'de dd olmak zorunda.
    result = run(
        Mode.AD,
        *trio("unaffected", "unaffected", "M", "unknown"),
        person("II-2", "F", "unaffected"),
        person("III-1", "F", "unaffected", father="II-1", mother="II-2"),
    )

    assert result.consistent
    assert result.domains["II-1"] == ("dd",)


def test_indirect_violation_explains_with_remaining_genotypes() -> None:
    # Çelişki tek bir ailede görünmüyor: II-1'in fenotipi bilinmiyor ama ebeveynleri
    # yüzünden dd, çocuğu yüzünden D taşımalı.
    result = run(
        Mode.AD,
        *trio("unaffected", "unaffected", "M", "unknown"),
        person("II-2", "F", "unaffected"),
        person("III-1", "F", "affected", father="II-1", mother="II-2"),
    )

    assert not result.consistent
    (violation,) = result.violations
    assert violation.rule == "no_compatible_genotype"
    assert violation.individual in {"II-1", "III-1"}
    assert "dd" in violation.message


# --- Penetrans ----------------------------------------------------------------------------


def test_reduced_penetrance_allows_skipped_generation_in_ad() -> None:
    # Penetrans < 1 iken etkilenmemiş ebeveyn de D taşıyabilir.
    result = run(Mode.AD, *trio("unaffected", "unaffected", "F", "affected"), penetrance=0.8)

    assert result.consistent
    assert "Dd" in result.domains["I-1"]


def test_reduced_penetrance_does_not_rescue_affected_woman_in_yl() -> None:
    result = run(Mode.YL, person("I-1", "F", "affected"), penetrance=0.5)
    assert not result.consistent


def test_unknown_sex_child_uses_both_sexes() -> None:
    # XLD: cinsiyeti bilinmeyen etkilenmiş çocuk, etkilenmemiş ebeveynlerden gelemez.
    result = run(Mode.XLD, *trio("unaffected", "unaffected", "U", "affected"))

    assert not result.consistent
    assert result.violations[0].rule == "affected_child_needs_affected_parent"
