// Tarayıcıya özgü dışa aktarma adımları: stil toplama, PNG'ye çizme, dosya indirme.
// Saf kısımlar svgDocument.ts'tedir; bunlar DOM gerektirdiği için tarayıcıda denenir.

import { createElement } from "react";
import { PedigreeChart } from "../components/PedigreeChart";
import { layoutPedigree } from "../layout/layout";
import type { Pedigree } from "../pedigree/types";
import { buildSvgDocument, exportFileName, pickChartRules } from "./svgDocument";

/** PNG çözünürlüğü: ekrandaki boyutun iki katı (sunum ve rapor için net). */
const PNG_SCALE = 2;

function pageRules(): { selector: string; text: string }[] {
  const rules: { selector: string; text: string }[] = [];
  for (const sheet of Array.from(document.styleSheets)) {
    let list: CSSRuleList;
    try {
      list = sheet.cssRules;
    } catch {
      continue; // Başka kökenden gelen stil sayfası okunamaz; çizim stilleri bizim CSS'imizde.
    }
    for (const rule of Array.from(list)) {
      if (rule instanceof CSSStyleRule) rules.push({ selector: rule.selectorText, text: rule.cssText });
    }
  }
  return rules;
}

/** Seçim ve vurgu olmadan, temiz bir çizimin SVG belgesi. */
export async function pedigreeSvg(pedigree: Pedigree): Promise<{ svg: string; width: number; height: number }> {
  // Sunucu tarafı işleyici yalnızca dışa aktarırken yüklenir; ana paketi büyütmez.
  const { renderToStaticMarkup } = await import("react-dom/server");
  const { width, height } = layoutPedigree(pedigree);
  const markup = renderToStaticMarkup(
    createElement(PedigreeChart, { pedigree, selectedId: null, onSelect: () => {} }),
  );
  const font = getComputedStyle(document.documentElement).fontFamily;
  return { svg: buildSvgDocument(markup, pickChartRules(pageRules()), font), width, height };
}

function download(blob: Blob, fileName: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = fileName;
  document.body.append(link);
  link.click();
  link.remove();
  // İndirme başlasın diye bağlantı hemen geri alınmaz.
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export async function downloadSvg(pedigree: Pedigree) {
  const { svg } = await pedigreeSvg(pedigree);
  download(new Blob([svg], { type: "image/svg+xml" }), exportFileName("svg", new Date()));
}

export async function downloadPng(pedigree: Pedigree) {
  const { svg, width, height } = await pedigreeSvg(pedigree);
  const url = URL.createObjectURL(new Blob([svg], { type: "image/svg+xml" }));
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    const canvas = document.createElement("canvas");
    canvas.width = Math.ceil(width * PNG_SCALE);
    canvas.height = Math.ceil(height * PNG_SCALE);
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Tarayıcı PNG çizimini desteklemiyor.");
    context.scale(PNG_SCALE, PNG_SCALE);
    context.drawImage(image, 0, 0, width, height);
    const blob = await new Promise<Blob | null>((resolve) => canvas.toBlob(resolve, "image/png"));
    if (!blob) throw new Error("PNG oluşturulamadı.");
    download(blob, exportFileName("png", new Date()));
  } finally {
    URL.revokeObjectURL(url);
  }
}
