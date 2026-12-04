"""Aşama 1 — kısıt yayılımı (ADR-01).

Her bireye fenotipiyle uyumlu genotiplerin kümesi atanır; ardından her çekirdek aile
`(baba, anne, çocuk)` üçlü bir kısıt olarak ele alınır ve AC-3 tarzı bir döngüyle
kümelerden desteği olmayan genotipler silinir. Bir küme boşalırsa model bu soyağacını
açıklayamaz; sonuç, hangi bireyde hangi kuralın kırıldığını söyleyen Türkçe gerekçelerle
döner (ADR-05: tutarsızlık bir istisna değil, sonuçtur).

Gerekçe üretimi iki katmanlıdır:

1. **Doğrudan ihlaller.** Yayılımdan önce her aile yalnızca kendi fenotiplerine bakılarak
   denetlenir. Çelişki tek bir ailede görülebiliyorsa (ör. AD'de etkilenmemiş iki
   ebeveynin etkilenmiş çocuğu) ders kitabı cümlesiyle anlatılır. Bu tür ihlallerin
   hepsi toplanır ki öğrenci hepsini birden görsün.
2. **Dolaylı ihlaller.** Çelişki ancak kümeler başka ailelerden daralınca ortaya
   çıkıyorsa, çelişen aile ve o andaki olası genotip kümeleriyle anlatılır.

Girdi soyağacının yapısal olarak geçerli olduğu varsayılır (`validate.ensure_valid`).
"""

from collections import deque
from collections.abc import Mapping
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict

from app.core.models import Individual, Pedigree, Phenotype, Sex
from app.core.modes import Genotype, InheritanceModel, Mode, display_genotype

Domains = dict[str, tuple[Genotype, ...]]


class Violation(BaseModel):
    """Bir kalıtım modelini imkânsız kılan tek bir gerekçe."""

    model_config = ConfigDict(frozen=True)

    # Gerekçenin merkezindeki birey; çelişki tek bir bireye bağlanamıyorsa None.
    individual: str | None
    related: list[str]
    rule: str
    message: str


@dataclass(frozen=True)
class ConstraintResult:
    consistent: bool
    # Tutarlıysa her bireyin daraltılmış genotip kümesi; Aşama 2 yalnızca bu uzayda sayar.
    domains: Mapping[str, tuple[Genotype, ...]]
    violations: tuple[Violation, ...]


@dataclass(frozen=True)
class Trio:
    father: str
    mother: str
    child: str
    child_sex: Sex

    @property
    def members(self) -> tuple[str, str, str]:
        return self.father, self.mother, self.child


# --- Doğrudan ihlallerin ders kitabı cümleleri ---------------------------------------------
#
# Anahtar: (model, çocuk etkilenmiş mi, çocuğun cinsiyeti; None = her cinsiyet).
# Değer: (kural kodu, ilgili ebeveyn rolleri, cümle şablonu).
# Bu çelişkiler yalnızca tam penetransta ortaya çıkar; penetrans < 1 iken etkilenmemiş
# görünen bir birey de hastalık genotipini taşıyabilir.

_F, _M = "father", "mother"
_BOTH = (_F, _M)

