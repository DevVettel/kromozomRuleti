"""Testlerde soyağacı kurmayı kısaltan yardımcılar.

pedigree(
    person("I-1", "M", "unaffected"),
    person("I-2", "F", "unaffected"),
    person("II-1", "F", "affected", father="I-1", mother="I-2"),
)
"""

import json
from pathlib import Path
from typing import Any

from app.core.models import AnalysisParams, Individual, Pedigree, Phenotype, Sex

FIXTURES = Path(__file__).parent / "fixtures"


def fixture(name: str) -> Any:
    """`tests/fixtures/` altındaki örnek istek/yanıtlardan birini okur."""
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def without_elapsed(body: dict[str, Any]) -> dict[str, Any]:
    """Süre makineye göre değişir; örnek yanıtlarla karşılaştırırken dışarıda bırakılır."""
    return {k: v for k, v in body.items() if k != "elapsed_ms"}


def person(
    key: str,
    sex: str,
    phenotype: str = "unknown",
    *,
    father: str | None = None,
    mother: str | None = None,
) -> Individual:
    return Individual(
        key=key, sex=Sex(sex), phenotype=Phenotype(phenotype), father=father, mother=mother
    )


def pedigree(*individuals: Individual, params: AnalysisParams | None = None) -> Pedigree:
    return Pedigree(individuals=list(individuals), params=params or AnalysisParams())


def large_family() -> Pedigree:
    """Dört kuşaklı, 40 bireylik bir aile (performans ve sınır testleri için).

    Herkesin fenotipi bilinir, iki kuzen etkilenmiştir; dışarıdan evlenen eşler kurucudur.
    Böyle bir ailede sayım alanı kısıt yayılımı olmadan 3⁴⁰ atama olurdu.
    """
    people = [person("I-1", "M", "unaffected"), person("I-2", "F", "unaffected")]
    affected = {"III-1", "IV-5"}

    def couple(blood: str, sex: str, spouse_key: str) -> tuple[str, str]:
        spouse_sex = "F" if sex == "M" else "M"
        people.append(person(spouse_key, spouse_sex, "unaffected"))
        return (blood, spouse_key) if sex == "M" else (spouse_key, blood)

    def children(parents: tuple[str, str], prefix: str, start: int, count: int) -> list[str]:
        father, mother = parents
        keys = []
        for n in range(start, start + count):
            key = f"{prefix}-{n}"
            sex = "M" if n % 2 else "F"
            phenotype = "affected" if key in affected else "unaffected"
            people.append(person(key, sex, phenotype, father=father, mother=mother))
            keys.append(key)
        return keys

    second = children(("I-1", "I-2"), "II", 1, 4)
    third: list[str] = []
    for i, key in enumerate(second):
        sex = "M" if (i + 1) % 2 else "F"
        third += children(couple(key, sex, f"E2-{i + 1}"), "III", 3 * i + 1, 3)
    fourth_start = 1
    for i, key in enumerate(third[1:12:3]):
        sex = next(p.sex.value for p in people if p.key == key)
        count = 4 if i < 2 else 3
        children(couple(key, sex, f"E3-{i + 1}"), "IV", fourth_start, count)
        fourth_start += count
    return pedigree(*people)


def wide_family(penetrance: float = 0.8) -> Pedigree:
    """Üç kuşaklı, 32 bireylik geniş bir aile: altı evli çocuk, dışarıdan altı eş.

    Eksik penetransta kısıt yayılımı kümeleri pek daraltmaz; dışarıdan evlenen eşler sıranın
    başına yığılırsa sayım `max_states`'i aşar (#28).
    """
    people = [person("I-1", "M", "unaffected"), person("I-2", "F", "unaffected")]
    for i in range(1, 7):
        blood_sex, spouse_sex = ("M", "F") if i % 2 else ("F", "M")
        blood, spouse = f"II-{2 * i - 1}", f"II-{2 * i}"
        people.append(person(blood, blood_sex, "unaffected", father="I-1", mother="I-2"))
        people.append(person(spouse, spouse_sex, "unaffected"))
        father, mother = (blood, spouse) if blood_sex == "M" else (spouse, blood)
        for j in range(1, 4):
            key = f"III-{3 * (i - 1) + j}"
            phenotype = "affected" if key == "III-5" else "unaffected"
            people.append(
                person(key, "M" if j % 2 else "F", phenotype, father=father, mother=mother)
            )
    return pedigree(*people, params=AnalysisParams(penetrance=penetrance))
