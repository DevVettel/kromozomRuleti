import pytest
from pydantic import ValidationError

from app.core.models import AnalysisParams, Individual, Pedigree, Phenotype, Sex
from helpers import pedigree, person


def test_individual_defaults_to_unknown_phenotype_and_no_parents() -> None:
    individual = Individual(key="I-1", sex=Sex.MALE)

    assert individual.phenotype is Phenotype.UNKNOWN
    assert individual.is_founder


def test_individual_with_parents_is_not_founder() -> None:
    child = person("II-1", "F", father="I-1", mother="I-2")

    assert not child.is_founder


def test_key_whitespace_is_stripped() -> None:
    assert Individual(key="  II-3 ", sex=Sex.FEMALE).key == "II-3"


@pytest.mark.parametrize("key", ["", "   ", "x" * 21])
def test_invalid_key_is_rejected(key: str) -> None:
    with pytest.raises(ValidationError):
        Individual(key=key, sex=Sex.MALE)


def test_unknown_sex_value_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Individual.model_validate({"key": "I-1", "sex": "X"})


def test_default_params() -> None:
    params = AnalysisParams()

    assert params.allele_freq == pytest.approx(0.01)
    assert params.penetrance == pytest.approx(1.0)


@pytest.mark.parametrize("allele_freq", [0, -0.1, 0.51])
def test_allele_freq_out_of_range_is_rejected(allele_freq: float) -> None:
    with pytest.raises(ValidationError):
        AnalysisParams(allele_freq=allele_freq)


@pytest.mark.parametrize("penetrance", [0, 1.01])
def test_penetrance_out_of_range_is_rejected(penetrance: float) -> None:
    with pytest.raises(ValidationError):
        AnalysisParams(penetrance=penetrance)


def test_empty_pedigree_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Pedigree(individuals=[])


def test_children_of_finds_children_through_either_parent() -> None:
    family = pedigree(
        person("I-1", "M"),
        person("I-2", "F"),
        person("II-1", "F", father="I-1", mother="I-2"),
        person("II-2", "M", father="I-1", mother="I-2"),
        person("II-3", "M"),
    )

    assert [c.key for c in family.children_of("I-1")] == ["II-1", "II-2"]
    assert [c.key for c in family.children_of("I-2")] == ["II-1", "II-2"]
    assert family.children_of("II-3") == []