_DIRECT_RULES: dict[tuple[Mode, bool, Sex | None], tuple[str, tuple[str, ...], str]] = {
    (Mode.AD, True, None): (
        "affected_child_needs_affected_parent",
        _BOTH,
        "{child} etkilenmiş, ancak ebeveynleri {father} ve {mother} etkilenmemiş. Tam "
        "penetransla etkilenmemiş bir ebeveyn D aleli taşıyamaz.",
    ),
    (Mode.AR, False, None): (
        "affected_parents_need_affected_children",
        _BOTH,
        "{child} etkilenmemiş, ancak ebeveynleri {father} ve {mother} etkilenmiş. Otozomal "
        "resesif kalıtımda etkilenmiş iki ebeveynin (DD × DD) bütün çocukları DD'dir.",
    ),
    (Mode.XLD, True, Sex.MALE): (
        "affected_son_needs_affected_mother",
        (_M,),
        "{child} etkilenmiş bir erkek, ancak annesi {mother} etkilenmemiş. Oğul X "
        "kromozomunu yalnızca annesinden alır; tam penetransla etkilenmemiş anne Xᴰ taşıyamaz.",
    ),
    (Mode.XLD, True, None): (
        "affected_child_needs_affected_parent",
        _BOTH,
        "{child} etkilenmiş, ancak ebeveynleri {father} ve {mother} etkilenmemiş. X'e bağlı "
        "dominant kalıtımda Xᴰ ancak etkilenmiş bir ebeveynden gelebilir.",
    ),
    (Mode.XLD, False, Sex.FEMALE): (
        "affected_father_needs_affected_daughters",
        (_F,),
        "{child} etkilenmemiş bir kız, ancak babası {father} etkilenmiş. Baba tek X'ini (Xᴰ) "
        "bütün kızlarına verir; bu yüzden kızlarının hepsi etkilenmiş olmalı.",
    ),
    (Mode.XLR, False, Sex.MALE): (
        "affected_mother_needs_affected_sons",
        (_M,),
        "{child} etkilenmemiş bir erkek, ancak annesi {mother} etkilenmiş. X'e bağlı resesif "
        "kalıtımda etkilenmiş anne XᴰXᴰ'dir ve her oğluna Xᴰ verir.",
    ),
    (Mode.XLR, True, Sex.FEMALE): (
        "affected_daughter_needs_affected_father",
        (_F,),
        "{child} etkilenmiş bir kız, ancak babası {father} etkilenmemiş. Etkilenmiş kızın iki "
        "Xᴰ'si olmalı; birini babasından alır ve tek X'i Xᴰ olan baba da etkilenmiş olurdu.",
    ),
    (Mode.XLR, False, None): (
        "affected_parents_need_affected_children",
        _BOTH,
        "{child} etkilenmemiş, ancak ebeveynleri {father} ve {mother} etkilenmiş. X'e bağlı "
        "resesif kalıtımda etkilenmiş anne (XᴰXᴰ) ile etkilenmiş babanın (XᴰY) bütün "
        "çocukları etkilenmiş olur.",
    ),
    (Mode.YL, True, None): (
        "affected_son_needs_affected_father",
        (_F,),
        "{child} etkilenmiş, ancak babası {father} etkilenmemiş. Y'ye bağlı kalıtımda Y "
        "kromozomu yalnızca babadan oğula geçer.",
    ),
    (Mode.YL, False, Sex.MALE): (
        "affected_father_needs_affected_sons",
        (_F,),
        "{child} etkilenmemiş bir erkek, ancak babası {father} etkilenmiş. Baba Y kromozomunu "
        "bütün oğullarına verir.",
    ),
    (Mode.MT, True, None): (
        "affected_child_needs_affected_mother",
        (_M,),
        "{child} etkilenmiş, ancak annesi {mother} etkilenmemiş. Mitokondri yalnızca anneden "
        "çocuğa geçer.",
    ),
    (Mode.MT, False, None): (
        "affected_mother_needs_affected_children",
        (_M,),
        "{child} etkilenmemiş, ancak annesi {mother} etkilenmiş. Anne mitokondrisini bütün "
        "çocuklarına verir.",
    ),
}


# --- Ana giriş -------------------------------------------------------------------------------


def propagate(pedigree: Pedigree, model: InheritanceModel) -> ConstraintResult:
    """Genotip kümelerini sabit noktaya kadar daraltır; boşalan küme gerekçesiyle döner."""
    people = pedigree.by_key()
    domains = _initial_domains(pedigree, model)
    trios = _trios(pedigree)

    violations = [_phenotype_violation(p) for p in pedigree.individuals if not domains[p.key]]
    violations += [
        violation
        for trio in trios
        if all(domains[key] for key in trio.members)
        and not _supported(model, trio, domains)[2]
        and (violation := _direct_violation(model, trio, people)) is not None
    ]
    if violations:
        return ConstraintResult(False, domains, tuple(violations))

    conflict = _arc_consistency(model, trios, domains)
    if conflict is not None:
        return ConstraintResult(False, domains, (conflict,))
    return ConstraintResult(True, domains, ())


# --- Kümeler ve kısıtlar ---------------------------------------------------------------------


