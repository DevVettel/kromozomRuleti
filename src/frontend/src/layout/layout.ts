// Soyağacı yerleşim algoritması (ADR-04). Saf fonksiyon: React'e ve DOM'a bağımlı değil.
//
// 1. Kuşak ataması: ebeveyni olan birey ebeveynlerinin en derin kuşağının bir altındadır
//    (kuruculardan en uzun yol). Aileye dışarıdan katılan kurucu eş, çocuklarının bir üstüne
//    (çocuğu yoksa eşinin kuşağına) çekilir.
// 2. Sıralama: her kuşakta kardeşler ebeveyn çiftinin ortasına göre soldan sağa dizilir,
//    dışarıdan gelen eş kendi eşinin hemen sağına konur.
// 3. Koordinat: kardeş grubunun ortası ebeveynlerin ortasının altına hizalanır; çakışma varsa
//    grup sağa kaydırılır.

import type { Individual, Pedigree, Union } from "../pedigree/types";
import { toRoman } from "./roman";

export const NODE_SPACING = 80;
export const GENERATION_SPACING = 110;
export const MARGIN = 60;

export interface LayoutNode {
  readonly id: string;
  /** 0 tabanlı kuşak (çizimde Romen rakamıyla 1 tabanlı gösterilir). */
  readonly generation: number;
  readonly x: number;
  readonly y: number;
  /** Kuşak ve soldan sıra, ör. "II-3". */
  readonly positionLabel: string;
}

export interface CoupleLink {
  /** Soldaki eş. */
  readonly left: string;
  /** Sağdaki eş. */
  readonly right: string;
}

export interface FamilyLink {
  /** Bir ya da iki ebeveyn (editör ikisini birlikte zorunlu kılar). */
  readonly parents: readonly string[];
  /** Soldan sağa sıralı çocuklar. */
  readonly children: readonly string[];
}

export interface PedigreeLayout {
  readonly nodes: ReadonlyMap<string, LayoutNode>;
  readonly couples: readonly CoupleLink[];
  readonly families: readonly FamilyLink[];
  readonly generationCount: number;
  readonly width: number;
  readonly height: number;
}

export class PedigreeCycleError extends Error {
  constructor() {
    super("Soyağacında döngü var: bir birey kendi kendisinin atası olamaz.");
    this.name = "PedigreeCycleError";
  }
}

function parentsOf(individual: Individual, ids: ReadonlySet<string>): string[] {
  return [individual.father, individual.mother].filter(
    (p): p is string => p !== null && ids.has(p),
  );
}

/** Açık eş kayıtları ile çocuklardan çıkan ebeveyn çiftlerini tekrarsız birleştirir. */
export function collectUnions(pedigree: Pedigree): Union[] {
  const ids = new Set(pedigree.individuals.map((i) => i.id));
  const seen = new Set<string>();
  const result: Union[] = [];
  const add = (a: string, b: string): void => {
    if (a === b || !ids.has(a) || !ids.has(b)) return;
    const key = a < b ? `${a}|${b}` : `${b}|${a}`;
    if (seen.has(key)) return;
    seen.add(key);
    result.push([a, b]);
  };
  for (const [a, b] of pedigree.unions) add(a, b);
  for (const ind of pedigree.individuals) {
    if (ind.father !== null && ind.mother !== null) add(ind.father, ind.mother);
  }
  return result;
}

function buildPartnerMap(unions: readonly Union[]): Map<string, string[]> {
  const partners = new Map<string, string[]>();
  const push = (from: string, to: string): void => {
    const list = partners.get(from) ?? [];
    list.push(to);
    partners.set(from, list);
  };
  for (const [a, b] of unions) {
    push(a, b);
    push(b, a);
  }
  return partners;
}

