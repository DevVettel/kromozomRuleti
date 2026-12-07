// Mock istemcinin örnek verisi. Backend fixture'ları (#12, `tests/fixtures/`) gelince bu dosya
// onlarla değiştirilir. Sayılar elle hesaplandı; genetik motorun çıktısı DEĞİLDİR.

import type { AnalyzeResponse, RiskBreakdown, Sample } from "./types";

/** Demo vakası: etkilenmemiş iki ebeveyn (I-1, I-2), etkilenmiş kız (II-1). */
export const DEMO_AR_SAMPLE: Sample = {
  id: "ar-demo",
  title: "Etkilenmemiş ebeveynlerin etkilenmiş kızı",
  mode: "AR",
  description: "İki taşıyıcı ebeveyn, etkilenmiş bir kız (ör. kistik fibrozis). Klasik AR örüntüsü.",
  pedigree: {
    individuals: [
      { key: "I-1", label: null, sex: "M", phenotype: "unaffected", father: null, mother: null },
      { key: "I-2", label: null, sex: "F", phenotype: "unaffected", father: null, mother: null },
      { key: "II-1", label: null, sex: "F", phenotype: "affected", father: "I-1", mother: "I-2" },
    ],
    params: { allele_freq: 0.01, penetrance: 1.0 },
  },
};

/** Hemofili benzeri XLR vakası: etkilenmiş baba, taşıyıcı kız, etkilenmiş torun. */
export const XLR_SAMPLE: Sample = {
  id: "xlr-hemofili",
  title: "Hemofili: etkilenmiş dede, etkilenmiş torun",
  mode: "XLR",
  description: "Etkilenmiş erkek özelliği kızı aracılığıyla oğluna aktarır; kız taşıyıcıdır.",
  pedigree: {
    individuals: [
      { key: "I-1", label: null, sex: "M", phenotype: "affected", father: null, mother: null },
      { key: "I-2", label: null, sex: "F", phenotype: "unaffected", father: null, mother: null },
      { key: "II-1", label: null, sex: "F", phenotype: "unaffected", father: "I-1", mother: "I-2" },
      { key: "II-2", label: null, sex: "M", phenotype: "unaffected", father: null, mother: null },
      { key: "III-1", label: null, sex: "M", phenotype: "affected", father: "II-2", mother: "II-1" },
    ],
    params: { allele_freq: 0.01, penetrance: 1.0 },
  },
};

export const SAMPLES: readonly Sample[] = [DEMO_AR_SAMPLE, XLR_SAMPLE];

const affectedChildViolation = (rule: string, message: string) => ({
  individual: "II-1",
  related: ["I-1", "I-2"],
  rule,
  message,
});

/** DEMO_AR_SAMPLE için beklenen analiz: AR dışındaki tüm modeller imkânsız. */
export const DEMO_ANALYZE_RESPONSE: AnalyzeResponse = {
  modes: [
    {
      mode: "AD",
      status: "inconsistent",
      posterior: 0,
      violations: [
        affectedChildViolation(
          "affected_child_needs_affected_parent",
          "II-1 etkilenmiş, ancak ebeveynleri I-1 ve I-2 etkilenmemiş. Tam penetransla etkilenmemiş bir ebeveyn D aleli taşıyamaz.",
        ),
      ],
    },
    { mode: "AR", status: "consistent", posterior: 1, violations: [] },
    {
      mode: "XLD",
      status: "inconsistent",
      posterior: 0,
      violations: [
        affectedChildViolation(
          "affected_child_needs_affected_parent",
          "II-1 etkilenmiş, ancak ebeveynleri I-1 ve I-2 etkilenmemiş. XLD'de etkilenmiş çocuğun en az bir ebeveyni etkilenmiş olmalı.",
        ),
      ],
    },
    {
      mode: "XLR",
      status: "inconsistent",
      posterior: 0,
      violations: [
        {
          individual: "II-1",
          related: ["I-1"],
          rule: "affected_daughter_needs_affected_father",
          message:
            "II-1 etkilenmiş bir kız, ancak babası I-1 etkilenmemiş. XLR'de kız ancak babası etkilenmişse etkilenebilir.",
        },
      ],
    },
    {
      mode: "YL",
      status: "inconsistent",
      posterior: 0,
      violations: [
        {
          individual: "II-1",
          related: [],
          rule: "female_cannot_be_affected",
          message: "II-1 kadın ve etkilenmiş. Y'ye bağlı kalıtımda kadınlar etkilenemez.",
        },
      ],
    },
    {
      mode: "MT",
      status: "inconsistent",
      posterior: 0,
      violations: [
        {
          individual: "II-1",
          related: ["I-2"],
          rule: "affected_child_needs_affected_mother",
          message:
            "II-1 etkilenmiş, ancak annesi I-2 etkilenmemiş. Mitokondri yalnızca anneden aktarılır.",
        },
      ],
    },
  ],
  best_mode: "AR",
  params: { allele_freq: 0.01, penetrance: 1.0 },
  elapsed_ms: 4,
};

const onlyAr = (affected: number, carrier: number): RiskBreakdown => ({
  by_mode: DEMO_ANALYZE_RESPONSE.modes.map((m) => ({
    mode: m.mode,
    status: m.status,
    posterior: m.posterior,
    risk: m.mode === "AR" ? { affected, carrier } : null,
  })),
  averaged: { affected, carrier },
});

/** AR altında Dd × Dd ebeveynlerin bir sonraki çocuğu: 1/4 etkilenmiş, 1/2 taşıyıcı. */
export const DEMO_CHILD_RISK: RiskBreakdown = onlyAr(0.25, 0.5);

/** AR altında etkilenmemiş bir ebeveyn (kesin Dd): etkilenmemiş, taşıyıcı olasılığı 1. */
export const DEMO_PARENT_RISK: RiskBreakdown = onlyAr(0, 1);
