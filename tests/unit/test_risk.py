import pytest

from app.core.models import AnalysisParams
from app.core.modes import Mode
from app.core.risk import (
    ModeStatus,
    RiskTargetError,
    analyze,
    child_risk,
    individual_risk,
)
from helpers import pedigree, person


def approx(value: float) -> object:
    return pytest.approx(value, abs=1e-9)


def by_mode(items) -> dict:
    return {item.mode: item for item in items}


def carriers_family(**params):
    """İki etkilenmemiş ebeveyn, bir etkilenmiş kız: PRD'nin demo senaryosu."""
    return pedigree(
        person("I-1", "M", "unaffected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "affected", father="I-1", mother="I-2"),
        params=AnalysisParams(**params) if params else None,
    )


# --- Model sonsalı ----------------------------------------------------------------------------


def test_demo_family_rules_out_ad_and_picks_ar() -> None:
    analysis = analyze(carriers_family())
    modes = by_mode(analysis.modes)

    assert [m.mode for m in analysis.modes] == list(Mode)
    assert modes[Mode.AD].status is ModeStatus.INCONSISTENT
    assert modes[Mode.AD].posterior == approx(0.0)
    (violation,) = modes[Mode.AD].violations
    assert violation.individual == "II-1"
    assert set(violation.related) == {"I-1", "I-2"}
    assert analysis.best_mode is Mode.AR
    # Diğer beş model de etkilenmiş kızı açıklayamaz; AR tek seçenek.
    assert modes[Mode.AR].posterior == approx(1.0)


def test_posteriors_of_consistent_modes_sum_to_one() -> None:
    family = pedigree(
        person("I-1", "M", "affected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "M", "affected", father="I-1", mother="I-2"),
        person("II-2", "F", "unaffected", father="I-1", mother="I-2"),
    )
    analysis = analyze(family)
    consistent = [m for m in analysis.modes if m.status is ModeStatus.CONSISTENT]

    assert len(consistent) >= 2
    assert sum(m.posterior for m in consistent) == approx(1.0)
    # YL'de aktarım kesin (q · 1 · 1 = 0.01); AD'de her çocuk için 1/2 çarpanı gelir
    # (≈ 0.0199 · 0.98 · 1/4 ≈ 0.0049). Bu yüzden YL ≈ 2/3, AD ≈ 1/3.
    assert analysis.best_mode is Mode.YL
    assert by_mode(analysis.modes)[Mode.YL].posterior == pytest.approx(0.671, abs=1e-3)


def test_family_no_mode_can_explain_has_no_best_mode() -> None:
    family = pedigree(
        # AR, XLR, YL ve MT'yi eler: etkilenmiş ebeveynlerin etkilenmemiş oğlu.
        person("I-1", "M", "affected"),
        person("I-2", "F", "affected"),
        person("II-1", "M", "unaffected", father="I-1", mother="I-2"),
        # AD ve XLD'yi eler: etkilenmemiş ebeveynlerin etkilenmiş kızı.
        person("I-3", "M", "unaffected"),
        person("I-4", "F", "unaffected"),
        person("II-2", "F", "affected", father="I-3", mother="I-4"),
    )
    analysis = analyze(family)

    assert all(m.status is ModeStatus.INCONSISTENT for m in analysis.modes)
    assert all(m.violations for m in analysis.modes)
    assert analysis.best_mode is None


def test_state_limit_gives_too_complex_without_posterior() -> None:
    analysis = analyze(carriers_family(), max_states=1)
    ar = by_mode(analysis.modes)[Mode.AR]

    assert ar.status is ModeStatus.TOO_COMPLEX
    assert ar.posterior is None
    assert analysis.best_mode is None


# --- Varsayımsal çocuk ------------------------------------------------------------------------


def test_next_child_of_two_carriers_has_quarter_risk() -> None:
    report = child_risk(carriers_family(), "I-1", "I-2")
    ar = by_mode(report.modes)[Mode.AR].estimates

    for child in (ar.son, ar.daughter):
        assert child.affected == approx(0.25)
        assert child.carrier == approx(0.5)
        assert sum(g.probability for g in child.genotypes) == approx(1.0)
    assert [g.genotype for g in ar.son.genotypes] == ["DD", "Dd", "dd"]


def test_child_risk_does_not_change_posteriors() -> None:
    family = carriers_family()
    analysis = by_mode(analyze(family).modes)
    report = by_mode(child_risk(family, "I-1", "I-2").modes)

    for mode in Mode:
        assert report[mode].status is analysis[mode].status
        assert report[mode].posterior == approx(analysis[mode].posterior)


def test_xlr_carrier_mother_gives_half_affected_sons() -> None:
    family = pedigree(
        person("I-1", "M", "affected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "unaffected", father="I-1", mother="I-2"),
        person("II-2", "M", "unaffected"),
    )
    xlr = by_mode(child_risk(family, "II-2", "II-1").modes)[Mode.XLR].estimates

    assert xlr.son.affected == approx(0.5)
    assert xlr.daughter.affected == approx(0.0)
    assert xlr.daughter.carrier == approx(0.5)
    assert xlr.son.genotypes[0].display == "XᴰY"


def test_reduced_penetrance_scales_child_affected_risk() -> None:
    family = carriers_family(penetrance=0.6)
    ar = by_mode(child_risk(family, "I-1", "I-2").modes)[Mode.AR].estimates
    dd = next(g.probability for g in ar.son.genotypes if g.genotype == "DD")

    assert ar.son.affected == approx(0.6 * dd)


# --- Birey riski ------------------------------------------------------------------------------


def test_unaffected_daughter_of_xlr_affected_father_is_certainly_a_carrier() -> None:
    family = pedigree(
        person("I-1", "M", "affected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "unaffected", father="I-1", mother="I-2"),
    )
    xlr = by_mode(individual_risk(family, "II-1").modes)[Mode.XLR].estimates.individual

    assert xlr.carrier == approx(1.0)
    assert xlr.affected == approx(0.0)


def test_observed_phenotype_is_reported_as_certain() -> None:
    report = individual_risk(carriers_family(), "II-1")
    ar = by_mode(report.modes)[Mode.AR].estimates.individual

    assert ar.affected == approx(1.0)
    assert ar.genotypes[0].genotype == "DD"


def test_inconsistent_mode_has_no_estimates() -> None:
    report = individual_risk(carriers_family(), "I-1")
    assert by_mode(report.modes)[Mode.AD].estimates is None


def test_average_is_posterior_weighted() -> None:
    family = pedigree(
        person("I-1", "M", "affected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "M", "affected", father="I-1", mother="I-2"),
        person("II-2", "F", "unknown", father="I-1", mother="I-2"),
    )
    report = individual_risk(family, "II-2")
    expected = sum(
        m.posterior * m.estimates.individual.affected
        for m in report.modes
        if m.estimates is not None
    )

    assert report.average.individual.affected == approx(expected)
    assert report.average.individual.genotypes == []


def test_no_consistent_mode_means_no_average() -> None:
    family = pedigree(person("I-1", "F", "affected"))
    report = individual_risk(family, "I-1", max_states=1)

    assert report.average is None


# --- Hatalı hedef -----------------------------------------------------------------------------


def test_unknown_individual_is_rejected() -> None:
    with pytest.raises(RiskTargetError) as error:
        individual_risk(carriers_family(), "X-9")
    assert error.value.code == "unknown_individual"


def test_parents_must_have_matching_sex() -> None:
    with pytest.raises(RiskTargetError) as error:
        child_risk(carriers_family(), "I-2", "I-1")
    assert error.value.code == "wrong_parent_sex"
