import { describe, expect, it } from "vitest";
import {
  MAX_INDIVIDUALS,
  addChild,
  addFounder,
  addSpouse,
  partnersOf,
  removeIndividual,
  updateIndividual,
  type EditResult,
} from "./editor";
import { EMPTY_PEDIGREE, type Individual, type Pedigree } from "./types";

function ok(result: EditResult): { pedigree: Pedigree; createdId: string } {
  if (!result.ok) throw new Error(`Beklenmeyen hata: ${result.error}`);
  return { pedigree: result.pedigree, createdId: result.createdId ?? "" };
}

function get(pedigree: Pedigree, id: string): Individual {
  const found = pedigree.individuals.find((i) => i.id === id);
  if (!found) throw new Error(`${id} yok`);
  return found;
}

/** Erkek kurucu p1 + eşi p2. */
function couple(): Pedigree {
  const withFounder = ok(addFounder(EMPTY_PEDIGREE, "M")).pedigree;
  return ok(addSpouse(withFounder, "p1")).pedigree;
}

describe("addFounder", () => {
  it("ebeveynsiz, etkilenmemiş bir birey ekler ve kimliğini döndürür", () => {
    const { pedigree, createdId } = ok(addFounder(EMPTY_PEDIGREE, "F"));
    expect(createdId).toBe("p1");
    expect(get(pedigree, "p1")).toMatchObject({
      sex: "F",
      phenotype: "unaffected",
      father: null,
      mother: null,
    });
  });

  it("birey sınırını aşmaz", () => {
    let pedigree = EMPTY_PEDIGREE;
    for (let i = 0; i < MAX_INDIVIDUALS; i++) pedigree = ok(addFounder(pedigree, "M")).pedigree;
    const result = addFounder(pedigree, "M");
    expect(result.ok).toBe(false);
  });
});

describe("addSpouse", () => {
  it("karşı cinsten bir eş ekler ve çifti kaydeder", () => {
    const pedigree = couple();
    expect(get(pedigree, "p2").sex).toBe("F");
    expect(partnersOf(pedigree, "p1")).toEqual(["p2"]);
  });

  it("cinsiyeti bilinmeyen bireye eş eklemeyi reddeder", () => {
    const pedigree = ok(addFounder(EMPTY_PEDIGREE, "U")).pedigree;
    const result = addSpouse(pedigree, "p1");
    expect(result.ok).toBe(false);
  });
});

describe("addChild", () => {
  it("çocuğu baba ve anneye doğru bağlar", () => {
    const { pedigree, createdId } = ok(addChild(couple(), "p2", "F"));
    expect(get(pedigree, createdId)).toMatchObject({ father: "p1", mother: "p2", sex: "F" });
  });

  it("tek ebeveyne çocuk eklenince fenotipi bilinmeyen eşi otomatik oluşturur", () => {
    const single = ok(addFounder(EMPTY_PEDIGREE, "F")).pedigree;
    const { pedigree, createdId } = ok(addChild(single, "p1", "M"));
    const child = get(pedigree, createdId);
    expect(child.mother).toBe("p1");
    expect(child.father).not.toBeNull();
    const autoSpouse = get(pedigree, child.father ?? "");
    expect(autoSpouse).toMatchObject({ sex: "M", phenotype: "unknown" });
    expect(pedigree.individuals).toHaveLength(3);
  });

  it("cinsiyeti bilinmeyen ebeveyne çocuk eklemeyi reddeder", () => {
    const pedigree = ok(addFounder(EMPTY_PEDIGREE, "U")).pedigree;
    expect(addChild(pedigree, "p1", "M").ok).toBe(false);
  });

  it("hiçbir çocuğu tek ebeveynli bırakmaz", () => {
    let pedigree = couple();
    pedigree = ok(addChild(pedigree, "p1", "M")).pedigree;
    pedigree = ok(addChild(pedigree, "p3", "F")).pedigree;
    for (const i of pedigree.individuals) {
      expect(i.father === null).toBe(i.mother === null);
    }
  });
});

describe("updateIndividual", () => {
  it("fenotip ve etiketi günceller", () => {
    const { pedigree } = ok(
      updateIndividual(couple(), "p1", { phenotype: "affected", label: "Dede" }),
    );
    expect(get(pedigree, "p1")).toMatchObject({ phenotype: "affected", label: "Dede" });
  });

  it("çocuğu veya eşi olmayan bireyin cinsiyetini değiştirir", () => {
    const single = ok(addFounder(EMPTY_PEDIGREE, "U")).pedigree;
    const { pedigree } = ok(updateIndividual(single, "p1", { sex: "F" }));
    expect(get(pedigree, "p1").sex).toBe("F");
  });

  it("eşi olan bireyin cinsiyetinin değişmesini reddeder (baba kadın olamaz)", () => {
    const result = updateIndividual(couple(), "p1", { sex: "F" });
    expect(result.ok).toBe(false);
  });

  it("çok uzun etiketi reddeder", () => {
    expect(updateIndividual(couple(), "p1", { label: "x".repeat(21) }).ok).toBe(false);
  });
});

describe("removeIndividual", () => {
  it("bireyi ve eş kayıtlarını siler, çocukları iki ebeveynden birden ayırır", () => {
    let pedigree = couple();
    pedigree = ok(addChild(pedigree, "p1", "M")).pedigree; // p3
    const { pedigree: after } = ok(removeIndividual(pedigree, "p1"));
    expect(after.individuals.map((i) => i.id)).toEqual(["p2", "p3"]);
    expect(get(after, "p3")).toMatchObject({ father: null, mother: null });
    expect(after.unions).toEqual([]);
  });

  it("olmayan bireyi silmeye çalışınca hata döner", () => {
    expect(removeIndividual(EMPTY_PEDIGREE, "p9").ok).toBe(false);
  });
});

describe("kimlik ve etiket düzeltmeleri", () => {
  it("silinen bireyin kimliğini yeni bireye tekrar vermez", () => {
    let pedigree = couple(); // p1, p2
    pedigree = ok(addFounder(pedigree, "M")).pedigree; // p3
    pedigree = ok(removeIndividual(pedigree, "p3")).pedigree;
    const { createdId } = ok(addFounder(pedigree, "M"));
    expect(createdId).toBe("p4");
  });

  it("“II-3” gibi konum biçimindeki etiketi reddeder, sıradan etiketi kabul eder", () => {
    expect(updateIndividual(couple(), "p1", { label: "II-3" }).ok).toBe(false);
    expect(updateIndividual(couple(), "p1", { label: " iv-12 " }).ok).toBe(false);
    expect(updateIndividual(couple(), "p1", { label: "Dede" }).ok).toBe(true);
  });
});
