// Backend sözleşmesinin TypeScript karşılığı: `src/backend/app/api/schemas.py` ve
// `docs/02_ARCHITECTURE.md` → API Özeti ile birebirdir. Örnek yanıtlar `tests/fixtures/`
// altındadır; bu dosya değişirse `npm run fixtures:sync` ve `contract.test.ts` de güncellenir.

import type { Phenotype, Sex } from "../pedigree/types";

export const MODE_CODES = ["AD", "AR", "XLD", "XLR", "YL", "MT"] as const;
export type ModeCode = (typeof MODE_CODES)[number];

export interface AnalysisParams {
  readonly allele_freq: number;
  readonly penetrance: number;
}

export const DEFAULT_PARAMS: AnalysisParams = { allele_freq: 0.01, penetrance: 1.0 };

export interface ApiIndividual {
  readonly key: string;
  readonly label: string | null;
  readonly sex: Sex;
  readonly phenotype: Phenotype;
  readonly father: string | null;
  readonly mother: string | null;
}

export interface ApiPedigree {
  readonly individuals: readonly ApiIndividual[];
  readonly params: AnalysisParams;
}

// ---- POST /api/analyze ----

export interface Violation {
  /** İhlalin bağlandığı bireyin anahtarı; çelişki tek bireye bağlanamıyorsa `null`. */
  readonly individual: string | null;
  /** İhlalde rol oynayan diğer bireyler (ör. ebeveynler). */
  readonly related: readonly string[];
  readonly rule: string;
  /** Türkçe gerekçe. */
  readonly message: string;
}

/** ADR-05: imkânsız model hata değil sonuçtur; `status` her zaman okunmalı. */
export type ModeStatus = "consistent" | "inconsistent" | "too_complex";

export interface ModeResult {
  readonly mode: ModeCode;
  /** Modelin Türkçe adı. */
  readonly name: string;
  readonly status: ModeStatus;
  /** [0, 1] aralığında sonsal olasılık; `too_complex` modelde `null`. */
  readonly posterior: number | null;
  readonly violations: readonly Violation[];
}

export interface AnalyzeResponse {
  readonly modes: readonly ModeResult[];
  readonly best_mode: ModeCode | null;
  readonly params: AnalysisParams;
  readonly elapsed_ms: number;
}

// ---- POST /api/risk ----

export type RiskTarget =
  | { readonly type: "individual"; readonly key: string }
  | { readonly type: "child"; readonly father: string; readonly mother: string };

export interface RiskRequest {
  readonly pedigree: ApiPedigree;
  readonly target: RiskTarget;
}

export interface GenotypeProbability {
  readonly genotype: string;
  /** Kullanıcıya gösterilecek yazım (ör. "XᴴXʰ"). */
  readonly display: string;
  readonly probability: number;
}

export interface RiskEstimate {
  /** P(etkilenmiş), [0, 1]. */
  readonly affected: number;
  /** P(taşıyıcı), [0, 1]: hastalık aleli taşıyan ama etkilenmemiş. */
  readonly carrier: number;
  /** Model ortalamasında boştur. */
  readonly genotypes: readonly GenotypeProbability[];
}

/** Birey hedefinde `individual`, çocuk hedefinde `son` ve `daughter` doludur. */
export interface Estimates {
  readonly individual: RiskEstimate | null;
  readonly son: RiskEstimate | null;
  readonly daughter: RiskEstimate | null;
}

export type EstimateSlot = keyof Estimates;

export interface ModeRisk {
  readonly mode: ModeCode;
  readonly status: ModeStatus;
  readonly posterior: number | null;
  /** Yalnızca tutarlı modellerde dolu. */
  readonly estimates: Estimates | null;
}

export interface RiskResponse {
  readonly target: RiskTarget;
  readonly modes: readonly ModeRisk[];
  /** Σ_model P(model | F) · risk_model; hiçbir model tutarlı değilse `null`. */
  readonly average: Estimates | null;
  readonly params: AnalysisParams;
  readonly elapsed_ms: number;
}

// ---- GET /api/samples, GET /api/samples/{id} ----

export interface SampleSummary {
  readonly id: string;
  readonly title: string;
  readonly condition: string;
  readonly description: string;
  readonly expected_mode: ModeCode;
  readonly individual_count: number;
}

export interface SampleListResponse {
  readonly samples: readonly SampleSummary[];
}

export interface Sample extends SampleSummary {
  readonly pedigree: ApiPedigree;
  /** Risk panelinde önerilecek (baba, anne) çifti. */
  readonly risk_parents: readonly [string, string];
}

// ---- POST /api/roulette ----

export const MAX_ROULETTE_CHILDREN = 10_000;
/** Seed JavaScript'in güvenli tam sayı aralığında kalsın diye backend 31 bitle sınırlar. */
export const MAX_SEED = 2 ** 31 - 1;

export interface RouletteRequest {
  readonly pedigree: ApiPedigree;
  readonly father: string;
  readonly mother: string;
  /** Verilmezse sonsalı en yüksek tutarlı model kullanılır. */
  readonly mode?: ModeCode;
  /** 1–10.000 */
  readonly n: number;
  /** Verilmezse sunucu üretir ve yanıtta döner. */
  readonly seed?: number;
}

export interface DrawnParent {
  readonly key: string;
  readonly genotype: string;
  readonly display: string;
}

export interface SimulatedChild {
  readonly sex: "M" | "F";
  readonly genotype: string;
  readonly display: string;
  readonly affected: boolean;
  /** Bu çocuk dahil o ana kadarki gözlenen etkilenme oranı, [0, 1]. */
  readonly affected_ratio: number;
}

export interface RouletteResponse {
  readonly mode: ModeCode;
  /** Ebeveyn genotipleri sonsaldan bir kez çekilir; tüm kardeşler bu çiftten üretilir. */
  readonly father: DrawnParent;
  readonly mother: DrawnParent;
  /** Çekilen çift için bir çocuğun etkilenme olasılığı, [0, 1]. */
  readonly expected_affected: number;
  readonly affected_count: number;
  readonly children: readonly SimulatedChild[];
  readonly seed: number;
  readonly n: number;
  readonly params: AnalysisParams;
  readonly elapsed_ms: number;
}

// ---- /api/pedigrees ----

/** POST ve PUT gövdesi. `title` 1–80, `description` en çok 500 karakter. */
export interface SavePedigreeRequest {
  readonly title: string;
  readonly description: string;
  readonly pedigree: ApiPedigree;
}

export const MAX_TITLE_LENGTH = 80;
export const MAX_DESCRIPTION_LENGTH = 500;

/** Kaydın kendisi; `slug` paylaşım bağlantısının tek anahtarıdır. */
export interface StoredPedigree {
  readonly slug: string;
  readonly title: string;
  readonly description: string;
  readonly pedigree: ApiPedigree;
  /** ISO-8601 zaman damgaları. */
  readonly created_at: string;
  readonly updated_at: string;
}

// ---- GET /health ----

export interface HealthResponse {
  // "degraded" yalnızca 503 gövdesinde gelir: veritabanına ulaşılamıyor.
  readonly status: "ok" | "degraded";
  readonly version: string;
  readonly environment: string;
  readonly database: "ok" | "unavailable" | "not_configured";
}

// ---- Ortak hata gövdesi ----

export interface ApiErrorBody {
  readonly error: {
    readonly code: string;
    readonly message: string;
    readonly details?: unknown;
  };
}
