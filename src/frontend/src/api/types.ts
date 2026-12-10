// Backend sözleşmesinin TypeScript karşılığı. İstek modelleri `core/models.py` (PR #2) ile,
// analiz yanıtı `docs/02_ARCHITECTURE.md` → API Özeti ile birebirdir. Risk ve örnek
// yanıtları #12'de sabitlenene kadar ÖNERİ'dir; değişirse yalnızca bu dosya ve mock güncellenir.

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
  /** İhlalin bağlandığı bireyin anahtarı. */
  readonly individual: string;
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
  readonly status: ModeStatus;
  /** [0, 1] aralığında sonsal olasılık. */
  readonly posterior: number;
  readonly violations: readonly Violation[];
}

export interface AnalyzeResponse {
  readonly modes: readonly ModeResult[];
  readonly best_mode: ModeCode | null;
  readonly params: AnalysisParams;
  readonly elapsed_ms: number;
}

// ---- POST /api/risk (öneri, #12) ----

export type RiskTarget =
  | { readonly kind: "individual"; readonly key: string }
  | { readonly kind: "child"; readonly father: string; readonly mother: string };

export interface RiskRequest {
  readonly pedigree: ApiPedigree;
  readonly target: RiskTarget;
}

export interface RiskEstimate {
  /** P(etkilenmiş), [0, 1]. */
  readonly affected: number;
  /** P(taşıyıcı), [0, 1]: hastalık aleli taşıyan ama etkilenmemiş. */
  readonly carrier: number;
}

export interface ModeRisk {
  readonly mode: ModeCode;
  readonly status: ModeStatus;
  readonly posterior: number;
  /** Model tutarsızsa `null`. */
  readonly risk: RiskEstimate | null;
}

export interface RiskBreakdown {
  readonly by_mode: readonly ModeRisk[];
  /** Σ_model P(model | F) · risk_model */
  readonly averaged: RiskEstimate;
}

export type RiskResponse =
  | ({ readonly kind: "individual"; readonly key: string } & RiskBreakdown)
  | {
      readonly kind: "child";
      readonly father: string;
      readonly mother: string;
      readonly son: RiskBreakdown;
      readonly daughter: RiskBreakdown;
    };

// ---- GET /api/samples (öneri, #12) ----

export interface SampleSummary {
  readonly id: string;
  readonly title: string;
  readonly mode: ModeCode;
  readonly description: string;
}

export interface Sample extends SampleSummary {
  readonly pedigree: ApiPedigree;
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
