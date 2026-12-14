// Soyağacı çiziminin bağımsız bir SVG dosyasına dönüştürülmesi (saf dizge işlemleri, testli).
// Sayfadaki çizim stillerini CSS sınıflarından alır; dosya tek başına açıldığında da aynı
// görünsün diye ilgili kurallar SVG'nin içine <style> olarak gömülür.

/** Dışa aktarılan çizimde gereken sınıflar; seçim/odak/vurgu kuralları bilerek dışarıda. */
const CHART_SELECTOR = /\.(pedigree-lines|symbol|generation-label|node-label|node-position)\b/;
const INTERACTIVE_SELECTOR = /:focus|:hover|--selected|--violation|--related|pedigree-node\b/;

/** CSS kural metinlerinden çizime ait olanları seçer. */
export function pickChartRules(rules: readonly { selector: string; text: string }[]): string {
  return rules
    .filter((r) => CHART_SELECTOR.test(r.selector) && !INTERACTIVE_SELECTOR.test(r.selector))
    .map((r) => r.text)
    .join("\n");
}

const escapeCss = (css: string) => css.replace(/<\/style/gi, "<\\/style");

/**
 * React'in ürettiği `<svg ...>` işaretlemesini bağımsız bir SVG belgesine çevirir:
 * XML ad alanı, gömülü stil, yazı tipi ve beyaz arka plan eklenir.
 */
export function buildSvgDocument(markup: string, css: string, fontFamily: string): string {
  const open = markup.indexOf(">");
  if (!markup.startsWith("<svg") || open < 0) throw new Error("Beklenen bir <svg> işaretlemesi.");
  const head = markup.slice(0, open).replace(/^<svg/, '<svg xmlns="http://www.w3.org/2000/svg"');
  const font = fontFamily.replace(/"/g, "'");
  return (
    `<?xml version="1.0" encoding="UTF-8"?>\n` +
    `${head} style="font-family: ${font}">` +
    `<style>${escapeCss(css)}</style>` +
    `<rect width="100%" height="100%" fill="#ffffff"/>` +
    markup.slice(open + 1)
  );
}

/** ör. soyagaci-2026-12-14.svg */
export function exportFileName(extension: "svg" | "png", date: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `soyagaci-${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}.${extension}`;
}
