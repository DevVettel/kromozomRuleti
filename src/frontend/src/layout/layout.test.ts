import { describe, expect, it } from "vitest";
import type { Individual, Pedigree, Sex } from "../pedigree/types";
import {
  GENERATION_SPACING,
  MARGIN,
  NODE_SPACING,
  PedigreeCycleError,
  assignGenerations,
  collectUnions,
  layoutPedigree,
} from "./layout";
import { toRoman } from "./roman";

function person(
  id: string,
  sex: Sex,
  father: string | null = null,
  mother: string | null = null,
): Individual {
  return { id, label: "", sex, phenotype: "unaffected", father, mother };
}

// Üç kuşaklı aile:
//   I:   dede ─ nine
//   II:  hala, baba ─ anne (dışarıdan gelen eş)
//   III: kız, oğul
const threeGenerations: Pedigree = {
  individuals: [
    person("dede", "M"),
    person("nine", "F"),
    person("hala", "F", "dede", "nine"),
    person("baba", "M", "dede", "nine"),
    person("anne", "F"),
    person("kiz", "F", "baba", "anne"),
    person("ogul", "M", "baba", "anne"),
  ],
  unions: [],
};

describe("toRoman", () => {
  it("kuşak numaralarını Romen rakamına çevirir", () => {
    expect([1, 2, 3, 4, 9, 14, 40].map(toRoman)).toEqual([
      "I",
      "II",
      "III",
      "IV",
      "IX",
      "XIV",
      "XL",
    ]);
  });

  it("pozitif olmayan sayıyı reddeder", () => {
    expect(() => toRoman(0)).toThrow(RangeError);
  });
});

describe("assignGenerations", () => {
  it("kuruculardan en uzun yolu kullanır ve dışarıdan gelen eşi eşinin kuşağına çeker", () => {
    const g = assignGenerations(threeGenerations);
    expect(Object.fromEntries(g)).toEqual({
      dede: 0,
      nine: 0,
      hala: 1,
      baba: 1,
      anne: 1,
      kiz: 2,
      ogul: 2,
    });
  });

  it("ebeveynleri farklı kuşakta olan çocuğu derin olanın altına koyar", () => {
    const pedigree: Pedigree = {
      individuals: [
        person("a", "M"),
        person("b", "F"),
        person("c", "M", "a", "b"),
        person("d", "F", "c", "b"), // b hem ebeveyn hem büyükanne
      ],
      unions: [],
    };
    expect(assignGenerations(pedigree).get("d")).toBe(2);
  });

  it("kendi kendisinin atası olan bireyde döngü hatası verir", () => {
    const pedigree: Pedigree = {
      individuals: [person("a", "M", "b", "c"), person("b", "M", "a", "c"), person("c", "F")],
      unions: [],
    };
    expect(() => assignGenerations(pedigree)).toThrow(PedigreeCycleError);
  });
});

describe("collectUnions", () => {
  it("açık eşleri ve çocuklardan çıkan çiftleri tekrarsız toplar", () => {
    const unions = collectUnions({
      individuals: threeGenerations.individuals,
      unions: [["anne", "baba"]],
    });
    expect(unions).toHaveLength(2);
  });
});

