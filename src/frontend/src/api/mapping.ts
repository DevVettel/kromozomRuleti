// Editör modeli ↔ API modeli dönüşümü.
//
// API anahtarı olarak bireyin çizimdeki kuşak/sıra etiketi ("II-3") gönderilir: backend'in
// Türkçe gerekçeleri ("II-1 etkilenmiş, ancak ebeveynleri I-1 ve I-2 ...") böylece
// kullanıcının ekranda gördüğü adlarla eşleşir. Etiketler düzenlemeyle değişebildiği için
// her istekle birlikte anahtar → editör kimliği eşlemesi de üretilir.

import { layoutPedigree } from "../layout/layout";
import { MAX_LABEL_LENGTH } from "../pedigree/editor";
import type { Individual, Pedigree } from "../pedigree/types";
import { DEFAULT_PARAMS, type AnalysisParams, type ApiPedigree } from "./types";

export interface KeyMap {
  readonly keyToId: ReadonlyMap<string, string>;
  readonly idToKey: ReadonlyMap<string, string>;
}

export interface MappedPedigree extends KeyMap {
  readonly pedigree: ApiPedigree;
}

export function toApiPedigree(
  pedigree: Pedigree,
  params: AnalysisParams = DEFAULT_PARAMS,
): MappedPedigree {
  const layout = layoutPedigree(pedigree);
  const idToKey = new Map<string, string>();
  const keyToId = new Map<string, string>();
  for (const ind of pedigree.individuals) {
    const key = layout.nodes.get(ind.id)?.positionLabel ?? ind.id;
    idToKey.set(ind.id, key);
    keyToId.set(key, ind.id);
  }
  const keyOf = (id: string | null): string | null => (id === null ? null : (idToKey.get(id) ?? id));

  return {
    pedigree: {
      individuals: pedigree.individuals.map((ind) => ({
        key: keyOf(ind.id) ?? ind.id,
        label: ind.label.trim() || null,
        sex: ind.sex,
        phenotype: ind.phenotype,
        father: keyOf(ind.father),
        mother: keyOf(ind.mother),
      })),
      params,
    },
    idToKey,
    keyToId,
  };
}

/** Örnek kütüphanesinden gelen soyağacını editör modeline çevirir (anahtar = kimlik). */
export function fromApiPedigree(api: ApiPedigree): Pedigree {
  const individuals: Individual[] = api.individuals.map((ind) => ({
    id: ind.key,
    label: (ind.label ?? "").slice(0, MAX_LABEL_LENGTH),
    sex: ind.sex,
    phenotype: ind.phenotype,
    father: ind.father,
    mother: ind.mother,
  }));
  return { individuals, unions: [] };
}

/** API anahtarlarını (ör. ihlaldeki "II-1") editör kimliklerine çevirir; bilinmeyenler atlanır. */
export function keysToIds(keys: readonly string[], keyToId: ReadonlyMap<string, string>): string[] {
  return keys.flatMap((key) => {
    const id = keyToId.get(key);
    return id === undefined ? [] : [id];
  });
}
