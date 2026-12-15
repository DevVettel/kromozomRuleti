import { describe, expect, it } from "vitest";
import { readSlug, shareUrl } from "./share";

describe("readSlug", () => {
  it("p parametresini okur", () => {
    expect(readSlug("?p=abc123XYZ")).toBe("abc123XYZ");
  });

  it("parametre yoksa ya da boşsa null döner", () => {
    expect(readSlug("")).toBeNull();
    expect(readSlug("?p=")).toBeNull();
    expect(readSlug("?q=1")).toBeNull();
  });
});

describe("shareUrl", () => {
  it("slug'ı ekler, varsa eskisinin yerine yazar", () => {
    expect(shareUrl("https://ornek.app/", "abc")).toBe("https://ornek.app/?p=abc");
    expect(shareUrl("https://ornek.app/?p=eski#x", "yeni")).toBe("https://ornek.app/?p=yeni");
  });

  it("diğer sorgu parametrelerini korur", () => {
    expect(shareUrl("http://localhost:5173/?dil=tr", "abc")).toBe(
      "http://localhost:5173/?dil=tr&p=abc",
    );
  });
});
