"""Yapısal doğrulama: genetik analizden ÖNCE soyağacının bir soyağacı olup olmadığı.

Buradaki sorunlar girdi hatasıdır ve API'de `422` olur. Genetik tutarsızlıklar (ör. iki
etkilenmemiş ebeveynin etkilenmiş çocuğu) burada DEĞİL, `constraints.py`'de bulunur ve
bir sonuç olarak döner (ADR-05).

Doğrulama ilk hatada durmaz; kullanıcı bütün sorunları tek seferde görsün diye hepsini toplar.
"""

from collections import Counter
from enum import StrEnum

from pydantic import BaseModel, ConfigDict

from app.core.models import Individual, Pedigree, Sex

DEFAULT_MAX_INDIVIDUALS = 40

_SEX_NAMES = {Sex.MALE: "erkek", Sex.FEMALE: "kadın", Sex.UNKNOWN: "bilinmiyor"}


class IssueCode(StrEnum):
    TOO_MANY_INDIVIDUALS = "too_many_individuals"
    DUPLICATE_KEY = "duplicate_key"
    UNKNOWN_PARENT = "unknown_parent"
    SINGLE_PARENT = "single_parent"
    SELF_PARENT = "self_parent"
    FATHER_NOT_MALE = "father_not_male"
    MOTHER_NOT_FEMALE = "mother_not_female"
    CYCLE = "cycle"


class StructuralIssue(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: IssueCode
    message: str
    individuals: list[str]


class StructuralError(Exception):
    def __init__(self, issues: list[StructuralIssue]) -> None:
        self.issues = issues
        super().__init__("; ".join(issue.message for issue in issues))


def validate_structure(
    pedigree: Pedigree, max_individuals: int = DEFAULT_MAX_INDIVIDUALS
) -> list[StructuralIssue]:
    """Soyağacındaki tüm yapısal sorunları döndürür; boş liste = geçerli."""
    count = len(pedigree.individuals)
    if count > max_individuals:
        # Boyut sınırı kötüye kullanıma karşı koruma; aşıldıysa diğer kontrolleri yapmaya değmez.
        return [
            StructuralIssue(
                code=IssueCode.TOO_MANY_INDIVIDUALS,
                message=(
                    f"Soyağacında {count} birey var; en fazla {max_individuals} "
                    "bireye izin veriliyor."
                ),
                individuals=[],
            )
        ]

    people = pedigree.by_key()
    issues = _duplicate_keys(pedigree)
    for person in pedigree.individuals:
        issues += _parent_issues(person, people)
    issues += _cycles(pedigree, people)
    return issues


def ensure_valid(pedigree: Pedigree, max_individuals: int = DEFAULT_MAX_INDIVIDUALS) -> None:
    issues = validate_structure(pedigree, max_individuals)
    if issues:
        raise StructuralError(issues)


def _duplicate_keys(pedigree: Pedigree) -> list[StructuralIssue]:
    counts = Counter(person.key for person in pedigree.individuals)
    return [
        StructuralIssue(
            code=IssueCode.DUPLICATE_KEY,
            message=f"'{key}' anahtarı {n} kez kullanılmış; her bireyin anahtarı benzersiz olmalı.",
            individuals=[key],
        )
        for key, n in counts.items()
        if n > 1
    ]


def _parent_issues(person: Individual, people: dict[str, Individual]) -> list[StructuralIssue]:
    issues: list[StructuralIssue] = []

    if (person.father is None) != (person.mother is None):
        known = "babası" if person.father else "annesi"
        issues.append(
            StructuralIssue(
                code=IssueCode.SINGLE_PARENT,
                message=(
                    f"{person.key} bireyinin yalnızca {known} kayıtlı. Ebeveynler ya ikisi "
                    "birlikte ya hiç belirtilmemeli; bilinmeyen ebeveyn için fenotipi "
                    "'bilinmiyor' olan bir birey ekleyin."
                ),
                individuals=[person.key],
            )
        )

    roles = (
        (person.father, "babası", Sex.MALE, IssueCode.FATHER_NOT_MALE),
        (person.mother, "annesi", Sex.FEMALE, IssueCode.MOTHER_NOT_FEMALE),
    )
    for parent_key, role, expected_sex, wrong_sex_code in roles:
        if parent_key is None:
            continue
        if parent_key == person.key:
            issues.append(
                StructuralIssue(
                    code=IssueCode.SELF_PARENT,
                    message=f"{person.key} bireyi kendi {role} olarak belirtilmiş.",
                    individuals=[person.key],
                )
            )
        elif parent_key not in people:
            issues.append(
                StructuralIssue(
                    code=IssueCode.UNKNOWN_PARENT,
                    message=(
                        f"{person.key} bireyinin {role} olarak belirtilen '{parent_key}' "
                        "soyağacında yok."
                    ),
                    individuals=[person.key],
                )
            )
        elif people[parent_key].sex != expected_sex:
            # X'e bağlı modellerde baba/anne rolü aktarımı belirler; cinsiyet tahmin edilemez.
            actual = _SEX_NAMES[people[parent_key].sex]
            issues.append(
                StructuralIssue(
                    code=wrong_sex_code,
                    message=(
                        f"{parent_key}, {person.key} bireyinin {role} olarak belirtilmiş "
                        f"ama cinsiyeti '{actual}'."
                    ),
                    individuals=[parent_key, person.key],
                )
            )
    return issues


def _cycles(pedigree: Pedigree, people: dict[str, Individual]) -> list[StructuralIssue]:
    """Ebeveyn kenarlarında döngü arar (bir birey kendi atası olamaz).

    Kendi kendinin ebeveyni olma `SELF_PARENT` olarak ayrıca raporlandığı için burada
    atlanır; aynı döngü farklı bireylerden başlanarak bulunursa bir kez raporlanır.
    """
    unvisited, in_progress, done = 0, 1, 2
    state = dict.fromkeys(people, unvisited)
    path: list[str] = []
    seen_cycles: set[frozenset[str]] = set()
    issues: list[StructuralIssue] = []

    def parents(key: str) -> list[str]:
        person = people[key]
        return [
            parent
            for parent in (person.father, person.mother)
            if parent is not None and parent != key and parent in people
        ]

    def visit(key: str) -> None:
        state[key] = in_progress
        path.append(key)
        for parent in parents(key):
            if state[parent] == in_progress:
                cycle = [*path[path.index(parent) :], parent]
                members = frozenset(cycle)
                if members not in seen_cycles:
                    seen_cycles.add(members)
                    issues.append(
                        StructuralIssue(
                            code=IssueCode.CYCLE,
                            message=(
                                f"Soyağacında döngü var: {' → '.join(cycle)} (her ok "
                                "'ebeveyni' anlamına gelir). Bir birey kendi atası olamaz."
                            ),
                            individuals=cycle[:-1],
                        )
                    )
            elif state[parent] == unvisited:
                visit(parent)
        path.pop()
        state[key] = done

    for person in pedigree.individuals:
        if state[person.key] == unvisited:
            visit(person.key)
    return issues
