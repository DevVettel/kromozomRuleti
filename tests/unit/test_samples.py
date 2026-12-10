"""Altın testler: ders kitabı vakaları bilinen cevaplarını vermeli."""

import pytest

from app.core.modes import Mode
from app.core.risk import ModeStatus, analyze, child_risk
from app.core.samples import SAMPLES, get_sample
from app.core.validate import validate_structure


def approx(value: float) -> object:
    return pytest.approx(value, abs=1e-9)


def ids(sample) -> str:
    return sample.id


def test_every_mode_has_a_sample() -> None:
    assert {sample.expected_mode for sample in SAMPLES} == set(Mode)
    assert len(SAMPLES) >= 6


def test_sample_ids_are_unique() -> None:
    assert len({sample.id for sample in SAMPLES}) == len(SAMPLES)


def test_get_sample() -> None:
    assert get_sample("xlr-hemofili").expected_mode is Mode.XLR
    assert get_sample("yok") is None


@pytest.mark.parametrize("sample", SAMPLES, ids=ids)
def test_sample_is_structurally_valid(sample) -> None:
    assert validate_structure(sample.pedigree) == []


@pytest.mark.parametrize("sample", SAMPLES, ids=ids)
def test_sample_eliminates_exactly_the_expected_modes(sample) -> None:
    analysis = analyze(sample.pedigree)
    impossible = {m.mode for m in analysis.modes if m.status is ModeStatus.INCONSISTENT}

    assert impossible == sample.impossible
    for mode in analysis.modes:
        if mode.status is ModeStatus.INCONSISTENT:
            assert mode.violations, mode.mode
            # Elenen her model gerekçesinde soyağacındaki bir bireyi göstermeli.
            keys = {p.key for p in sample.pedigree.individuals}
            assert all(v.individual in keys for v in mode.violations), mode.mode


@pytest.mark.parametrize("sample", SAMPLES, ids=ids)
def test_sample_best_mode_is_the_textbook_answer(sample) -> None:
    analysis = analyze(sample.pedigree)
    posterior = {m.mode: m.posterior for m in analysis.modes}

    assert analysis.best_mode is sample.expected_mode
    assert posterior[sample.expected_mode] > 0.5
    assert sum(posterior.values()) == approx(1.0)


@pytest.mark.parametrize("sample", SAMPLES, ids=ids)
def test_sample_next_child_risk(sample) -> None:
    report = child_risk(sample.pedigree, *sample.risk_parents)
    estimates = next(m for m in report.modes if m.mode is sample.expected_mode).estimates

    assert estimates.son.affected == approx(sample.expected_son_risk)
    assert estimates.daughter.affected == approx(sample.expected_daughter_risk)


def test_hemophilia_daughter_is_a_carrier_with_half_probability() -> None:
    sample = get_sample("xlr-hemofili")
    report = child_risk(sample.pedigree, *sample.risk_parents)
    xlr = next(m for m in report.modes if m.mode is Mode.XLR).estimates

    assert xlr.daughter.carrier == approx(0.5)


def test_xld_posterior_reflects_four_to_one_ratio() -> None:
    # XLD'de etkilenmiş babanın kızları kesin etkilenir; AD'de her biri 1/2 olasılıkla.
    # Üç kuşakta bu fark XLD:AD ≈ 4:1 oranına çıkar.
    analysis = analyze(get_sample("xld-hipofosfatemik-rasitizm").pedigree)
    posterior = {m.mode: m.posterior for m in analysis.modes}

    assert posterior[Mode.XLD] == pytest.approx(0.8, abs=0.01)
    assert posterior[Mode.AD] == pytest.approx(0.2, abs=0.01)