/** Her bireyin 0 tabanlı kuşağını döndürür; döngüde `PedigreeCycleError` fırlatır. */
export function assignGenerations(pedigree: Pedigree): Map<string, number> {
  const individuals = pedigree.individuals;
  const ids = new Set(individuals.map((i) => i.id));
  const partners = buildPartnerMap(collectUnions(pedigree));
  const generation = new Map<string, number>(individuals.map((i) => [i.id, 0]));
  const genOf = (id: string): number => generation.get(id) ?? 0;
  const limit = individuals.length;

  const childrenOf = new Map<string, string[]>();
  for (const ind of individuals) {
    for (const p of parentsOf(ind, ids)) {
      childrenOf.set(p, [...(childrenOf.get(p) ?? []), ind.id]);
    }
  }
  const isFounder = (id: string): boolean => {
    const ind = individuals.find((i) => i.id === id);
    return ind !== undefined && parentsOf(ind, ids).length === 0;
  };
  const descendantsOf = (id: string): Set<string> => {
    const seen = new Set<string>();
    const stack = [...(childrenOf.get(id) ?? [])];
    while (stack.length > 0) {
      const next = stack.pop();
      if (next === undefined || seen.has(next)) continue;
      seen.add(next);
      stack.push(...(childrenOf.get(next) ?? []));
    }
    return seen;
  };

  // Kurucunun kuşağını belirleyen "kan bağı olan" eşler: ebeveyni olan ve kurucunun kendi
  // torunu olmayan eşler. Torun hariç tutulur; yoksa hem anne hem büyükanne olan biri
  // kendi torununun kuşağına çekilip sahte bir döngü oluştururdu.
  const anchorPartners = new Map<string, string[]>();
  for (const ind of individuals) {
    if (parentsOf(ind, ids).length > 0) continue;
    const descendants = descendantsOf(ind.id);
    anchorPartners.set(
      ind.id,
      (partners.get(ind.id) ?? []).filter((p) => !isFounder(p) && !descendants.has(p)),
    );
  }

  // Sabit nokta: değerler yalnızca artar. Döngü yoksa hiçbir kuşak birey sayısını aşamaz.
  //  - Ebeveyni olan birey: ebeveynlerinin en derininin bir altı (kuruculardan en uzun yol).
  //  - Dışarıdan gelen kurucu eş: kan bağı olan eşinin kuşağı; yoksa en üstteki çocuğunun
  //    bir üstü; çocuğu da yoksa eşinin kuşağı.
  let changed = true;
  while (changed) {
    changed = false;
    for (const ind of individuals) {
      const parents = parentsOf(ind, ids);
      let candidate: number;
      if (parents.length > 0) {
        candidate = 1 + Math.max(...parents.map(genOf));
      } else {
        const anchors = anchorPartners.get(ind.id) ?? [];
        const children = childrenOf.get(ind.id);
        if (anchors.length > 0) candidate = Math.max(...anchors.map(genOf));
        else if (children) candidate = Math.min(...children.map(genOf)) - 1;
        else candidate = Math.max(0, ...(partners.get(ind.id) ?? []).map(genOf));
      }
      if (candidate > genOf(ind.id)) {
        if (candidate > limit) throw new PedigreeCycleError();
        generation.set(ind.id, candidate);
        changed = true;
      }
    }
  }
  return generation;
}

interface Block {
  readonly members: string[];
  /** Ebeveynlerin altına hizalanacak kardeşler (dışarıdan gelen eşler hariç). */
  readonly anchors: string[];
  /** Kardeşlerin ortasının gelmesi istenen x; `null` ise bir öncekinin sağına konur. */
  readonly desiredCenter: number | null;
}