describe("layoutPedigree — üç kuşaklı aile", () => {
  const layout = layoutPedigree(threeGenerations);
  const node = (id: string) => {
    const n = layout.nodes.get(id);
    if (!n) throw new Error(`${id} yerleşimde yok`);
    return n;
  };

  it("her kuşağı sabit aralıklı bir satıra koyar", () => {
    expect(layout.generationCount).toBe(3);
    expect(node("dede").y).toBe(MARGIN);
    expect(node("baba").y).toBe(MARGIN + GENERATION_SPACING);
    expect(node("anne").y).toBe(node("baba").y);
    expect(node("ogul").y).toBe(MARGIN + 2 * GENERATION_SPACING);
  });

  it("beklenen koordinatları üretir", () => {
    const coords = Object.fromEntries([...layout.nodes].map(([id, n]) => [id, n.x]));
    expect(coords).toEqual({
      dede: 60,
      nine: 140,
      hala: 60,
      baba: 140,
      anne: 220,
      kiz: 140,
      ogul: 220,
    });
  });

  it("eşleri yan yana koyar", () => {
    expect(Math.abs(node("dede").x - node("nine").x)).toBe(NODE_SPACING);
    expect(Math.abs(node("baba").x - node("anne").x)).toBe(NODE_SPACING);
  });

  it("çocukları ebeveynlerinin ortasının altına hizalar", () => {
    const mid = (a: string, b: string) => (node(a).x + node(b).x) / 2;
    expect((node("hala").x + node("baba").x) / 2).toBe(mid("dede", "nine"));
    expect((node("kiz").x + node("ogul").x) / 2).toBe(mid("baba", "anne"));
  });

  it("aynı kuşakta bireyler çakışmaz ve en soldaki kenar boşluğundadır", () => {
    for (let g = 0; g < layout.generationCount; g++) {
      const xs = [...layout.nodes.values()]
        .filter((n) => n.generation === g)
        .map((n) => n.x)
        .sort((a, b) => a - b);
      for (let i = 1; i < xs.length; i++) {
        expect((xs[i] ?? 0) - (xs[i - 1] ?? 0)).toBeGreaterThanOrEqual(NODE_SPACING);
      }
    }
    expect(Math.min(...[...layout.nodes.values()].map((n) => n.x))).toBe(MARGIN);
  });

  it("kuşak/sıra etiketlerini soldan sağa verir", () => {
    expect(node("dede").positionLabel).toBe("I-1");
    expect(node("hala").positionLabel).toBe("II-1");
    expect(node("anne").positionLabel).toBe("II-3");
    expect(node("ogul").positionLabel).toBe("III-2");
  });

  it("eş ve aile bağlantılarını soldan sağa verir", () => {
    expect(layout.couples).toContainEqual({ left: "baba", right: "anne" });
    expect(layout.families).toContainEqual({
      parents: ["baba", "anne"],
      children: ["kiz", "ogul"],
    });
  });

  it("çizim alanı tüm bireyleri kapsar", () => {
    expect(layout.width).toBe(220 + MARGIN);
    expect(layout.height).toBe(2 * MARGIN + 2 * GENERATION_SPACING);
  });
});

describe("layoutPedigree — kenar durumları", () => {
  it("boş soyağacında boş yerleşim döner", () => {
    const layout = layoutPedigree({ individuals: [], unions: [] });
    expect(layout.nodes.size).toBe(0);
    expect(layout.generationCount).toBe(0);
  });

  it("çocuksuz eşleri yan yana koyar", () => {
    const layout = layoutPedigree({
      individuals: [person("a", "M"), person("x", "M"), person("b", "F")],
      unions: [["a", "b"]],
    });
    const ax = layout.nodes.get("a")?.x ?? 0;
    const bx = layout.nodes.get("b")?.x ?? 0;
    expect(bx - ax).toBe(NODE_SPACING);
  });

  it("iki kardeş ailesi yan yana sığmadığında çakışmayı önlemek için kaydırır", () => {
    const layout = layoutPedigree({
      individuals: [
        person("a", "M"),
        person("b", "F"),
        person("c", "M", "a", "b"),
        person("d", "F", "a", "b"),
        person("e", "M", "a", "b"),
        person("f", "M"),
        person("g", "F"),
        person("h", "F", "f", "g"),
      ],
      unions: [],
    });
    const row = [...layout.nodes.values()]
      .filter((n) => n.generation === 1)
      .sort((p, q) => p.x - q.x);
    expect(row.map((n) => n.id)).toEqual(["c", "d", "e", "h"]);
    for (let i = 1; i < row.length; i++) {
      expect((row[i]?.x ?? 0) - (row[i - 1]?.x ?? 0)).toBeGreaterThanOrEqual(NODE_SPACING);
    }
  });
});

describe("assignGenerations — birden fazla eşli kurucu", () => {
  it("aileye eş olarak giren kurucu, ikinci eşiyle birlikte kan bağı olan eşinin kuşağında kalır", () => {
    // dede ─ nine → A; A ─ F → c; F ─ T → d   (F ve T dışarıdan gelen kurucular)
    const pedigree: Pedigree = {
      individuals: [
        person("dede", "M"),
        person("nine", "F"),
        person("A", "M", "dede", "nine"),
        person("F", "F"),
        person("c", "M", "A", "F"),
        person("T", "M"),
        person("d", "F", "T", "F"),
      ],
      unions: [],
    };
    expect(Object.fromEntries(assignGenerations(pedigree))).toEqual({
      dede: 0,
      nine: 0,
      A: 1,
      F: 1,
      c: 2,
      T: 1,
      d: 2,
    });
  });
});
