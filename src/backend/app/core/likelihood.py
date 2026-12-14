"""Aşama 2 — daraltılmış uzayda tam sayım (ADR-01).

    P(G, F | model) = Π_kurucu P(g_i | q)                       # Hardy–Weinberg önseli
                    × Π_kurucu-olmayan P(g_c | g_baba, g_anne)  # Mendel aktarımı
                    × Π_herkes P(f_i | g_i)                     # penetrans

Bu toplam, `constraints.propagate`'in daralttığı kümeler üzerinde bütün genotip
atamaları gezilerek alınır. Sayımı küçük tutan üç şey vardır:

1. **Kısıt yayılımı** kümeleri çoğu bireyde 1–2 genotipe indirir.
2. **Bilinmeyen yaprakların budanması.** Fenotipi bilinmeyen ve fenotipi bilinen
   torunu olmayan birey toplama 1 katar; hesaba hiç girmez.
3. **Ortak alt toplamların önbelleği.** Bireyler "ebeveynler önce" sırasıyla atanır; bir
   noktadan sonraki toplam yalnızca henüz atanmamış çocuğu olan bireylerin genotipine
   bağlıdır. Aynı sınır durumuna ikinci kez gelindiğinde alt toplam yeniden sayılmaz.
   Bu yine tam sayımdır; yalnızca aynı toplamı iki kez hesaplamaz.

Yine de gezilen durum sayısı `max_states`'i aşarsa `TooComplexError` fırlatılır; çağıran
bunu modelin `too_complex` sonucuna çevirir. Sistem asla askıda kalmaz.
"""

from collections.abc import Collection, Mapping
from dataclasses import dataclass
from functools import lru_cache

from app.core.models import Pedigree, Phenotype
from app.core.modes import Distribution, Genotype, InheritanceModel

DEFAULT_MAX_STATES = 200_000


class TooComplexError(Exception):
    def __init__(self, max_states: int) -> None:
        self.max_states = max_states
        super().__init__(f"Sayım {max_states} durumu aştı")


@dataclass(frozen=True)
class LikelihoodResult:
    # P(F | model): gözlenen fenotiplerin bu model altındaki olasılığı. Modeller arasında
    # karşılaştırılabilir; Bayes sonsalı bundan hesaplanır.
    likelihood: float
    # İstenen bireyler için P(genotip | F, model). Olabilirlik 0 ise boştur.
    marginals: Mapping[str, Distribution]
    states: int


def compute(
    pedigree: Pedigree,
    model: InheritanceModel,
    domains: Mapping[str, tuple[Genotype, ...]],
    *,
    targets: Collection[str] = (),
    max_states: int = DEFAULT_MAX_STATES,
) -> LikelihoodResult:
    """Olabilirliği ve `targets` bireylerinin genotip marjinallerini hesaplar.

    `domains` mutlaka `constraints.propagate`'ten gelmelidir (CLAUDE.md §3.3).
    """
    enumerator = _Enumerator(pedigree, model, domains, frozenset(targets), max_states)
    total = enumerator.total({})
    marginals: dict[str, Distribution] = {}
    if total > 0:
        for key in targets:
            # Marjinal = bireyi tek bir genotipe sabitleyip alınan toplamın payı.
            weights = {g: enumerator.total({key: g}) for g in domains[key]}
            marginals[key] = {g: w / total for g, w in weights.items() if w > 0}
    return LikelihoodResult(total, marginals, enumerator.states)


def joint_distribution(
    pedigree: Pedigree,
    model: InheritanceModel,
    domains: Mapping[str, tuple[Genotype, ...]],
    pair: tuple[str, str],
    *,
    max_states: int = DEFAULT_MAX_STATES,
) -> dict[tuple[Genotype, Genotype], float]:
    """İki bireyin ortak genotip sonsalı P(g_a, g_b | F, model).

    İki marjinalin çarpımı yetmez: ortak bir çocuğun fenotipi ebeveyn genotiplerini
    birbirine bağlar (ör. AD'de etkilenmiş çocuğun D'si ebeveynlerden yalnızca birinden
    gelmiş olabilir). Olabilirlik 0 ise boş sözlük döner.
    """
    first, second = pair
    enumerator = _Enumerator(pedigree, model, domains, frozenset(pair), max_states)
    total = enumerator.total({})
    if total == 0:
        return {}
    joint: dict[tuple[Genotype, Genotype], float] = {}
    for a in domains[first]:
        for b in domains[second]:
            weight = enumerator.total({first: a, second: b})
            if weight > 0:
                joint[(a, b)] = weight / total
    return joint


