import { describe, expect, it } from "vitest";
import { displayName } from "./names";

describe("displayName", () => {
  it("etiket yoksa yalnızca konum etiketini verir", () => {
    expect(displayName("  ", "II-3")).toBe("II-3");
  });

  it("etiket varsa konum etiketini de gösterir (gerekçelerle eşleşsin diye)", () => {
    expect(displayName(" Anne ", "II-3")).toBe("Anne (II-3)");
  });
});
