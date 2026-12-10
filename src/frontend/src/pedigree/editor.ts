// Soyağacı editörünün saf düzenleme işlemleri. Genetik kural içermez; yalnızca backend'in
// yapısal doğrulamasıyla (422) çelişmeyen bir soyağacı üretmeyi sağlar:
// ebeveynler ya ikisi birlikte vardır ya hiç yoktur, baba erkek, anne kadındır.

import { collectUnions } from "../layout/layout";
import type { Individual, Pedigree, Phenotype, Sex, Union } from "./types";

/** CLAUDE.md §7: tam sayımın patlamasını önleyen üst sınır (backend ile aynı). */
export const MAX_INDIVIDUALS = 40;
export const MAX_LABEL_LENGTH = 20;

export type EditResult =
  | { readonly ok: true; readonly pedigree: Pedigree; readonly createdId: string | null }
  | { readonly ok: false; readonly error: string };

const success = (pedigree: Pedigree, createdId: string | null = null): EditResult => ({
  ok: true,
  pedigree,
  createdId,
});
const failure = (error: string): EditResult => ({ ok: false, error });

function seqOf(id: string): number {
  return Number(/^p(\d+)$/.exec(id)?.[1] ?? 0);
}

/**
 * Yeni kimlik: şimdiye kadar verilmiş en büyük numaranın bir fazlası. Silinen bireyin kimliği
 * tekrar kullanılmaz; yoksa eski kimliğe bağlı seçimler (ör. risk panelindeki baba) sessizce
 * yeni ve ilgisiz bir bireye kayardı.
 */
function nextId(pedigree: Pedigree): string {
  const max = pedigree.individuals.reduce(
    (m, i) => Math.max(m, seqOf(i.id)),
    pedigree.lastSeq ?? 0,
  );
  return `p${max + 1}`;
}

/** Bireyi (ve varsa eş kaydını) ekler, verilen en büyük kimlik numarasını günceller. */
function withIndividual(pedigree: Pedigree, individual: Individual, union?: Union): Pedigree {
  return {
    individuals: [...pedigree.individuals, individual],
    unions: union ? [...pedigree.unions, union] : pedigree.unions,
    lastSeq: Math.max(pedigree.lastSeq ?? 0, seqOf(individual.id)),
  };
}

/** Yerleşimin otomatik verdiği kuşak/sıra etiketi biçimi, ör. "II-3". */
const POSITION_LABEL = /^[IVXLCDM]+-\d+$/i;

function newIndividual(id: string, sex: Sex, phenotype: Phenotype): Individual {
  return { id, label: "", sex, phenotype, father: null, mother: null };
}

function find(pedigree: Pedigree, id: string): Individual | undefined {
  return pedigree.individuals.find((i) => i.id === id);
}

function roomFor(pedigree: Pedigree, count: number): boolean {
  return pedigree.individuals.length + count <= MAX_INDIVIDUALS;
}

const LIMIT_ERROR = `Bir soyağacında en fazla ${MAX_INDIVIDUALS} birey olabilir.`;
const NOT_FOUND = "Seçili birey soyağacında bulunamadı.";

export function partnersOf(pedigree: Pedigree, id: string): string[] {
  return collectUnions(pedigree).flatMap(([a, b]) => (a === id ? [b] : b === id ? [a] : []));
}

function oppositeSex(sex: "M" | "F"): "M" | "F" {
  return sex === "M" ? "F" : "M";
}

/** Ebeveyni olmayan yeni bir birey (kurucu) ekler. */
export function addFounder(pedigree: Pedigree, sex: Sex): EditResult {
  if (!roomFor(pedigree, 1)) return failure(LIMIT_ERROR);
  const id = nextId(pedigree);
  return success(withIndividual(pedigree, newIndividual(id, sex, "unaffected")), id);
}

/** Seçili bireye karşı cinsten yeni bir eş ekler. */
export function addSpouse(pedigree: Pedigree, id: string): EditResult {
  const person = find(pedigree, id);
  if (!person) return failure(NOT_FOUND);
  if (person.sex === "U") return failure("Eş eklemeden önce bireyin cinsiyetini belirleyin.");
  if (!roomFor(pedigree, 1)) return failure(LIMIT_ERROR);
  const spouseId = nextId(pedigree);
  const spouse = newIndividual(spouseId, oppositeSex(person.sex), "unaffected");
  return success(withIndividual(pedigree, spouse, [id, spouseId]), spouseId);
}

