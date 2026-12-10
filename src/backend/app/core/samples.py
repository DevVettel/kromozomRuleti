"""Ders kitabı örnek soyağaçları.

Her kalıtım modeli için bir klasik vaka. Bu liste hem `GET /api/samples`'ın verisi hem de
altın testlerin fikstürüdür (CLAUDE.md §5): beklenen en olası model, elenmesi gereken
modeller ve önerilen iki ebeveynin sonraki çocuğu için beklenen risk burada yazılıdır.

Soyağaçları gerçek ailelere değil, ders kitaplarındaki tipik desenlere dayanır; bireyler
yalnızca kuşak etiketi taşır (CLAUDE.md §7).
"""

from pydantic import BaseModel, ConfigDict

from app.core.models import Individual, Pedigree, Phenotype, Sex
from app.core.modes import Mode


class Sample(BaseModel):
    model_config = ConfigDict(frozen=True)

    id: str
    title: str
    condition: str
    description: str
    pedigree: Pedigree
    expected_mode: Mode
    # Kısıt yayılımının elemesi gereken modeller; geri kalanlar tutarlıdır.
    impossible: frozenset[Mode]
    # Risk panelinde önerilecek çift ve beklenen modele göre sonraki çocuk riski.
    risk_parents: tuple[str, str]
    expected_son_risk: float
    expected_daughter_risk: float


_P = {"+": Phenotype.AFFECTED, "-": Phenotype.UNAFFECTED, "?": Phenotype.UNKNOWN}


def _family(*rows: str) -> Pedigree:
    """Kısa yazım: `"II-1 M + I-1 I-2"` → erkek, etkilenmiş, babası I-1, annesi I-2."""
    people = []
    for row in rows:
        key, sex, phenotype, *parents = row.split()
        father, mother = parents if parents else (None, None)
        people.append(
            Individual(key=key, sex=Sex(sex), phenotype=_P[phenotype], father=father, mother=mother)
        )
    return Pedigree(individuals=people)


