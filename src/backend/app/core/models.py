"""Soyağacı veri modelleri.

Bu modeller hem API sözleşmesi hem de motorun girdisidir. Pydantic, alan düzeyindeki
kuralları (boş anahtar, aralık dışı alel frekansı) kendisi reddeder; bireyler arası
ilişki kuralları (döngü, cinsiyet-rol uyumu) `validate.py`'dedir.
"""

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class Sex(StrEnum):
    MALE = "M"
    FEMALE = "F"
    UNKNOWN = "U"


class Phenotype(StrEnum):
    AFFECTED = "affected"
    UNAFFECTED = "unaffected"
    UNKNOWN = "unknown"


class Individual(BaseModel):
    """Soyağacındaki bir birey. Kişisel veri taşımaz; yalnızca etiket (CLAUDE.md §7)."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    key: str = Field(min_length=1, max_length=20, description="Soyağacı içinde benzersiz, ör. II-3")
    label: str | None = Field(default=None, max_length=40, description="Görünen ad")
    sex: Sex
    phenotype: Phenotype = Phenotype.UNKNOWN
    father: str | None = Field(default=None, description="Babanın key değeri")
    mother: str | None = Field(default=None, description="Annenin key değeri")

    @property
    def is_founder(self) -> bool:
        """Ebeveyni kayıtlı olmayan birey; genotip önseli Hardy–Weinberg'den gelir."""
        return self.father is None and self.mother is None


class AnalysisParams(BaseModel):
    model_config = ConfigDict(frozen=True)

    # q = 0.5'in üstü "hastalık aleli" tanımıyla çelişir; 0 ise hiç kimse etkilenemez.
    allele_freq: float = Field(default=0.01, gt=0, le=0.5)
    # Penetrans 0 olsaydı etkilenmiş birey hiçbir modelde açıklanamazdı.
    penetrance: float = Field(default=1.0, gt=0, le=1)


class Pedigree(BaseModel):
    model_config = ConfigDict(frozen=True)

    individuals: list[Individual] = Field(min_length=1)
    params: AnalysisParams = Field(default_factory=AnalysisParams)

    def by_key(self) -> dict[str, Individual]:
        """Anahtardan bireye eşleme. Yinelenen anahtarlarda sonuncusu kazanır;
        bu yüzden önce `validate_structure` çağrılmalıdır."""
        return {person.key: person for person in self.individuals}

    def children_of(self, key: str) -> list[Individual]:
        return [p for p in self.individuals if key in (p.father, p.mother)]
