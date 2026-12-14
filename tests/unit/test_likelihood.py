import math
import random
from functools import cache
from itertools import product

import pytest

from app.core.constraints import propagate
from app.core.likelihood import TooComplexError, compute
from app.core.models import AnalysisParams, Individual, Pedigree, Phenotype, Sex
from app.core.modes import MODES, InheritanceModel, Mode
from helpers import large_family, pedigree, person, wide_family

ALL_MODES = list(Mode)


def approx(value: float) -> object:
    return pytest.approx(value, abs=1e-9)


def same(value: float) -> object:
    # Olabilirlikler q^k mertebesinde çok küçük sayılar olabilir; mutlak tolerans anlamsız
    # kalacağı için burada göreli karşılaştırma yapılır.
    return pytest.approx(value, rel=1e-9, abs=1e-300)


def analyse(family: Pedigree, mode: Mode, targets=(), **kwargs):
    model = MODES[mode]
    constraints = propagate(family, model)
    assert constraints.consistent
    return compute(family, model, constraints.domains, targets=targets, **kwargs)


# --- Çapraz doğrulama: budanmamış kaba kuvvet sayım ------------------------------------------


def brute_force(family: Pedigree, model: InheritanceModel) -> tuple[float, dict[str, dict]]:
    """Kısıt yayılımı, budama ve önbellek olmadan bütün genotip atamalarını gezer."""
    people = family.individuals
    q, penetrance = family.params.allele_freq, family.params.penetrance
    transmission = cache(model.transmission)
    priors = {p.key: model.founder_prior(p.sex, q) for p in people}
    total = 0.0
    weights: dict[str, dict[str, float]] = {p.key: {} for p in people}
    for combo in product(*(model.genotypes(p.sex) for p in people)):
        genotype = {p.key: g for p, g in zip(people, combo, strict=True)}
        weight = 1.0
        for p in people:
            g = genotype[p.key]
            if p.father is None:
                weight *= priors[p.key].get(g, 0.0)
            else:
                produced = transmission(genotype[p.father], genotype[p.mother], p.sex)
                weight *= produced.get(g, 0.0)
            weight *= model.phenotype_likelihood(g, p.phenotype, penetrance)
            if weight == 0:
                break
        total += weight
        for key, g in genotype.items():
            weights[key][g] = weights[key].get(g, 0.0) + weight
    marginals = {
        key: {g: w / total for g, w in dist.items() if w > 0} for key, dist in weights.items()
    }
    return total, marginals


def random_family(rng: random.Random, penetrance: float) -> Pedigree:
    """Üç kuşaklı, 5–9 bireylik rastgele ama yapısal olarak geçerli bir aile."""
    phenotypes = list(Phenotype)
    people: list[Individual] = []

    def add(key: str, sex: str, father: str | None = None, mother: str | None = None) -> str:
        people.append(person(key, sex, rng.choice(phenotypes), father=father, mother=mother))
        return key

    father, mother = add("I-1", "M"), add("I-2", "F")
    children = [
        add(f"II-{i}", rng.choice("MF"), father, mother) for i in range(1, rng.randint(2, 3) + 1)
    ]
    for i, child in enumerate(children[:2], start=1):
        child_sex = next(p.sex for p in people if p.key == child)
        spouse = add(f"S-{i}", "F" if child_sex is Sex.MALE else "M")
        dad, mom = (child, spouse) if child_sex is Sex.MALE else (spouse, child)
        # Kaba kuvvet sayım 3ⁿ büyüdüğü için aile 9 bireyle sınırlı tutulur.
        for j in range(rng.randint(1, 2) if i == 1 else 1):
            add(f"III-{i}{j}", rng.choice("MFU"), dad, mom)
    return Pedigree(individuals=people, params=AnalysisParams(penetrance=penetrance))