SAMPLES: tuple[Sample, ...] = (
    Sample(
        id="ar-kistik-fibrozis",
        title="Kistik fibrozis",
        condition="Kistik fibrozis",
        description=(
            "Sağlıklı iki ebeveynin bir kızı hasta. Hastalık bir kuşak atlamış gibi görünür: "
            "ebeveynler taşıyıcıdır. Etkilenmiş kız, dominant ve X'e bağlı modelleri eler."
        ),
        pedigree=_family(
            "I-1 M -",
            "I-2 F -",
            "II-1 M - I-1 I-2",
            "II-2 F + I-1 I-2",
            "II-3 M - I-1 I-2",
        ),
        expected_mode=Mode.AR,
        impossible=frozenset({Mode.AD, Mode.XLD, Mode.XLR, Mode.YL, Mode.MT}),
        risk_parents=("I-1", "I-2"),
        expected_son_risk=0.25,
        expected_daughter_risk=0.25,
    ),
    Sample(
        id="ad-huntington",
        title="Huntington hastalığı",
        condition="Huntington hastalığı",
        description=(
            "Hastalık her kuşakta görülür, iki cinsiyette de çıkar ve babadan oğula geçer. "
            "Etkilenmiş babanın sağlıklı kızı XLD'yi, etkilenmiş kızlar YL'yi eler."
        ),
        pedigree=_family(
            "I-1 M +",
            "I-2 F -",
            "II-1 M + I-1 I-2",
            "II-2 F - I-1 I-2",
            "II-3 F + I-1 I-2",
            "II-4 F -",
            "III-1 M + II-1 II-4",
            "III-2 F - II-1 II-4",
            "III-3 M - II-1 II-4",
        ),
        expected_mode=Mode.AD,
        impossible=frozenset({Mode.XLD, Mode.YL, Mode.MT}),
        risk_parents=("II-1", "II-4"),
        expected_son_risk=0.5,
        expected_daughter_risk=0.5,
    ),
    Sample(
        id="xlr-hemofili",
        title="Hemofili A",
        condition="Hemofili A",
        description=(
            "Yalnızca erkekler etkilenmiş; hastalık sağlıklı taşıyıcı kadınlar üzerinden "
            "aktarılıyor. II-2 etkilenmiş bir oğul doğurduğu için kesin taşıyıcıdır."
        ),
        pedigree=_family(
            "I-1 M -",
            "I-2 F -",
            "II-1 M + I-1 I-2",
            "II-2 F - I-1 I-2",
            "II-3 M - I-1 I-2",
            "II-4 M -",
            "III-1 M + II-4 II-2",
            "III-2 F - II-4 II-2",
            "III-3 M - II-4 II-2",
        ),
        expected_mode=Mode.XLR,
        impossible=frozenset({Mode.AD, Mode.XLD, Mode.YL, Mode.MT}),
        risk_parents=("II-4", "II-2"),
        expected_son_risk=0.5,
        expected_daughter_risk=0.0,
    ),
    Sample(
        id="xld-hipofosfatemik-rasitizm",
        title="Hipofosfatemik raşitizm",
        condition="X'e bağlı hipofosfatemik raşitizm",
        description=(
            "Etkilenmiş baba hastalığı bütün kızlarına verir, oğullarına hiç vermez; "
            "etkilenmiş anne ise çocuklarının yarısına verir."
        ),
        pedigree=_family(
            "I-1 M +",
            "I-2 F -",
            "II-1 F + I-1 I-2",
            "II-2 M - I-1 I-2",
            "II-3 F + I-1 I-2",
            "II-4 M -",
            "III-1 M + II-4 II-1",
            "III-2 F - II-4 II-1",
            "III-3 F + II-4 II-1",
        ),
        expected_mode=Mode.XLD,
        impossible=frozenset({Mode.XLR, Mode.YL, Mode.MT}),
        risk_parents=("II-4", "II-1"),
        expected_son_risk=0.5,
        expected_daughter_risk=0.5,
    ),
    Sample(
        id="yl-kulak-killilik",
        title="Kulak kepçesi kıllılığı",
        condition="Kulak kepçesi kıllılığı (hipertrikoz)",
        description=(
            "Ders kitaplarının klasik Y'ye bağlı örneği: özellik yalnızca babadan oğula "
            "geçer, hiçbir kadında görülmez ve etkilenmiş babanın bütün oğulları etkilenir."
        ),
        pedigree=_family(
            "I-1 M +",
            "I-2 F -",
            "II-1 M + I-1 I-2",
            "II-2 F - I-1 I-2",
            "II-3 M + I-1 I-2",
            "II-4 F -",
            "II-5 F -",
            "III-1 M + II-1 II-4",
            "III-2 F - II-1 II-4",
            "III-3 M + II-3 II-5",
        ),
        expected_mode=Mode.YL,
        impossible=frozenset({Mode.XLD, Mode.MT}),
        risk_parents=("II-1", "II-4"),
        expected_son_risk=1.0,
        expected_daughter_risk=0.0,
    ),
    Sample(
        id="mt-leber",
        title="Leber kalıtsal optik nöropatisi",
        condition="Leber kalıtsal optik nöropatisi (LHON)",
        description=(
            "Etkilenmiş annenin bütün çocukları etkilenir; etkilenmiş babanın çocuklarının "
            "hiçbiri etkilenmez. Mitokondri yalnızca anneden aktarılır."
        ),
        pedigree=_family(
            "I-1 M -",
            "I-2 F +",
            "II-1 M + I-1 I-2",
            "II-2 F + I-1 I-2",
            "II-3 F -",
            "II-4 M -",
            "III-1 F - II-1 II-3",
            "III-2 M - II-1 II-3",
            "III-3 M + II-4 II-2",
            "III-4 F + II-4 II-2",
        ),
        expected_mode=Mode.MT,
        impossible=frozenset({Mode.XLD, Mode.XLR, Mode.YL}),
        risk_parents=("II-4", "II-2"),
        expected_son_risk=1.0,
        expected_daughter_risk=1.0,
    ),
)


def get_sample(sample_id: str) -> Sample | None:
    return next((sample for sample in SAMPLES if sample.id == sample_id), None)
