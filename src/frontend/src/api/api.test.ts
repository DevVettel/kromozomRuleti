import { describe, expect, it } from "vitest";
import { addChild, addFounder, addSpouse } from "../pedigree/editor";
import { EMPTY_PEDIGREE, type Pedigree } from "../pedigree/types";
import { ApiError, createHttpClient, structuralMessages } from "./client";
import {
  DEMO_ANALYZE_RESPONSE,
  DEMO_PEDIGREE,
  DEMO_ROULETTE,
  ERROR_422_STRUCTURAL,
  SAMPLE_DETAIL,
  SAMPLE_LIST,
} from "./fixtures";
import { fromApiPedigree, keysToIds, toApiPedigree } from "./mapping";
import { createMockClient } from "./mock";
import { DEFAULT_PARAMS, MODE_CODES } from "./types";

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

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("toApiPedigree", () => {
  it("anahtar olarak kuşak/sıra etiketini kullanır ve ebeveynleri buna çevirir", () => {
    const { pedigree, keyToId, idToKey } = toApiPedigree(family());
    expect(pedigree.individuals).toEqual([
      { key: "I-1", label: null, sex: "M", phenotype: "unaffected", father: null, mother: null },
      { key: "I-2", label: null, sex: "F", phenotype: "unaffected", father: null, mother: null },
      { key: "II-1", label: null, sex: "F", phenotype: "unaffected", father: "I-1", mother: "I-2" },
    ]);
    expect(pedigree.params).toEqual(DEFAULT_PARAMS);
    expect(keyToId.get("II-1")).toBe("p3");
    expect(idToKey.get("p1")).toBe("I-1");
  });

  it("boş etiketi null, dolu etiketi kırpılmış gönderir", () => {
    const base = family();
    const withLabel: Pedigree = {
      ...base,
      individuals: base.individuals.map((i) => (i.id === "p1" ? { ...i, label: " Dede " } : i)),
    };
    expect(toApiPedigree(withLabel).pedigree.individuals[0]?.label).toBe("Dede");
  });
});

describe("fromApiPedigree", () => {
  it("örnek soyağacını editör modeline çevirir ve gidiş-dönüşte anahtarlar korunur", () => {
    const pedigree = fromApiPedigree(DEMO_PEDIGREE);
    expect(pedigree.individuals.map((i) => i.id)).toEqual(["I-1", "I-2", "II-1", "II-2", "II-3"]);
    expect(toApiPedigree(pedigree).pedigree.individuals).toEqual(DEMO_PEDIGREE.individuals);
  });
});

describe("createHttpClient", () => {
  it("analizi doğru uca JSON gövdeyle POST eder", async () => {
    const calls: { url: string; init: RequestInit | undefined }[] = [];
    const client = createHttpClient(async (url, init) => {
      calls.push({ url, init });
      return jsonResponse(200, DEMO_ANALYZE_RESPONSE);
    });
    const result = await client.analyze(DEMO_PEDIGREE);
    expect(result.best_mode).toBe("AR");
    expect(calls[0]?.url).toBe("/api/analyze");
    expect(calls[0]?.init?.method).toBe("POST");
    expect(JSON.parse(String(calls[0]?.init?.body))).toEqual(DEMO_PEDIGREE);
  });

  it("ortak hata gövdesini ApiError'a çevirir (422 yapısal hata)", async () => {
    const client = createHttpClient(async () => jsonResponse(422, ERROR_422_STRUCTURAL));
    const error = await client.analyze(DEMO_PEDIGREE).catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    if (!(error instanceof ApiError)) return;
    expect(error.status).toBe(422);
    expect(error.code).toBe("invalid_pedigree");
    expect(structuralMessages(error)).toHaveLength(1);
    expect(structuralMessages(error)[0]).toContain("döngü");
  });

  it("standart dışı hata gövdesinde genel bir mesaj verir", async () => {
    const client = createHttpClient(async () => new Response("bad gateway", { status: 502 }));
    await expect(client.health()).rejects.toMatchObject({ status: 502, code: "http_error" });
  });

  it("ağ hatasını network_error olarak bildirir", async () => {
    const client = createHttpClient(async () => {
      throw new TypeError("Failed to fetch");
    });
    await expect(client.listSamples()).rejects.toMatchObject({ status: 0, code: "network_error" });
  });

  it("örnek listesini {samples} sarmalından çıkarır", async () => {
    const client = createHttpClient(async () => jsonResponse(200, SAMPLE_LIST));
    const list = await client.listSamples();
    expect(list).toEqual(SAMPLE_LIST.samples);
  });

  it("örnek kimliğini URL'de kodlar", async () => {
    let seen = "";
    const client = createHttpClient(async (url) => {
      seen = url;
      return jsonResponse(200, SAMPLE_DETAIL);
    });
    await client.getSample("a/b");
    expect(seen).toBe("/api/samples/a%2Fb");
  });
});

