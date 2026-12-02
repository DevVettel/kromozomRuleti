"""Testlerde soyağacı kurmayı kısaltan yardımcılar.

pedigree(
    person("I-1", "M", "unaffected"),
    person("I-2", "F", "unaffected"),
    person("II-1", "F", "affected", father="I-1", mother="I-2"),
)
"""

from app.core.models import AnalysisParams, Individual, Pedigree, Phenotype, Sex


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