def _initial_domains(pedigree: Pedigree, model: InheritanceModel) -> Domains:
    """Her bireye fenotipini üretebilen genotipler (P(fenotip | genotip) > 0)."""
    penetrance = pedigree.params.penetrance
    return {
        person.key: tuple(
            g
            for g in model.genotypes(person.sex)
            if model.phenotype_likelihood(g, person.phenotype, penetrance) > 0
        )
        for person in pedigree.individuals
    }


def _trios(pedigree: Pedigree) -> list[Trio]:
    return [
        Trio(person.father, person.mother, person.key, person.sex)
        for person in pedigree.individuals
        if person.father is not None and person.mother is not None
    ]


def _supported(
    model: InheritanceModel, trio: Trio, domains: Domains
) -> tuple[set[Genotype], set[Genotype], set[Genotype]]:
    """Ailede en az bir geçerli (baba, anne, çocuk) üçlüsünde yer alan genotipler."""
    fathers: set[Genotype] = set()
    mothers: set[Genotype] = set()
    children: set[Genotype] = set()
    for father in domains[trio.father]:
        for mother in domains[trio.mother]:
            produced = model.transmission(father, mother, trio.child_sex)
            for child in domains[trio.child]:
                if produced.get(child, 0.0) > 0:
                    fathers.add(father)
                    mothers.add(mother)
                    children.add(child)
    return fathers, mothers, children


def _arc_consistency(
    model: InheritanceModel, trios: list[Trio], domains: Domains
) -> Violation | None:
    """AC-3: değişen her kümenin ailelerini yeniden kuyruğa alır. `domains` yerinde daralır."""
    trios_of: dict[str, list[Trio]] = {key: [] for key in domains}
    for trio in trios:
        for key in trio.members:
            trios_of[key].append(trio)

    queue = deque(trios)
    queued = set(trios)
    while queue:
        trio = queue.popleft()
        queued.discard(trio)
        supported = _supported(model, trio, domains)
        if not supported[2]:
            # Destek simetriktir: çocuk kümesi boşsa geçerli hiçbir üçlü yoktur.
            return _indirect_violation(trio, domains)
        for key, keep in zip(trio.members, supported, strict=True):
            if len(keep) == len(domains[key]):
                continue
            domains[key] = tuple(g for g in domains[key] if g in keep)
            for other in trios_of[key]:
                if other != trio and other not in queued:
                    queue.append(other)
                    queued.add(other)
    return None


# --- Gerekçeler ------------------------------------------------------------------------------


def _phenotype_violation(person: Individual) -> Violation:
    # Altı modelden yalnızca YL'de bir cinsiyetin etkilenmiş genotipi yoktur.
    return Violation(
        individual=person.key,
        related=[],
        rule="female_cannot_be_affected",
        message=(
            f"{person.key} kadın ve etkilenmiş. Kadında Y kromozomu bulunmadığı için Y'ye "
            "bağlı bir özellik kadında görülemez."
        ),
    )


def _direct_violation(
    model: InheritanceModel, trio: Trio, people: Mapping[str, Individual]
) -> Violation | None:
    affected = people[trio.child].phenotype is Phenotype.AFFECTED
    rule = _DIRECT_RULES.get((model.mode, affected, trio.child_sex)) or _DIRECT_RULES.get(
        (model.mode, affected, None)
    )
    if rule is None:
        return None
    code, roles, template = rule
    related = [trio.father if role == _F else trio.mother for role in roles]
    return Violation(
        individual=trio.child,
        related=related,
        rule=code,
        message=template.format(child=trio.child, father=trio.father, mother=trio.mother),
    )


def _indirect_violation(trio: Trio, domains: Domains) -> Violation:
    def shown(key: str) -> str:
        return ", ".join(display_genotype(g) for g in domains[key])

    return Violation(
        individual=trio.child,
        related=[trio.father, trio.mother],
        rule="no_compatible_genotype",
        message=(
            f"{trio.child} için bu modelde kalan olası genotipler ({shown(trio.child)}), "
            f"ebeveynleri {trio.father} ({shown(trio.father)}) ve {trio.mother} "
            f"({shown(trio.mother)}) tarafından üretilemiyor. Bu daraltmalar soyağacındaki "
            "diğer bireylerin fenotiplerinden geliyor."
        ),
    )