describe("mock istemci ve fixture'lar", () => {
  const mock = createMockClient(0);

  it("analizde altı modelin hepsini zorunlu status alanıyla döner", async () => {
    const result = await mock.analyze(DEMO_PEDIGREE);
    expect(result.modes.map((m) => m.mode)).toEqual([...MODE_CODES]);
    for (const mode of result.modes) {
      expect(["consistent", "inconsistent", "too_complex"]).toContain(mode.status);
      if (mode.status === "inconsistent") expect(mode.violations.length).toBeGreaterThan(0);
    }
  });

  it("tutarlı modellerin sonsalları toplamı 1'dir", () => {
    const total = DEMO_ANALYZE_RESPONSE.modes.reduce((s, m) => s + (m.posterior ?? 0), 0);
    expect(total).toBeCloseTo(1, 9);
  });

  it("demo vakasında AD imkânsız ve gerekçe etkilenmiş kızı gösterir", () => {
    const ad = DEMO_ANALYZE_RESPONSE.modes.find((m) => m.mode === "AD");
    expect(ad?.status).toBe("inconsistent");
    expect(ad?.violations[0]).toMatchObject({ individual: "II-2", related: ["I-1", "I-2"] });
  });

  it("örnek listesi ve tekil örnek tutarlıdır; olmayan örnek 404 verir", async () => {
    const list = await mock.listSamples();
    expect(list.map((s) => s.id)).toEqual(SAMPLE_LIST.samples.map((s) => s.id));
    await expect(mock.getSample(SAMPLE_DETAIL.id)).resolves.toMatchObject({ id: SAMPLE_DETAIL.id });
    await expect(mock.getSample("yok")).rejects.toMatchObject({ status: 404 });
  });

  it("varsayımsal çocuk riski AR'de 1/4'tür", async () => {
    const target = { type: "child", father: "I-1", mother: "I-2" } as const;
    const result = await mock.risk({ pedigree: DEMO_PEDIGREE, target });
    expect(result.target).toEqual(target);
    expect(result.average?.son?.affected).toBeCloseTo(0.25, 9);
    expect(result.average?.daughter?.affected).toBeCloseTo(0.25, 9);
  });
});

describe("soyağacı kaydetme uçları", () => {
  const request = { title: "Deneme", description: "", pedigree: DEMO_PEDIGREE };

  it("kaydetmeyi POST, güncellemeyi PUT ile slug'lı yola gönderir", async () => {
    const calls: { url: string; method: string | undefined; body: unknown }[] = [];
    const client = createHttpClient(async (url, init) => {
      calls.push({ url, method: init?.method, body: init?.body ? JSON.parse(String(init.body)) : null });
      return jsonResponse(init?.method === "POST" ? 201 : 200, {
        slug: "abc/123",
        ...request,
        created_at: "2026-12-14T10:00:00Z",
        updated_at: "2026-12-14T10:00:00Z",
      });
    });
    const saved = await client.savePedigree(request);
    await client.updatePedigree(saved.slug, request);
    await client.getPedigree(saved.slug);
    expect(calls.map((c) => [c.method ?? "GET", c.url])).toEqual([
      ["POST", "/api/pedigrees"],
      ["PUT", "/api/pedigrees/abc%2F123"],
      ["GET", "/api/pedigrees/abc%2F123"],
    ]);
    expect(calls[0]?.body).toEqual(request);
  });

  it("veritabanı yoksa 503 database_unavailable mesajını taşır", async () => {
    const client = createHttpClient(async () =>
      jsonResponse(503, {
        error: { code: "database_unavailable", message: "Veritabanına şu an ulaşılamıyor.", details: {} },
      }),
    );
    await expect(client.savePedigree(request)).rejects.toMatchObject({
      status: 503,
      code: "database_unavailable",
      message: "Veritabanına şu an ulaşılamıyor.",
    });
  });

  it("mock istemci kaydı saklar, günceller; bilinmeyen slug 404 verir", async () => {
    const mock = createMockClient(0);
    const saved = await mock.savePedigree(request);
    const updated = await mock.updatePedigree(saved.slug, { ...request, title: "Yeni" });
    expect(updated.created_at).toBe(saved.created_at);
    await expect(mock.getPedigree(saved.slug)).resolves.toMatchObject({ title: "Yeni" });
    await expect(mock.getPedigree("yok")).rejects.toMatchObject({ status: 404 });
  });
});

describe("rulet", () => {
  it("ruleti seçilen çift ve seed'le POST eder", async () => {
    let body: unknown = null;
    let url = "";
    const client = createHttpClient(async (u, init) => {
      url = u;
      body = JSON.parse(String(init?.body));
      return jsonResponse(200, DEMO_ROULETTE);
    });
    const result = await client.roulette({ pedigree: DEMO_PEDIGREE, father: "I-1", mother: "I-2", n: 20, seed: 42 });
    expect(url).toBe("/api/roulette");
    expect(body).toMatchObject({ father: "I-1", mother: "I-2", n: 20, seed: 42 });
    expect(result.children).toHaveLength(20);
  });

  it("örnek yanıtta kümülatif oran ve etkilenen sayısı tutarlı", () => {
    let affected = 0;
    DEMO_ROULETTE.children.forEach((child, i) => {
      if (child.affected) affected += 1;
      expect(child.affected_ratio).toBeCloseTo(affected / (i + 1), 9);
    });
    expect(DEMO_ROULETTE.affected_count).toBe(affected);
  });

  it("mock istemci istenen sayıda çocuk üretir ve seed'i yansıtır", async () => {
    const mock = createMockClient(0);
    const result = await mock.roulette({ pedigree: DEMO_PEDIGREE, father: "I-1", mother: "I-2", n: 100, seed: 7 });
    expect(result.children).toHaveLength(100);
    expect(result.n).toBe(100);
    expect(result.seed).toBe(7);
    expect(result.children.at(-1)?.affected_ratio).toBeCloseTo(result.affected_count / 100, 9);
  });
});

describe("keysToIds", () => {
  it("ihlal anahtarlarını editör kimliklerine çevirir, bilinmeyeni atlar", () => {
    const { keyToId } = toApiPedigree(family());
    expect(keysToIds(["II-1", "I-1", "IX-9"], keyToId)).toEqual(["p3", "p1"]);
  });
});
