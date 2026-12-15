import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { PedigreeChart } from "../components/PedigreeChart";
import { addChild, addFounder, addSpouse } from "../pedigree/editor";
import { EMPTY_PEDIGREE, type Pedigree } from "../pedigree/types";
import { buildSvgDocument, exportFileName, pickChartRules } from "./svgDocument";

function family(): Pedigree {
  const steps = [
    (p: Pedigree) => addFounder(p, "M"),
    (p: Pedigree) => addSpouse(p, "p1"),
    (p: Pedigree) => addChild(p, "p1", "F"),
  ];
  return steps.reduce((p, step) => {
    const r = step(p);
    if (!r.ok) throw new Error(r.error);
    return r.pedigree;
  }, EMPTY_PEDIGREE);
}

describe("pickChartRules", () => {
  it("çizim kurallarını alır, seçim ve odak kurallarını atar", () => {
    const css = pickChartRules([
      { selector: ".symbol", text: ".symbol { stroke: #000; }" },
      { selector: ".symbol--affected", text: ".symbol--affected { fill: #000; }" },
      { selector: ".pedigree-node--selected .symbol", text: "SEÇİM" },
      { selector: ".pedigree-node:focus-visible .symbol", text: "ODAK" },
      { selector: ".mode-card", text: "ALAKASIZ" },
      { selector: ".symbol__unknown", text: ".symbol__unknown { fill: gray; }" },
      { selector: ".symbol-legend", text: "BENZER-AD" },
    ]);
    expect(css).toContain(".symbol__unknown");
    expect(css).not.toContain("BENZER-AD");
    expect(css).toContain(".symbol { stroke: #000; }");
    expect(css).toContain(".symbol--affected");
    expect(css).not.toMatch(/SEÇİM|ODAK|ALAKASIZ/);
  });
});

describe("buildSvgDocument", () => {
  it("gerçek çizimden bağımsız, stilli bir SVG belgesi üretir", () => {
    const markup = renderToStaticMarkup(
      createElement(PedigreeChart, { pedigree: family(), selectedId: null, onSelect: () => {} }),
    );
    const svg = buildSvgDocument(markup, ".symbol { stroke: #000; }", '"Segoe UI", sans-serif');
    expect(svg.startsWith('<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg"')).toBe(true);
    expect(svg).toContain("<style><![CDATA[.symbol { stroke: #000; }]]></style>");
    expect(svg).toContain("font-family: 'Segoe UI', sans-serif");
    expect(svg).toContain("II-1");
    expect(svg).not.toContain("pedigree-node--selected");
    expect(svg.trimEnd().endsWith("</svg>")).toBe(true);
  });

  it("etiketteki XML'de geçersiz kontrol karakterlerini atar ve CSS'teki ]]> dizisini korur", () => {
    const svg = buildSvgDocument('<svg width="1"><text>A\u000BB</text></svg>', "a]]>b", "serif");
    expect(svg).toContain("<text>AB</text>");
    expect(svg).toContain("a]]]]><![CDATA[>b");
  });

  it("svg olmayan işaretlemeyi reddeder", () => {
    expect(() => buildSvgDocument("<div></div>", "", "serif")).toThrow();
  });
});

describe("exportFileName", () => {
  it("tarihli dosya adı üretir", () => {
    expect(exportFileName("png", new Date(2026, 11, 4))).toBe("soyagaci-2026-12-04.png");
  });
});
