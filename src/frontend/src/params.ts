// Alel frekansı ve penetrans kaydırıcılarının ölçekleri. Backend aralıkları:
// allele_freq ∈ (0, 0.5], penetrance ∈ (0, 1] (core/models.py → AnalysisParams).

export const MIN_ALLELE_FREQ = 0.0001;
export const MAX_ALLELE_FREQ = 0.5;
export const MIN_PENETRANCE = 0.05;
export const MAX_PENETRANCE = 1;

// q birkaç büyüklük mertebesine yayıldığı için kaydırıcı log10(q) üzerinde, 0,05'lik adımlarla
// çalışır. Kaydırıcının değeri tam sayı adım indeksidir: ondalık min/max/step kullanılınca tarayıcı
// kayan nokta hatasıyla son adımı kaçırıyor ve q = 0,5 seçilemiyordu.
const FREQ_STEP = 0.05;
const MAX_FREQ_EXPONENT = Math.log10(MAX_ALLELE_FREQ);
/** Son indeks q = 0,5'e, 0 indeksi (kırpılarak) q = 0,0001'e karşılık gelir. */
export const FREQ_STEPS = Math.ceil((MAX_FREQ_EXPONENT - Math.log10(MIN_ALLELE_FREQ)) / FREQ_STEP);

/** Kaydırıcı indeksinden q: iki anlamlı basamağa yuvarlanır ve aralığa kırpılır. */
export function freqFromStep(step: number): number {
  const exponent = MAX_FREQ_EXPONENT - (FREQ_STEPS - step) * FREQ_STEP;
  const q = Number((10 ** exponent).toPrecision(2));
  return Math.min(MAX_ALLELE_FREQ, Math.max(MIN_ALLELE_FREQ, q));
}

/** q'ya en yakın kaydırıcı indeksi. */
export function stepFromFreq(q: number): number {
  const exponent = Math.log10(Math.min(MAX_ALLELE_FREQ, Math.max(MIN_ALLELE_FREQ, q)));
  return Math.min(FREQ_STEPS, Math.max(0, Math.round(FREQ_STEPS - (MAX_FREQ_EXPONENT - exponent) / FREQ_STEP)));
}

const decimal = new Intl.NumberFormat("tr-TR", { maximumSignificantDigits: 2 });

/** "0,01 (yaklaşık 1/100)" biçiminde okunur gösterim. */
export function describeFreq(q: number): string {
  return `${decimal.format(q)} (yaklaşık 1/${Math.round(1 / q).toLocaleString("tr-TR")})`;
}
