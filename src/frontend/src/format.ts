const percent = new Intl.NumberFormat("tr-TR", { style: "percent", maximumFractionDigits: 1 });

/** [0, 1] aralığındaki olasılığı Türkçe yüzdeye çevirir (CLAUDE.md §3.5: çeviri frontend'in işi). */
export function formatPercent(probability: number): string {
  const p = Math.min(1, Math.max(0, probability));
  // Sıfır olmayan çok küçük olasılık "%0" görünüp "imkânsız" sanılmasın.
  if (p > 0 && p < 0.001) return `<${percent.format(0.001)}`;
  return percent.format(p);
}
