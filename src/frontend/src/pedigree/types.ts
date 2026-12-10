// Soyağacının frontend'deki veri modeli. Alan adları ERD'deki INDIVIDUALS tablosunu izler;
// API sözleşmesi (#12) sabitlenince gerekirse buradaki adlar ona eşlenir.

export type Sex = "M" | "F" | "U";
export type Phenotype = "affected" | "unaffected" | "unknown";

export interface Individual {
  /** Soyağacı içinde benzersiz, kararlı anahtar (ör. "p3"). Kullanıcıya gösterilmez. */
  readonly id: string;
  /** Kullanıcının verdiği etiket; boşsa çizimde kuşak/sıra etiketi (ör. "II-3") gösterilir. */
  readonly label: string;
  readonly sex: Sex;
  readonly phenotype: Phenotype;
  readonly father: string | null;
  readonly mother: string | null;
}

/** Bir eş çifti; çocuğu olmasa da editörde yan yana çizilmesi için saklanır. */
export type Union = readonly [string, string];

export interface Pedigree {
  readonly individuals: readonly Individual[];
  readonly unions: readonly Union[];
  /** Verilmiş en büyük kimlik numarası; silinen bireyin kimliği yeni bireye tekrar verilmez. */
  readonly lastSeq?: number;
}

export const EMPTY_PEDIGREE: Pedigree = { individuals: [], unions: [] };
