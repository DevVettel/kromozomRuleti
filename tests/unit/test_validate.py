import pytest

from app.core.validate import IssueCode, StructuralError, ensure_valid, validate_structure
from helpers import pedigree, person


def codes(issues) -> list[IssueCode]:
    return [issue.code for issue in issues]


# --- Geçerli soyağaçları -------------------------------------------------------------


def test_single_founder_is_valid() -> None:
    assert validate_structure(pedigree(person("I-1", "F"))) == []


def test_three_generation_family_is_valid() -> None:
    family = pedigree(
        person("I-1", "M", "affected"),
        person("I-2", "F", "unaffected"),
        person("II-1", "F", "unaffected", father="I-1", mother="I-2"),
        person("II-2", "M", "unaffected"),
        person("III-1", "M", "affected", father="II-2", mother="II-1"),
        person("III-2", "U", "unknown", father="II-2", mother="II-1"),
    )

    assert validate_structure(family) == []


def test_consanguineous_loop_is_not_a_cycle() -> None:
    # Kuzen evliliği soyağacında bir "döngü" oluşturur ama kimse kendi atası değildir;
    # bu geçerli bir soyağacıdır ve reddedilmemelidir.
    family = pedigree(
        person("I-1", "M"),
        person("I-2", "F"),
        person("II-1", "M", father="I-1", mother="I-2"),
        person("II-2", "F", father="I-1", mother="I-2"),
        person("II-3", "F"),
        person("II-4", "M"),
        person("III-1", "M", father="II-1", mother="II-3"),
        person("III-2", "F", father="II-4", mother="II-2"),
        person("IV-1", "F", "affected", father="III-1", mother="III-2"),
    )

    assert validate_structure(family) == []


def test_ensure_valid_passes_silently_for_valid_pedigree() -> None:
    ensure_valid(pedigree(person("I-1", "M")))


# --- Boyut sınırı --------------------------------------------------------------------


def test_too_many_individuals_is_rejected_with_the_limit_in_message() -> None:
    crowd = pedigree(*(person(f"P{i}", "F") for i in range(41)))

    issues = validate_structure(crowd)

    assert codes(issues) == [IssueCode.TOO_MANY_INDIVIDUALS]
    assert "41" in issues[0].message
    assert "40" in issues[0].message


def test_size_limit_is_configurable() -> None:
    family = pedigree(person("A", "M"), person("B", "F"), person("C", "F"))

    assert codes(validate_structure(family, max_individuals=2)) == [IssueCode.TOO_MANY_INDIVIDUALS]
    assert validate_structure(family, max_individuals=3) == []


# --- Anahtar ve ebeveyn referansları -------------------------------------------------


def test_duplicate_key_is_reported_once_with_count() -> None:
    family = pedigree(person("I-1", "M"), person("I-1", "F"), person("I-1", "U"))

    issues = validate_structure(family)

    assert codes(issues) == [IssueCode.DUPLICATE_KEY]
    assert "3 kez" in issues[0].message


def test_unknown_parent_is_reported() -> None:
    family = pedigree(person("I-1", "M"), person("II-1", "F", father="I-1", mother="YOK"))

    issues = validate_structure(family)

    assert codes(issues) == [IssueCode.UNKNOWN_PARENT]
    assert issues[0].individuals == ["II-1"]
    assert "YOK" in issues[0].message


@pytest.mark.parametrize(
    ("father", "mother"), [("I-1", None), (None, "I-2")], ids=["only-father", "only-mother"]
)
def test_single_parent_is_reported(father: str | None, mother: str | None) -> None:
    family = pedigree(
        person("I-1", "M"),
        person("I-2", "F"),
        person("II-1", "F", father=father, mother=mother),
    )

    assert codes(validate_structure(family)) == [IssueCode.SINGLE_PARENT]


def test_self_parent_is_reported_without_a_duplicate_cycle_issue() -> None:
    family = pedigree(person("I-2", "F"), person("I-1", "M", father="I-1", mother="I-2"))

    assert codes(validate_structure(family)) == [IssueCode.SELF_PARENT]


# --- Cinsiyet / rol uyumu ------------------------------------------------------------


@pytest.mark.parametrize("father_sex", ["F", "U"])
def test_father_must_be_male(father_sex: str) -> None:
    family = pedigree(
        person("I-1", father_sex),
        person("I-2", "F"),
        person("II-1", "M", father="I-1", mother="I-2"),
    )

    issues = validate_structure(family)

    assert codes(issues) == [IssueCode.FATHER_NOT_MALE]
    assert issues[0].individuals == ["I-1", "II-1"]


@pytest.mark.parametrize("mother_sex", ["M", "U"])
def test_mother_must_be_female(mother_sex: str) -> None:
    family = pedigree(
        person("I-1", "M"),
        person("I-2", mother_sex),
        person("II-1", "M", father="I-1", mother="I-2"),
    )

    assert codes(validate_structure(family)) == [IssueCode.MOTHER_NOT_FEMALE]


# --- Döngüler ------------------------------------------------------------------------


def test_two_person_cycle_is_reported_once_with_path() -> None:
    # A, B'nin babası; B de A'nın babası → ikisi de kendi atası.
    family = pedigree(
        person("C", "F"),
        person("A", "M", father="B", mother="C"),
        person("B", "M", father="A", mother="C"),
    )

    issues = validate_structure(family)

    assert codes(issues) == [IssueCode.CYCLE]
    assert set(issues[0].individuals) == {"A", "B"}
    assert "A → B → A" in issues[0].message


def test_three_generation_cycle_is_reported() -> None:
    # Torun, büyükbabanın babası olarak kaydedilmiş.
    family = pedigree(
        person("anne1", "F"),
        person("anne2", "F"),
        person("anne3", "F"),
        person("dede", "M", father="torun", mother="anne1"),
        person("baba", "M", father="dede", mother="anne2"),
        person("torun", "M", father="baba", mother="anne3"),
    )

    issues = validate_structure(family)

    assert codes(issues) == [IssueCode.CYCLE]
    assert set(issues[0].individuals) == {"dede", "baba", "torun"}


# --- Birden fazla sorun ve istisna ---------------------------------------------------


def test_all_issues_are_collected_in_a_single_pass() -> None:
    family = pedigree(
        person("I-1", "F"),
        person("I-2", "F"),
        person("II-1", "M", father="I-1", mother="I-2"),
        person("II-2", "F", father="I-1"),
        person("II-2", "M"),
    )

    assert set(codes(validate_structure(family))) == {
        IssueCode.DUPLICATE_KEY,
        IssueCode.FATHER_NOT_MALE,
        IssueCode.SINGLE_PARENT,
    }


def test_ensure_valid_raises_with_all_issues() -> None:
    family = pedigree(person("I-1", "M", father="I-1", mother="X"))

    with pytest.raises(StructuralError) as excinfo:
        ensure_valid(family)

    assert set(codes(excinfo.value.issues)) == {IssueCode.SELF_PARENT, IssueCode.UNKNOWN_PARENT}
