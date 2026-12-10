"""Altı kalıtım modelinin tanımı.

Motor her modeli aynı dört parçayla görür (docs/02_ARCHITECTURE.md → Genetik motor):

1. Cinsiyete göre **izin verilen genotipler**,
2. Kuruculara Hardy–Weinberg **önseli** (`q` = hastalık alel frekansı),
3. Ebeveyn genotiplerinden çocuğa **aktarım** olasılığı,
4. Genotipten fenotipe **penetrans** (fenokopi = 0).

Genotipler koddaki ASCII kimlikleriyle taşınır (`"Dd"`, `"XDXd"`, `"XDY"`, `"YD"`, `"MD"`);
kullanıcıya gösterirken `display_genotype` kullanılır (`XᴰXᵈ`). `D` hastalık aleli, `d` normal
alel. Bu modül saf Python'dur ve yalnızca sabit tablolar ile küçük fonksiyonlar içerir.
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType

from app.core.models import Phenotype, Sex

Genotype = str
Distribution = dict[Genotype, float]


class Mode(StrEnum):
    AD = "AD"
    AR = "AR"
    XLD = "XLD"
    XLR = "XLR"
    YL = "YL"
    MT = "MT"


DISEASE_ALLELE = "D"
NORMAL_ALLELE = "d"


# --- Yardımcılar ---------------------------------------------------------------------------


def _add(dist: Distribution, genotype: Genotype, prob: float) -> None:
    dist[genotype] = dist.get(genotype, 0.0) + prob


def _mix_halves(first: Distribution, second: Distribution) -> Distribution:
    """İki dağılımın eşit ağırlıklı karışımı (cinsiyeti bilinmeyen birey için)."""
    mixed: Distribution = {}
    for dist in (first, second):
        for genotype, prob in dist.items():
            _add(mixed, genotype, prob / 2)
    return mixed


def _diploid(a: str, b: str) -> str:
    # Alelleri sabit sırada yaz ki "dD" ile "Dd" aynı genotip olsun ("D" < "d" ASCII'de).
    return "".join(sorted(a + b))


def _hardy_weinberg_diploid(q: float) -> tuple[float, float, float]:
    """(DD, Dd, dd) olasılıkları."""
    p = 1 - q
    return q * q, 2 * p * q, p * p


def _haploid_prior(q: float, with_disease: Genotype, without: Genotype) -> Distribution:
    # Tek kopya taşıyan genotipte (erkek X'i, Y, mitokondri) olasılık doğrudan alel frekansıdır.
    return {with_disease: q, without: 1 - q}


# --- Otozomal (AD, AR) --------------------------------------------------------------------

_AUTOSOMAL = ("DD", "Dd", "dd")


def _autosomal_prior(q: float) -> Distribution:
    return dict(zip(_AUTOSOMAL, _hardy_weinberg_diploid(q), strict=True))


def _autosomal_child(father: Genotype, mother: Genotype) -> Distribution:
    # Mendel'in ayrışma yasası: her ebeveyn iki alelinden birini 1/2 olasılıkla verir.
    child: Distribution = {}
    for from_father in father:
        for from_mother in mother:
            _add(child, _diploid(from_father, from_mother), 0.25)
    return child


# --- X'e bağlı (XLD, XLR) -----------------------------------------------------------------

_X_FEMALE = ("XDXD", "XDXd", "XdXd")
_X_MALE = ("XDY", "XdY")


def _x_alleles(genotype: Genotype) -> list[str]:
    """`"XDXd"` → `["D", "d"]`, `"XDY"` → `["D"]`."""
    return [genotype[i + 1] for i, char in enumerate(genotype) if char == "X"]


def _x_female(a: str, b: str) -> Genotype:
    first, second = sorted(a + b)
    return f"X{first}X{second}"


def _x_female_prior(q: float) -> Distribution:
    return dict(zip(_X_FEMALE, _hardy_weinberg_diploid(q), strict=True))


def _x_daughter(father: Genotype, mother: Genotype) -> Distribution:
    # Kız, babanın tek X'ini kesin alır; annenin iki X'inden birini 1/2 olasılıkla.
    (from_father,) = _x_alleles(father)
    child: Distribution = {}
    for from_mother in _x_alleles(mother):
        _add(child, _x_female(from_father, from_mother), 0.5)
    return child


def _x_son(_father: Genotype, mother: Genotype) -> Distribution:
    # Oğul babadan Y alır; X'i yalnızca anneden gelir.
    child: Distribution = {}
    for from_mother in _x_alleles(mother):
        _add(child, f"X{from_mother}Y", 0.5)
    return child


# --- Y'ye bağlı (YL) ----------------------------------------------------------------------

_Y_MALE = ("YD", "Yd")
_NO_Y = "XX"  # Kadında Y kromozomu yok; tek "genotip" budur ve asla etkilenmez.


def _y_son(father: Genotype, _mother: Genotype) -> Distribution:
    # Etkilenmiş baba Y'sini tüm oğullarına verir.
    return {father: 1.0}


def _y_daughter(_father: Genotype, _mother: Genotype) -> Distribution:
    return {_NO_Y: 1.0}


# --- Mitokondriyal (MT) -------------------------------------------------------------------

_MITO = ("MD", "Md")


def _mito_child(_father: Genotype, mother: Genotype) -> Distribution:
    # Mitokondri yalnızca yumurta hücresiyle aktarılır; babanınki çocuğa geçmez.
    return {mother: 1.0}


# --- Model ----------------------------------------------------------------------------------

PriorFn = Callable[[float], Distribution]
TransmitFn = Callable[[Genotype, Genotype], Distribution]


@dataclass(frozen=True)
class InheritanceModel:
    mode: Mode
    name: str
    female_genotypes: tuple[Genotype, ...]
    male_genotypes: tuple[Genotype, ...]
    affected_genotypes: frozenset[Genotype]
    female_prior: PriorFn
    male_prior: PriorFn
    daughter: TransmitFn
    son: TransmitFn

    def genotypes(self, sex: Sex) -> tuple[Genotype, ...]:
        """Bu cinsiyette mümkün genotipler. Cinsiyeti bilinmeyende iki kümenin birleşimi."""
        if sex is Sex.MALE:
            return self.male_genotypes
        if sex is Sex.FEMALE:
            return self.female_genotypes
        return tuple(dict.fromkeys(self.female_genotypes + self.male_genotypes))

    @property
    def carrier_genotypes(self) -> frozenset[Genotype]:
        """Hastalık alelini taşıyıp tanım gereği etkilenmemiş genotipler (AR'de `Dd`)."""
        every = set(self.female_genotypes) | set(self.male_genotypes)
        return frozenset(g for g in every if DISEASE_ALLELE in g) - self.affected_genotypes

    def founder_prior(self, sex: Sex, allele_freq: float) -> Distribution:
        """Kurucu bireyin genotip önseli (Hardy–Weinberg dengesi)."""
        if sex is Sex.MALE:
            return self.male_prior(allele_freq)
        if sex is Sex.FEMALE:
            return self.female_prior(allele_freq)
        return _mix_halves(self.male_prior(allele_freq), self.female_prior(allele_freq))

    def transmission(self, father: Genotype, mother: Genotype, child_sex: Sex) -> Distribution:
        """P(çocuk genotipi | baba, anne). Babanın erkek, annenin kadın genotipi olması gerekir;
        cinsiyeti bilinmeyen ebeveynler için kümeyi role göre daraltmak çağıranın işidir."""
        if father not in self.male_genotypes:
            raise ValueError(f"{self.mode}: {father!r} bir baba genotipi değil")
        if mother not in self.female_genotypes:
            raise ValueError(f"{self.mode}: {mother!r} bir anne genotipi değil")
        if child_sex is Sex.MALE:
            return self.son(father, mother)
        if child_sex is Sex.FEMALE:
            return self.daughter(father, mother)
        return _mix_halves(self.son(father, mother), self.daughter(father, mother))

    def phenotype_likelihood(
        self, genotype: Genotype, phenotype: Phenotype, penetrance: float
    ) -> float:
        """P(fenotip | genotip). Fenokopi yok: etkilenme yalnızca hastalık genotipinden gelir."""
        if phenotype is Phenotype.UNKNOWN:
            return 1.0
        p_affected = penetrance if genotype in self.affected_genotypes else 0.0
        return p_affected if phenotype is Phenotype.AFFECTED else 1.0 - p_affected


def _autosomal(mode: Mode, name: str, affected: set[Genotype]) -> InheritanceModel:
    return InheritanceModel(
        mode=mode,
        name=name,
        female_genotypes=_AUTOSOMAL,
        male_genotypes=_AUTOSOMAL,
        affected_genotypes=frozenset(affected),
        female_prior=_autosomal_prior,
        male_prior=_autosomal_prior,
        daughter=_autosomal_child,
        son=_autosomal_child,
    )


def _x_linked(mode: Mode, name: str, affected: set[Genotype]) -> InheritanceModel:
    return InheritanceModel(
        mode=mode,
        name=name,
        female_genotypes=_X_FEMALE,
        male_genotypes=_X_MALE,
        affected_genotypes=frozenset(affected),
        female_prior=_x_female_prior,
        male_prior=lambda q: _haploid_prior(q, "XDY", "XdY"),
        daughter=_x_daughter,
        son=_x_son,
    )


MODES: Mapping[Mode, InheritanceModel] = MappingProxyType(
    {
        # Tek D yeter: heterozigot da etkilenir.
        Mode.AD: _autosomal(Mode.AD, "Otozomal dominant", {"DD", "Dd"}),
        # İki kopya gerekir: Dd taşıyıcıdır.
        Mode.AR: _autosomal(Mode.AR, "Otozomal resesif", {"DD"}),
        Mode.XLD: _x_linked(Mode.XLD, "X'e bağlı dominant", {"XDXD", "XDXd", "XDY"}),
        # Erkeğin tek X'i olduğu için tek kopya yeter; kadında iki kopya gerekir.
        Mode.XLR: _x_linked(Mode.XLR, "X'e bağlı resesif", {"XDXD", "XDY"}),
        Mode.YL: InheritanceModel(
            mode=Mode.YL,
            name="Y'ye bağlı",
            female_genotypes=(_NO_Y,),
            male_genotypes=_Y_MALE,
            affected_genotypes=frozenset({"YD"}),
            female_prior=lambda _q: {_NO_Y: 1.0},
            male_prior=lambda q: _haploid_prior(q, "YD", "Yd"),
            daughter=_y_daughter,
            son=_y_son,
        ),
        Mode.MT: InheritanceModel(
            mode=Mode.MT,
            name="Mitokondriyal",
            female_genotypes=_MITO,
            male_genotypes=_MITO,
            affected_genotypes=frozenset({"MD"}),
            female_prior=lambda q: _haploid_prior(q, "MD", "Md"),
            male_prior=lambda q: _haploid_prior(q, "MD", "Md"),
            daughter=_mito_child,
            son=_mito_child,
        ),
    }
)

_SUPERSCRIPT = str.maketrans({DISEASE_ALLELE: "ᴰ", NORMAL_ALLELE: "ᵈ"})


def display_genotype(genotype: Genotype) -> str:
    """Kullanıcıya gösterilecek yazım: `"XDXd"` → `"XᴰXᵈ"`, `"Dd"` olduğu gibi kalır."""
    if genotype[0] in "XYM":
        return genotype.translate(_SUPERSCRIPT)
    return genotype