class _Enumerator:
    def __init__(
        self,
        pedigree: Pedigree,
        model: InheritanceModel,
        domains: Mapping[str, tuple[Genotype, ...]],
        keep: frozenset[str],
        max_states: int,
    ) -> None:
        self.model = model
        self.domains = domains
        self.max_states = max_states
        self.states = 0
        self.allele_freq = pedigree.params.allele_freq
        self.penetrance = pedigree.params.penetrance

        people = pedigree.by_key()
        kept = _relevant(pedigree, keep)
        self.order = [people[key] for key in _parents_first(pedigree, kept)]
        position = {person.key: i for i, person in enumerate(self.order)}
        self.parents = [
            (position[p.father], position[p.mother]) if p.father and p.mother else None
            for p in self.order
        ]
        self.frontier = _frontiers(self.parents)
        self.transmission = lru_cache(maxsize=None)(model.transmission)

    def total(self, fixed: Mapping[str, Genotype]) -> float:
        """Bütün atamalar üzerinden ağırlık toplamı; `fixed` bireyleri tek genotipe sabitler."""
        options = [self._options(person.key, fixed) for person in self.order]
        memo: dict[tuple[int, tuple[Genotype, ...]], float] = {}
        assigned: list[Genotype] = [""] * len(self.order)

        def walk(i: int) -> float:
            if i == len(self.order):
                return 1.0
            key = (i, tuple(assigned[j] for j in self.frontier[i]))
            cached = memo.get(key)
            if cached is not None:
                return cached
            self.states += 1
            if self.states > self.max_states:
                raise TooComplexError(self.max_states)
            subtotal = 0.0
            for genotype, weight in self._weights(i, options[i], assigned):
                assigned[i] = genotype
                subtotal += weight * walk(i + 1)
            memo[key] = subtotal
            return subtotal

        return walk(0)

    def _options(self, key: str, fixed: Mapping[str, Genotype]) -> tuple[Genotype, ...]:
        if key in fixed:
            return (fixed[key],) if fixed[key] in self.domains[key] else ()
        return self.domains[key]

    def _weights(
        self, i: int, options: tuple[Genotype, ...], assigned: list[Genotype]
    ) -> list[tuple[Genotype, float]]:
        person = self.order[i]
        parents = self.parents[i]
        if parents is None:
            source = self.model.founder_prior(person.sex, self.allele_freq)
        else:
            father, mother = parents
            source = self.transmission(assigned[father], assigned[mother], person.sex)
        weights = []
        for genotype in options:
            weight = source.get(genotype, 0.0) * self.model.phenotype_likelihood(
                genotype, person.phenotype, self.penetrance
            )
            if weight > 0:
                weights.append((genotype, weight))
        return weights


# --- Sıralama ve budama ----------------------------------------------------------------------


def _relevant(pedigree: Pedigree, keep: frozenset[str]) -> set[str]:
    """Bilinmeyen yaprakları tekrar tekrar budar.

    Fenotipi bilinmeyen, çocuğu kalmamış ve marjinali istenmeyen bir birey, genotipleri
    üzerinden toplandığında tam 1 katar (aktarım olasılıkları toplamı 1'dir).
    """
    remaining = {person.key for person in pedigree.individuals}
    people = pedigree.by_key()
    children: dict[str, set[str]] = {key: set() for key in remaining}
    for person in pedigree.individuals:
        for parent in (person.father, person.mother):
            if parent is not None:
                children[parent].add(person.key)

    changed = True
    while changed:
        changed = False
        for key in list(remaining):
            person = people[key]
            if (
                person.phenotype is Phenotype.UNKNOWN
                and key not in keep
                and not children[key] & remaining
            ):
                remaining.discard(key)
                changed = True
    return remaining


def _parents_first(pedigree: Pedigree, kept: set[str]) -> list[str]:
    """Her bireyi ebeveynlerinden hemen sonra yerleştiren sıra.

    Dışarıdan evlenen bir kurucu, en başta değil, ilk çocuğundan hemen önce atanır;
    böylece önbellek anahtarı olan sınır kısa kalır.
    """
    people = pedigree.by_key()
    depth: dict[str, int] = {}

    def generation(key: str) -> int:
        if key not in depth:
            person = people[key]
            parents = [p for p in (person.father, person.mother) if p is not None]
            depth[key] = 1 + max(map(generation, parents)) if parents else 0
        return depth[key]

    order: list[str] = []
    placed: set[str] = set()

    def place(key: str) -> None:
        if key in placed:
            return
        person = people[key]
        for parent in (person.father, person.mother):
            if parent is not None:
                place(parent)
        placed.add(key)
        order.append(key)

    has_kept_child = {
        parent
        for key in kept
        for parent in (people[key].father, people[key].mother)
        if parent is not None
    }
    index = {person.key: i for i, person in enumerate(pedigree.individuals)}
    for key in sorted(kept, key=lambda k: (generation(k), index[k])):
        # Çocuklu kurucuyu burada atamak, hepsini sıranın başına yığar ve sınırı kurucu
        # sayısı kadar uzatır; onu ilk çocuğu `place` ile çekecek.
        if generation(key) == 0 and key in has_kept_child:
            continue
        place(key)
    return order


def _frontiers(parents: list[tuple[int, int] | None]) -> list[tuple[int, ...]]:
    """`frontier[i]`: i'den önce atanmış ve i veya sonrasında çocuğu olan bireyler."""
    last_child = [-1] * len(parents)
    for child, pair in enumerate(parents):
        if pair is not None:
            for parent in pair:
                last_child[parent] = max(last_child[parent], child)
    return [tuple(j for j in range(i) if last_child[j] >= i) for i in range(len(parents))]