export function layoutPedigree(pedigree: Pedigree): PedigreeLayout {
  const individuals = pedigree.individuals;
  if (individuals.length === 0) {
    return {
      nodes: new Map(),
      couples: [],
      families: [],
      generationCount: 0,
      width: 2 * MARGIN,
      height: 2 * MARGIN,
    };
  }

  const ids = new Set(individuals.map((i) => i.id));
  const unions = collectUnions(pedigree);
  const partners = buildPartnerMap(unions);
  const generation = assignGenerations(pedigree);
  const genOf = (id: string): number => generation.get(id) ?? 0;
  const hasParents = (ind: Individual): boolean => parentsOf(ind, ids).length > 0;
  const byId = new Map(individuals.map((i) => [i.id, i]));
  const maxGeneration = Math.max(...generation.values());

  const x = new Map<string, number>();
  const emitted = new Set<string>();

  for (let g = 0; g <= maxGeneration; g++) {
    const row = individuals.filter((i) => genOf(i.id) === g);
    const blocks: Block[] = [];

    // Bir bireyi ve aynı kuşaktaki, ebeveynsiz (dışarıdan gelen) eşlerini zincir halinde ekler.
    const emitWithPartners = (start: string, members: string[]): void => {
      const queue = [start];
      while (queue.length > 0) {
        const id = queue.shift();
        if (id === undefined || emitted.has(id)) continue;
        emitted.add(id);
        members.push(id);
        for (const p of partners.get(id) ?? []) {
          const partner = byId.get(p);
          if (partner && !emitted.has(p) && genOf(p) === g && !hasParents(partner)) {
            queue.push(p);
          }
        }
      }
    };

    // Kardeş grupları: aynı ebeveyn çiftinin çocukları, ebeveyn ortasına göre sıralı.
    const families = new Map<string, { parents: string[]; children: Individual[] }>();
    for (const ind of row) {
      const parents = parentsOf(ind, ids);
      if (parents.length === 0) continue;
      const key = parents.join("|");
      const family = families.get(key) ?? { parents, children: [] };
      family.children.push(ind);
      families.set(key, family);
    }
    const midpoint = (parents: readonly string[]): number =>
      parents.reduce((sum, p) => sum + (x.get(p) ?? 0), 0) / parents.length;
    const sortedFamilies = [...families.values()].sort(
      (a, b) => midpoint(a.parents) - midpoint(b.parents),
    );

    for (const family of sortedFamilies) {
      const members: string[] = [];
      const anchors: string[] = [];
      for (const child of family.children) {
        if (emitted.has(child.id)) continue;
        anchors.push(child.id);
        emitWithPartners(child.id, members);
      }
      if (members.length > 0) {
        blocks.push({ members, anchors, desiredCenter: midpoint(family.parents) });
      }
    }

    // Kalanlar (kurucular): girdi sırasıyla, eşleriyle birlikte.
    for (const ind of row) {
      if (emitted.has(ind.id)) continue;
      const members: string[] = [];
      emitWithPartners(ind.id, members);
      blocks.push({ members, anchors: members, desiredCenter: null });
    }

    let cursor: number | null = null;
    for (const block of blocks) {
      const anchorOffsets = block.anchors.map((a) => block.members.indexOf(a) * NODE_SPACING);
      const anchorCenter = anchorOffsets.reduce((s, v) => s + v, 0) / anchorOffsets.length;
      let start: number =
        block.desiredCenter !== null
          ? block.desiredCenter - anchorCenter
          : cursor === null
            ? 0
            : cursor + NODE_SPACING;
      if (cursor !== null) start = Math.max(start, cursor + NODE_SPACING);
      block.members.forEach((id, index) => x.set(id, start + index * NODE_SPACING));
      cursor = start + (block.members.length - 1) * NODE_SPACING;
    }
  }

  // Tüm çizimi kenar boşluğuna kaydır ve kuşak içi sıra etiketlerini ver.
  const minX = Math.min(...x.values());
  const shift = MARGIN - minX;
  const nodes = new Map<string, LayoutNode>();
  for (let g = 0; g <= maxGeneration; g++) {
    const rowIds = individuals
      .filter((i) => genOf(i.id) === g)
      .map((i) => i.id)
      .sort((a, b) => (x.get(a) ?? 0) - (x.get(b) ?? 0));
    rowIds.forEach((id, index) => {
      nodes.set(id, {
        id,
        generation: g,
        x: (x.get(id) ?? 0) + shift,
        y: MARGIN + g * GENERATION_SPACING,
        positionLabel: `${toRoman(g + 1)}-${index + 1}`,
      });
    });
  }

  const xOf = (id: string): number => nodes.get(id)?.x ?? 0;
  const couples: CoupleLink[] = unions.map(([a, b]) =>
    xOf(a) <= xOf(b) ? { left: a, right: b } : { left: b, right: a },
  );

  const familyMap = new Map<string, { parents: string[]; children: string[] }>();
  for (const ind of individuals) {
    const parents = parentsOf(ind, ids);
    if (parents.length === 0) continue;
    const key = parents.join("|");
    const family = familyMap.get(key) ?? { parents, children: [] };
    family.children.push(ind.id);
    familyMap.set(key, family);
  }
  const families: FamilyLink[] = [...familyMap.values()].map((f) => ({
    parents: f.parents,
    children: [...f.children].sort((a, b) => xOf(a) - xOf(b)),
  }));

  const maxX = Math.max(...[...nodes.values()].map((n) => n.x));
  return {
    nodes,
    couples,
    families,
    generationCount: maxGeneration + 1,
    width: maxX + MARGIN,
    height: 2 * MARGIN + maxGeneration * GENERATION_SPACING,
  };
}
