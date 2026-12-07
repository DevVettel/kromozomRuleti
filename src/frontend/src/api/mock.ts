// Backend uçları (#16) hazır olana kadar arayüzü geliştirmek için sahte istemci.
// Soyağacından bağımsız olarak hep aynı demo yanıtlarını döner; gerçek hesap yapmaz.

import { ApiError, type ApiClient } from "./client";
import {
  DEMO_ANALYZE_RESPONSE,
  DEMO_CHILD_RISK,
  DEMO_PARENT_RISK,
  SAMPLES,
} from "./fixtures";

const delay = (ms: number) => new Promise<void>((resolve) => setTimeout(resolve, ms));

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
    async risk({ target }) {
      await delay(latencyMs);
      if (target.kind === "individual") {
        return { kind: "individual", key: target.key, ...DEMO_PARENT_RISK };
      }
      return {
        kind: "child",
        father: target.father,
        mother: target.mother,
        son: DEMO_CHILD_RISK,
        daughter: DEMO_CHILD_RISK,
      };
    },
    async listSamples() {
      await delay(latencyMs);
      return SAMPLES.map(({ id, title, mode, description }) => ({ id, title, mode, description }));
    },
    async getSample(id) {
      await delay(latencyMs);
      const sample = SAMPLES.find((s) => s.id === id);
      if (!sample) throw new ApiError(404, "sample_not_found", "Örnek bulunamadı.");
      return sample;
    },
  };
}
