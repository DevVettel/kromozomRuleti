import { describe, expect, it } from "vitest";
import { addChild, addFounder, addSpouse } from "../pedigree/editor";
import { EMPTY_PEDIGREE, type Pedigree } from "../pedigree/types";
import { defaultCouple } from "./couple";
import {
  affectedSweep,
  landingRotation,
  nearestIndex,
  pointedAngle,
  ratioPath,
  xTicks,
  yOf,
  type PlotBox,
} from "./geometry";

const box: PlotBox = { left: 10, top: 0, width: 100, height: 50 };

describe("çark", () => {
  it("etkilenmiş dilimi beklenen olasılıkla orantılıdır", () => {
    expect(affectedSweep(0.25)).toBeCloseTo(90, 9);
    expect(affectedSweep(1.5)).toBe(360);
    expect(affectedSweep(-1)).toBe(0);
  });

  it("ibre çocuğun sonucuna ait dilimde durur", () => {
    for (let seed = 0; seed < 50; seed++) {
      const hit = pointedAngle(landingRotation(0, true, 0.25, seed));
      expect(hit).toBeGreaterThan(0);
      expect(hit).toBeLessThan(90);
      const miss = pointedAngle(landingRotation(0, false, 0.25, seed));
      expect(miss).toBeGreaterThan(90);
      expect(miss).toBeLessThan(360);
    }
  });

  it("her çevirişte en az dört tur ileri döner ve aynı seed aynı yere durur", () => {
    const first = landingRotation(0, true, 0.5, 7);
    const second = landingRotation(first, true, 0.5, 7);
    expect(first).toBeGreaterThanOrEqual(4 * 360);
    expect(second - first).toBeGreaterThanOrEqual(3 * 360);
    expect(pointedAngle(second)).toBeCloseTo(pointedAngle(first), 9);
  });
});

describe("yakınsama grafiği", () => {
  it("oranı ters dikey eksene yerleştirir", () => {
    expect(yOf(0, box)).toBe(50);
    expect(yOf(1, box)).toBe(0);
    expect(yOf(0.25, box)).toBe(37.5);
  });

  it("çizgi ilk ve son çocuğu kutunun kenarlarına koyar", () => {
    expect(ratioPath([0, 0.5, 1], box)).toBe("M 10.00 50.00 L 60.00 25.00 L 110.00 0.00");
  });

  it("imlece en yakın çocuğu bulur ve sınırların dışını kırpar", () => {
    expect(nearestIndex(10, 100, box)).toBe(0);
    expect(nearestIndex(60, 101, box)).toBe(50);
    expect(nearestIndex(500, 100, box)).toBe(99);
    expect(nearestIndex(-5, 100, box)).toBe(0);
  });

  it("x işaretleri ilk, son ve çeyreklerdir", () => {
    expect(xTicks(100)).toEqual([1, 25, 50, 75, 100]);
    expect(xTicks(1)).toEqual([1]);
    expect(xTicks(2)).toEqual([1, 2]);
  });
});

describe("defaultCouple", () => {
  function family(): Pedigree {
    const steps = [
      (p: Pedigree) => addFounder(p, "M"),
      (p: Pedigree) => addSpouse(p, "p1"),
      (p: Pedigree) => addChild(p, "p1", "F"),
    ];
    return steps.reduce((p, step) => {
      const r = step(p);
      if (!r.ok) throw new Error(r.error);
      return r.pedigree;
    }, EMPTY_PEDIGREE);
  }

  it("seçili kadın bireyi anne, eşini baba yapar", () => {
    expect(defaultCouple(family(), "p2")).toEqual({ father: "p1", mother: "p2" });
  });

  it("seçim yoksa ilk çocuğun anne-babasını önerir", () => {
    expect(defaultCouple(family(), null)).toEqual({ father: "p1", mother: "p2" });
  });

  it("çocuğu ve eşi olmayan soyağacında öneri yoktur", () => {
    expect(defaultCouple(EMPTY_PEDIGREE, null)).toBeNull();
  });
});
