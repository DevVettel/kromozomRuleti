import pytest
from pydantic import ValidationError

from app.api.schemas import ChildTarget, IndividualTarget, RiskRequest

PEDIGREE = {"individuals": [{"key": "I-1", "sex": "M"}]}


def test_risk_target_is_chosen_by_type() -> None:
    individual = RiskRequest.model_validate(
        {"pedigree": PEDIGREE, "target": {"type": "individual", "key": "I-1"}}
    )
    child = RiskRequest.model_validate(
        {"pedigree": PEDIGREE, "target": {"type": "child", "father": "I-1", "mother": "I-2"}}
    )

    assert isinstance(individual.target, IndividualTarget)
    assert isinstance(child.target, ChildTarget)


@pytest.mark.parametrize(
    "target",
    [
        {"type": "sibling", "key": "I-1"},
        {"type": "child", "father": "I-1"},
        {"key": "I-1"},
    ],
)
def test_malformed_risk_target_is_rejected(target) -> None:
    with pytest.raises(ValidationError):
        RiskRequest.model_validate({"pedigree": PEDIGREE, "target": target})


def test_analysis_params_out_of_range_are_rejected() -> None:
    with pytest.raises(ValidationError):
        RiskRequest.model_validate(
            {
                "pedigree": {**PEDIGREE, "params": {"allele_freq": 0.9}},
                "target": {"type": "individual", "key": "I-1"},
            }
        )
