// Alel frekansı ve penetrans kaydırıcılarının ölçekleri. Backend aralıkları:
// allele_freq ∈ (0, 0.5], penetrance ∈ (0, 1] (core/models.py → AnalysisParams).

export const MIN_ALLELE_FREQ = 0.0001;
export const MAX_ALLELE_FREQ = 0.5;
export const MIN_PENETRANCE = 0.05;
export const MAX_PENETRANCE = 1;

/** q birkaç büyüklük mertebesine yayıldığı için kaydırıcı log10(q) üzerinde çalışır. */
export const MIN_FREQ_EXPONENT = Math.log10(MIN_ALLELE_FREQ);
export const MAX_FREQ_EXPONENT = Math.log10(MAX_ALLELE_FREQ);

/** Kaydırıcı konumundan q: iki anlamlı basamağa yuvarlanır ve aralığa kırpılır. */
export function freqFromExponent(exponent: number): number {
  const q = Number((10 ** exponent).toPrecision(2));
  return Math.min(MAX_ALLELE_FREQ, Math.max(MIN_ALLELE_FREQ, q));
}

export function exponentFromFreq(q: number): number {
  return Math.log10(Math.min(MAX_ALLELE_FREQ, Math.max(MIN_ALLELE_FREQ, q)));
}

const decimal = new Intl.NumberFormat("tr-TR", { maximumSignificantDigits: 2 });

/** "0,01 (yaklaşık 1/100)" biçiminde okunur gösterim. */
export function describeFreq(q: number): string {
  return `${decimal.format(q)} (yaklaşık 1/${Math.round(1 / q).toLocaleString("tr-TR")})`;
}
