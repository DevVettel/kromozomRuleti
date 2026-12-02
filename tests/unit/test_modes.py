from itertools import product

import pytest

from app.core.models import Phenotype, Sex
from app.core.modes import MODES, Mode, display_genotype

ALL_MODELS = list(MODES.values())
SEXES = [Sex.MALE, Sex.FEMALE, Sex.UNKNOWN]


def approx(value: float) -> object:
    return pytest.approx(value, abs=1e-9)


def ids(model) -> str:
    return model.mode.value


def test_all_six_modes_are_defined() -> None:
    assert set(MODES) == {Mode.AD, Mode.AR, Mode.XLD, Mode.XLR, Mode.YL, Mode.MT}


# --- Değişmezler: her model, her cinsiyet, her ebeveyn çifti ------------------------------


@pytest.mark.parametrize("model", ALL_MODELS, ids=ids)
def test_transmission_sums_to_one_for_every_parent_pair(model) -> None:
    for father, mother, child_sex in product(model.male_genotypes, model.female_genotypes, SEXES):
        dist = model.transmission(father, mother, child_sex)
        assert sum(dist.values()) == approx(1.0), (father, mother, child_sex)
        # Çocuk yalnızca kendi cinsiyetinde mümkün olan bir genotipe sahip olabilir.
        assert set(dist) <= set(model.genotypes(child_sex))


@pytest.mark.parametrize("model", ALL_MODELS, ids=ids)
@pytest.mark.parametrize("sex", SEXES)
def test_founder_prior_sums_to_one(model, sex) -> None:
    prior = model.founder_prior(sex, allele_freq=0.01)
    assert sum(prior.values()) == approx(1.0)
    assert set(prior) == set(model.genotypes(sex))


@pytest.mark.parametrize("model", ALL_MODELS, ids=ids)
def test_affected_and_unaffected_likelihoods_sum_to_one(model) -> None:
    for genotype in model.genotypes(Sex.UNKNOWN):
        total = model.phenotype_likelihood(
            genotype, Phenotype.AFFECTED, 0.8
        ) + model.phenotype_likelihood(genotype, Phenotype.UNAFFECTED, 0.8)
        assert total == approx(1.0)
        assert model.phenotype_likelihood(genotype, Phenotype.UNKNOWN, 0.8) == approx(1.0)


SEX_SPECIFIC_MODELS = [m for m in ALL_MODELS if m.female_genotypes != m.male_genotypes]


@pytest.mark.parametrize("model", SEX_SPECIFIC_MODELS, ids=ids)
def test_transmission_rejects_mother_genotype_as_father(model) -> None:
    female_only = next(g for g in model.female_genotypes if g not in model.male_genotypes)
    with pytest.raises(ValueError):
        model.transmission(female_only, model.female_genotypes[0], Sex.MALE)


# --- Ders kitabı oranları -----------------------------------------------------------------


def test_two_ar_carriers_give_quarter_affected_children() -> None:
    dist = MODES[Mode.AR].transmission("Dd", "Dd", Sex.FEMALE)
    assert dist == {"DD": approx(0.25), "Dd": approx(0.5), "dd": approx(0.25)}


def test_ad_heterozygote_with_normal_partner_gives_half_affected() -> None:
    ad = MODES[Mode.AD]
    dist = ad.transmission("Dd", "dd", Sex.MALE)
    affected = sum(p for g, p in dist.items() if g in ad.affected_genotypes)
    assert affected == approx(0.5)


def test_xlr_carrier_mother_gives_half_affected_sons_and_no_affected_daughters() -> None:
    xlr = MODES[Mode.XLR]
    sons = xlr.transmission("XdY", "XDXd", Sex.MALE)
    daughters = xlr.transmission("XdY", "XDXd", Sex.FEMALE)

    assert sons == {"XDY": approx(0.5), "XdY": approx(0.5)}
    assert daughters == {"XDXd": approx(0.5), "XdXd": approx(0.5)}
    assert not set(daughters) & xlr.affected_genotypes


def test_xld_affected_father_gives_all_daughters_and_no_sons() -> None:
    # Baba X'ini kızlarının hepsine verir, oğullarına hiç vermez.
    xld = MODES[Mode.XLD]
    daughters = xld.transmission("XDY", "XdXd", Sex.FEMALE)
    sons = xld.transmission("XDY", "XdXd", Sex.MALE)

    assert daughters == {"XDXd": approx(1.0)}
    assert sons == {"XdY": approx(1.0)}


def test_xlr_unknown_sex_child_mixes_son_and_daughter() -> None:
    dist = MODES[Mode.XLR].transmission("XdY", "XDXd", Sex.UNKNOWN)
    assert dist == {
        "XDY": approx(0.25),
        "XdY": approx(0.25),
        "XDXd": approx(0.25),
        "XdXd": approx(0.25),
    }


def test_yl_sons_always_inherit_fathers_y_and_daughters_have_none() -> None:
    yl = MODES[Mode.YL]
    assert yl.transmission("YD", "XX", Sex.MALE) == {"YD": approx(1.0)}
    assert yl.transmission("YD", "XX", Sex.FEMALE) == {"XX": approx(1.0)}


def test_yl_female_can_never_be_affected() -> None:
    yl = MODES[Mode.YL]
    assert yl.phenotype_likelihood("XX", Phenotype.AFFECTED, 1.0) == approx(0.0)


@pytest.mark.parametrize("child_sex", SEXES)
def test_mt_child_inherits_mothers_mitochondria_only(child_sex) -> None:
    mt = MODES[Mode.MT]
    assert mt.transmission("MD", "Md", child_sex) == {"Md": approx(1.0)}
    assert mt.transmission("Md", "MD", child_sex) == {"MD": approx(1.0)}


# --- Önsel ve penetrans -------------------------------------------------------------------


def test_autosomal_prior_follows_hardy_weinberg() -> None:
    prior = MODES[Mode.AR].founder_prior(Sex.FEMALE, allele_freq=0.1)
    assert prior == {"DD": approx(0.01), "Dd": approx(0.18), "dd": approx(0.81)}


def test_x_linked_male_prior_equals_allele_frequency() -> None:
    prior = MODES[Mode.XLR].founder_prior(Sex.MALE, allele_freq=0.1)
    assert prior == {"XDY": approx(0.1), "XdY": approx(0.9)}


def test_reduced_penetrance_lets_disease_genotype_look_unaffected() -> None:
    ad = MODES[Mode.AD]
    assert ad.phenotype_likelihood("Dd", Phenotype.UNAFFECTED, 0.7) == approx(0.3)
    # Fenokopi yok: normal genotip hiçbir zaman etkilenmiş görünmez.
    assert ad.phenotype_likelihood("dd", Phenotype.AFFECTED, 0.7) == approx(0.0)


@pytest.mark.parametrize(
    ("mode", "carriers"),
    [
        (Mode.AD, set()),
        (Mode.AR, {"Dd"}),
        (Mode.XLD, set()),
        (Mode.XLR, {"XDXd"}),
        (Mode.YL, set()),
        (Mode.MT, set()),
    ],
)
def test_carrier_genotypes(mode, carriers) -> None:
    assert MODES[mode].carrier_genotypes == carriers


@pytest.mark.parametrize(
    ("genotype", "shown"),
    [("Dd", "Dd"), ("XDXd", "XᴰXᵈ"), ("XdY", "XᵈY"), ("YD", "Yᴰ"), ("Md", "Mᵈ"), ("XX", "XX")],
)
def test_display_genotype(genotype, shown) -> None:
    assert display_genotype(genotype) == shown