@pytest.mark.parametrize("seed", range(30))
@pytest.mark.parametrize("penetrance", [1.0, 0.7])
def test_matches_brute_force_on_random_families(seed, penetrance) -> None:
    family = random_family(random.Random(seed), penetrance)
    keys = [p.key for p in family.individuals]

    for mode in ALL_MODES:
        model = MODES[mode]
        expected_total, expected_marginals = brute_force(family, model)
        constraints = propagate(family, model)

        if not constraints.consistent:
            # Kısıt yayılımı yalnızca gerçekten imkânsız olanı reddetmeli.
            assert expected_total == 0, (mode, seed)
            continue

        result = compute(family, model, constraints.domains, targets=keys)
        assert result.likelihood == same(expected_total), (mode, seed)
        if expected_total == 0:
            continue
        for key in keys:
            got = result.marginals[key]
            assert set(got) == set(expected_marginals[key]), (mode, seed, key)
            for genotype, prob in expected_marginals[key].items():
                assert got[genotype] == approx(prob), (mode, seed, key, genotype)


# --- Değişmezler ve ders kitabı değerleri -----------------------------------------------------


def test_marginals_sum_to_one() -> None:
    family = random_family(random.Random(7), 0.8)
    keys = [p.key for p in family.individuals]
    result = analyse(family, Mode.AD, targets=keys)

    for key in keys:
        assert sum(result.marginals[key].values()) == approx(1.0)


def test_parents_of_affected_ar_child_are_certainly_carriers() -> None:
    family = pedigree(
        person("I-1", "M", "unaffected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "affected", father="I-1", mother="I-2"),
        person("II-2", "M", "unknown", father="I-1", mother="I-2"),
    )
    result = analyse(family, Mode.AR, targets=["I-1", "II-2"])

    assert result.marginals["I-1"] == {"Dd": approx(1.0)}
    # Kardeş: DD 1/4, Dd 1/2, dd 1/4 — fenotipi bilinmediği için koşullanmamış Mendel oranı.
    assert result.marginals["II-2"] == {"DD": approx(0.25), "Dd": approx(0.5), "dd": approx(0.25)}


def test_single_founder_likelihood_is_hardy_weinberg() -> None:
    q = 0.1
    family = pedigree(person("I-1", "F", "affected"), params=AnalysisParams(allele_freq=q))

    assert analyse(family, Mode.AR).likelihood == approx(q * q)
    assert analyse(family, Mode.AD).likelihood == approx(1 - (1 - q) ** 2)


def test_unknown_leaf_without_target_is_pruned() -> None:
    family = pedigree(
        person("I-1", "M", "affected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "U", "unknown", father="I-1", mother="I-2"),
    )
    with_leaf = analyse(family, Mode.AD)
    without_leaf = analyse(pedigree(*family.individuals[:2]), Mode.AD)

    assert with_leaf.likelihood == approx(without_leaf.likelihood)
    # Budanan yaprak hiç durum üretmez.
    assert with_leaf.states == without_leaf.states


# --- Karmaşıklık koruması ---------------------------------------------------------------------


def test_exceeding_max_states_raises_too_complex() -> None:
    family = random_family(random.Random(3), 0.7)
    with pytest.raises(TooComplexError):
        analyse(family, Mode.AD, max_states=2)


def test_forty_person_family_stays_well_under_the_state_limit() -> None:
    family = large_family()
    assert len(family.individuals) == 40

    for mode in (Mode.AR, Mode.AD, Mode.XLR):
        model = MODES[mode]
        constraints = propagate(family, model)
        if not constraints.consistent:
            continue
        result = compute(family, model, constraints.domains)
        assert result.likelihood > 0
        assert not math.isnan(result.likelihood)
        assert result.states < 20_000, mode


def test_married_in_founders_do_not_widen_the_frontier() -> None:
    # Eksik penetransta kümeler daralmaz; dışarıdan evlenen altı eş sıranın başına
    # yığıldığında AD ve AR 200.000 durumu aşıp `too_complex` oluyordu (#28).
    family = wide_family(penetrance=0.8)

    for mode in Mode:
        model = MODES[mode]
        constraints = propagate(family, model)
        if not constraints.consistent:
            continue
        result = compute(family, model, constraints.domains)
        assert result.likelihood > 0
        assert result.states < 20_000, mode
