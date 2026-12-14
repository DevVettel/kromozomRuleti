// Sözleşme testi: mock'un kullandığı kopyalar backend'in güncel örnek yanıtlarıyla aynı mı?
// Backend sözleşmeyi değiştirip `tests/fixtures/`'ı yeniden üretirse bu test kırılır;
// `npm run fixtures:sync` ile kopyaları güncelleyip types.ts'i yeni şekle uydurun (#49).
//
// Docker'da yalnızca src/frontend derlendiği için backend dosyaları statik import edilemez;
// import.meta.glob kalıbı orada boş eşleşir, testler ise repo kökünde çalışır.

import { describe, expect, it } from "vitest";

const backend = import.meta.glob<unknown>("../../../../tests/fixtures/*.json", {
  eager: true,
  import: "default",
});
const copies = import.meta.glob<unknown>("./fixtures/*.json", { eager: true, import: "default" });

const fileName = (path: string) => path.slice(path.lastIndexOf("/") + 1);
const backendByName = new Map(Object.entries(backend).map(([path, data]) => [fileName(path), data]));

describe("backend sözleşmesi", () => {
  it("backend fixture'ları bulunuyor", () => {
    expect(backendByName.size).toBeGreaterThan(0);
  });

  it.each(Object.entries(copies).map(([path, data]) => [fileName(path), data] as const))(
    "%s backend'deki örnekle aynı",
    (name, data) => {
      expect(backendByName.has(name), `${name} backend'de yok`).toBe(true);
      expect(data).toEqual(backendByName.get(name));
    },
  );
});
