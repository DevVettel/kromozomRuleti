import { describe, expect, it } from "vitest";
import { EDUCATIONAL_DISCLAIMER } from "./disclaimer";

describe("eğitim uyarısı", () => {
  it("tanı aracı olmadığını açıkça belirtir", () => {
    expect(EDUCATIONAL_DISCLAIMER).toContain("eğitim amaçlı");
    expect(EDUCATIONAL_DISCLAIMER).toContain("tıbbi tanı");
  });
});
