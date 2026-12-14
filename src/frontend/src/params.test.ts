import { describe, expect, it } from "vitest";
import {
  describeFreq,
  FREQ_STEPS,
  freqFromStep,
  MAX_ALLELE_FREQ,
  MIN_ALLELE_FREQ,
  stepFromFreq,
} from "./params";

describe("alel frekansı ölçeği", () => {
  it("varsayılan q = 0,01 gidiş-dönüşte korunur", () => {
    expect(freqFromStep(stepFromFreq(0.01))).toBe(0.01);
  });

  it("kaydırıcının iki ucu backend aralığının uçlarıdır", () => {
    expect(Number.isInteger(FREQ_STEPS)).toBe(true);
    expect(freqFromStep(FREQ_STEPS)).toBe(MAX_ALLELE_FREQ);
    expect(freqFromStep(0)).toBe(MIN_ALLELE_FREQ);
    expect(stepFromFreq(0.5)).toBe(FREQ_STEPS);
    expect(stepFromFreq(1e-9)).toBe(0);
  });

  it("q iki anlamlı basamağa yuvarlanır", () => {
    expect(freqFromStep(FREQ_STEPS - 1)).toBe(0.45);
  });

  it("Türkçe gösterim ondalık virgül ve 1/n kullanır", () => {
    expect(describeFreq(0.01)).toBe("0,01 (yaklaşık 1/100)");
  });
});