/**
 * Seçili bireye çocuk ekler. Diğer ebeveyn bireyin ilk eşidir; eşi yoksa fenotipi bilinmeyen
 * bir eş otomatik oluşturulur (backend `single_parent` kuralı: tek ebeveyn kabul edilmez).
 */
export function addChild(pedigree: Pedigree, parentId: string, sex: Sex): EditResult {
  const parent = find(pedigree, parentId);
  if (!parent) return failure(NOT_FOUND);
  if (parent.sex === "U") return failure("Çocuk eklemeden önce ebeveynin cinsiyetini belirleyin.");

  let working = pedigree;
  let otherId = partnersOf(pedigree, parentId)[0];
  if (otherId === undefined) {
    if (!roomFor(pedigree, 2)) return failure(LIMIT_ERROR);
    otherId = nextId(pedigree);
    const spouse = newIndividual(otherId, oppositeSex(parent.sex), "unknown");
    working = withIndividual(pedigree, spouse, [parentId, otherId]);
  } else if (!roomFor(pedigree, 1)) {
    return failure(LIMIT_ERROR);
  }

  const other = find(working, otherId);
  if (!other || other.sex === parent.sex || other.sex === "U") {
    return failure("Çocuk eklemek için ebeveynlerden biri erkek, diğeri kadın olmalı.");
  }
  const father = parent.sex === "M" ? parent.id : other.id;
  const mother = parent.sex === "F" ? parent.id : other.id;
  const childId = nextId(working);
  const child: Individual = { ...newIndividual(childId, sex, "unaffected"), father, mother };
  return success(withIndividual(working, child), childId);
}

export interface IndividualPatch {
  readonly label?: string;
  readonly sex?: Sex;
  readonly phenotype?: Phenotype;
}

/** Etiket, cinsiyet veya fenotipi değiştirir. */
export function updateIndividual(pedigree: Pedigree, id: string, patch: IndividualPatch): EditResult {
  const person = find(pedigree, id);
  if (!person) return failure(NOT_FOUND);

  if (patch.label !== undefined && patch.label.length > MAX_LABEL_LENGTH) {
    return failure(`Etiket en fazla ${MAX_LABEL_LENGTH} karakter olabilir.`);
  }
  if (patch.label !== undefined && POSITION_LABEL.test(patch.label.trim())) {
    // Analiz gerekçeleri bireyleri "II-3" gibi konum etiketiyle anar; aynı biçimde bir etiket
    // gerekçenin başka bir bireyi gösteriyormuş gibi okunmasına yol açar.
    return failure("“II-3” gibi kuşak/sıra biçiminde etiket kullanılamaz; bu adlar otomatik verilir.");
  }
  if (patch.sex !== undefined && patch.sex !== person.sex) {
    // Baba erkek, anne kadın olmak zorunda; eşi olan bireyin cinsiyeti çifti bozar.
    const isParent = pedigree.individuals.some((i) => i.father === id || i.mother === id);
    if (isParent || partnersOf(pedigree, id).length > 0) {
      return failure("Eşi veya çocuğu olan bireyin cinsiyeti değiştirilemez.");
    }
  }

  const updated: Individual = { ...person, ...patch };
  return success({
    ...pedigree,
    individuals: pedigree.individuals.map((i) => (i.id === id ? updated : i)),
  });
}

/**
 * Bireyi siler. Çocukları kurucu olur (iki ebeveyn birlikte kaldırılır; tek ebeveyn
 * bırakılmaz) ve bireyin eş kayıtları silinir.
 */
export function removeIndividual(pedigree: Pedigree, id: string): EditResult {
  if (!find(pedigree, id)) return failure(NOT_FOUND);
  const individuals = pedigree.individuals
    .filter((i) => i.id !== id)
    .map((i) => (i.father === id || i.mother === id ? { ...i, father: null, mother: null } : i));
  const unions: Union[] = pedigree.unions.filter(([a, b]) => a !== id && b !== id);
  return success({ ...pedigree, individuals, unions });
}
