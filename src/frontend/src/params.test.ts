import { describe, expect, it } from "vitest";
import { describeFreq, exponentFromFreq, freqFromExponent, MAX_ALLELE_FREQ, MIN_ALLELE_FREQ } from "./params";

describe("alel frekansı ölçeği", () => {
  it("varsayılan q = 0,01 gidiş-dönüşte korunur", () => {
    expect(freqFromExponent(exponentFromFreq(0.01))).toBe(0.01);
  });

  it("iki anlamlı basamağa yuvarlar ve backend aralığına kırpar", () => {
    expect(freqFromExponent(-2.5)).toBe(0.0032);
    expect(freqFromExponent(0)).toBe(MAX_ALLELE_FREQ);
    expect(freqFromExponent(-9)).toBe(MIN_ALLELE_FREQ);
  });

  it("Türkçe gösterim ondalık virgül ve 1/n kullanır", () => {
    expect(describeFreq(0.01)).toBe("0,01 (yaklaşık 1/100)");
  });
});
