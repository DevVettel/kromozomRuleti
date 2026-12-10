import { describe, expect, it } from "vitest";
import { formatPercent } from "./format";

describe("formatPercent", () => {
  it("olasılığı Türkçe yüzdeye çevirir", () => {
    expect(formatPercent(0.25)).toBe("%25");
    expect(formatPercent(0.9612)).toBe("%96,1");
    expect(formatPercent(1)).toBe("%100");
    expect(formatPercent(0)).toBe("%0");
  });

  it("sıfır olmayan çok küçük olasılığı %0 göstermez", () => {
    expect(formatPercent(0.00001)).toBe("<%0,1");
  });

  it("aralık dışı değerleri [0, 1]'e kırpar", () => {
    expect(formatPercent(1.2)).toBe("%100");
    expect(formatPercent(-0.1)).toBe("%0");
  });
});
