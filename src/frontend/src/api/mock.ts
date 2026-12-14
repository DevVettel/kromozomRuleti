// Backend olmadan arayüzü geliştirmek için sahte istemci (VITE_API_MOCK=true).
// Soyağacından bağımsız olarak backend'in örnek yanıtlarını döner; gerçek hesap yapmaz.

import { ApiError, type ApiClient } from "./client";
import {
  DEMO_ANALYZE_RESPONSE,
  DEMO_CHILD_RISK,
  DEMO_INDIVIDUAL_RISK,
  DEMO_PEDIGREE,
  SAMPLE_DETAIL,
  SAMPLE_LIST,
} from "./fixtures";
import type { Sample } from "./types";

const delay = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

/** Mock'ta ayrıntısı olan örnekler: hemofili (fixture) ve kistik fibrozis (analiz isteği). */
function mockSample(id: string): Sample | undefined {
  if (id === SAMPLE_DETAIL.id) return SAMPLE_DETAIL;
  const summary = SAMPLE_LIST.samples.find((s) => s.id === id);
  if (summary?.expected_mode !== "AR") return undefined;
  return { ...summary, pedigree: DEMO_PEDIGREE, risk_parents: ["I-1", "I-2"] };
}

export function createMockClient(latencyMs = 300): ApiClient {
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
  };
}
