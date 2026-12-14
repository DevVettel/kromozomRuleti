// Backend olmadan arayüzü geliştirmek için sahte istemci (VITE_API_MOCK=true).
// Soyağacından bağımsız olarak backend'in örnek yanıtlarını döner; gerçek hesap yapmaz.

import { ApiError, type ApiClient } from "./client";
import {
  DEMO_ANALYZE_RESPONSE,
  DEMO_CHILD_RISK,
  DEMO_INDIVIDUAL_RISK,
  DEMO_PEDIGREE,
  DEMO_ROULETTE,
  SAMPLE_DETAIL,
  SAMPLE_LIST,
} from "./fixtures";
import type { Sample, SavePedigreeRequest, StoredPedigree } from "./types";

const delay = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/** Mock'ta ayrıntısı olan örnekler: hemofili (fixture) ve kistik fibrozis (analiz isteği). */
function mockSample(id: string): Sample | undefined {
  if (id === SAMPLE_DETAIL.id) return SAMPLE_DETAIL;
  const summary = SAMPLE_LIST.samples.find((s) => s.id === id);
  if (summary?.expected_mode !== "AR") return undefined;
  return { ...summary, pedigree: DEMO_PEDIGREE, risk_parents: ["I-1", "I-2"] };
}

export function createMockClient(latencyMs = 300): ApiClient {
  // Kayıtlar yalnızca bu sekmenin belleğinde yaşar; sayfa yenilenince kaybolur.
  const stored = new Map<string, StoredPedigree>();
  let nextSlug = 1;
  const notFound = (slug: string) =>
    new ApiError(404, "not_found", `'${slug}' bağlantılı soyağacı bulunamadı.`);
  const store = (slug: string, req: SavePedigreeRequest, createdAt?: string): StoredPedigree => {
    const now = new Date().toISOString();
    const record = { slug, ...req, created_at: createdAt ?? now, updated_at: now };
    stored.set(slug, record);
    return record;
  };

  return {
    async health() {
      await delay(latencyMs);
      return { status: "ok", version: "mock", environment: "mock", database: "not_configured" };
    },
    async analyze(pedigree) {
      await delay(latencyMs);
      return { ...DEMO_ANALYZE_RESPONSE, params: pedigree.params };
    },
    async risk({ pedigree, target }) {
      await delay(latencyMs);
      const base = target.type === "individual" ? DEMO_INDIVIDUAL_RISK : DEMO_CHILD_RISK;
      return { ...base, target, params: pedigree.params };
    },
    async roulette({ pedigree, father, mother, n, seed }) {
      await delay(latencyMs);
      // Örnek yanıttaki çocuklar n'e kadar tekrarlanır; oranlar yeniden toplanır. Gerçek örnekleme değildir.
      let affected = 0;
      const children = Array.from({ length: n }, (_, i) => {
        const child = DEMO_ROULETTE.children[i % DEMO_ROULETTE.children.length]!;
        if (child.affected) affected += 1;
        return { ...child, affected_ratio: affected / (i + 1) };
      });
      return {
        ...DEMO_ROULETTE,
        father: { ...DEMO_ROULETTE.father, key: father },
        mother: { ...DEMO_ROULETTE.mother, key: mother },
        children,
        affected_count: affected,
        n,
        seed: seed ?? DEMO_ROULETTE.seed,
        params: pedigree.params,
      };
    },
    async listSamples() {
      await delay(latencyMs);
      return SAMPLE_LIST.samples;
    },
    async getSample(id) {
      await delay(latencyMs);
      const sample = mockSample(id);
      if (!sample) throw new ApiError(404, "not_found", `'${id}' kimlikli örnek bulunamadı.`);
      return sample;
    },
    async savePedigree(req) {
      await delay(latencyMs);
      return store(`mock${String(nextSlug++).padStart(8, "0")}`, req);
    },
    async getPedigree(slug) {
      await delay(latencyMs);
      const record = stored.get(slug);
      if (!record) throw notFound(slug);
      return record;
    },
    async updatePedigree(slug, req) {
      await delay(latencyMs);
      const record = stored.get(slug);
      if (!record) throw notFound(slug);
      return store(slug, req, record.created_at);
    },
  };
}
