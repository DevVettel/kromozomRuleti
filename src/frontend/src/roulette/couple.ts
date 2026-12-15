import { partnersOf } from "../pedigree/editor";
import type { Pedigree } from "../pedigree/types";

export interface Couple {
  readonly father: string;
  readonly mother: string;
}

/**
 * Rulet için önerilen çift: seçili birey ve karşı cins eşi; seçim yoksa ya da eşi yoksa
 * iki ebeveyni de bilinen ilk bireyin anne-babası (örneklerde genellikle I-1 × I-2).
 */
export function defaultCouple(pedigree: Pedigree, selectedId: string | null): Couple | null {
  const byId = new Map(pedigree.individuals.map((i) => [i.id, i]));
  const selected = selectedId === null ? undefined : byId.get(selectedId);
  if (selected && selected.sex !== "U") {
    const partner = partnersOf(pedigree, selected.id)
      .map((id) => byId.get(id))
      .find((p) => p !== undefined && p.sex !== "U" && p.sex !== selected.sex);
    if (partner) {
      return selected.sex === "M"
        ? { father: selected.id, mother: partner.id }
        : { father: partner.id, mother: selected.id };
    }
  }
  const child = pedigree.individuals.find((i) => i.father !== null && i.mother !== null);
  return child?.father && child.mother ? { father: child.father, mother: child.mother } : null;
}
