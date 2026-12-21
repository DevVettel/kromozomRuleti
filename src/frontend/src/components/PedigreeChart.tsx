import { useMemo, type KeyboardEvent, type ReactElement } from "react";
import {
  GENERATION_SPACING,
  PedigreeCycleError,
  layoutPedigree,
  type LayoutNode,
  type PedigreeLayout,
} from "../layout/layout";
import { toRoman } from "../layout/roman";
import { displayName } from "../pedigree/names";
import type { Individual, Pedigree } from "../pedigree/types";

/** Sembolün yarı genişliği (piksel). */
const HALF = 20;

const SEX_TEXT = { M: "erkek", F: "kadın", U: "cinsiyeti bilinmiyor" } as const;
const PHENOTYPE_TEXT = {
  affected: "etkilenmiş",
  unaffected: "etkilenmemiş",
  unknown: "fenotipi bilinmiyor",
} as const;

interface PedigreeChartProps {
  readonly pedigree: Pedigree;
  readonly selectedId: string | null;
  readonly onSelect: (id: string | null) => void;
  readonly highlight?: ChartHighlight;
}

/** Analiz panelinden gelen vurgulama: ihlalin bireyi kırmızı, ilgili bireyler turuncu. */
export interface ChartHighlight {
  readonly primary: readonly string[];
  readonly related: readonly string[];
}

function PedigreeSymbol({ individual, x, y }: { individual: Individual; x: number; y: number }) {
  const className = `symbol symbol--${individual.phenotype}`;
  // Standart soyağacı sembolleri: kare erkek, daire kadın, eşkenar dörtgen bilinmeyen cinsiyet.
  let shape: ReactElement;
  if (individual.sex === "M") {
    shape = <rect className={className} x={x - HALF} y={y - HALF} width={2 * HALF} height={2 * HALF} />;
  } else if (individual.sex === "F") {
    shape = <circle className={className} cx={x} cy={y} r={HALF} />;
  } else {
    const d = HALF * 1.2;
    shape = (
      <polygon
        className={className}
        points={`${x},${y - d} ${x + d},${y} ${x},${y + d} ${x - d},${y}`}
      />
    );
  }
  return (
    <>
      {shape}
      {individual.phenotype === "unknown" && (
        <text className="symbol__unknown" x={x} y={y + 6} textAnchor="middle">
          ?
        </text>
      )}
    </>
  );
}

function Lines({ layout }: { layout: PedigreeLayout }) {
  const at = (id: string) => layout.nodes.get(id);
  return (
    <g className="pedigree-lines">
      {layout.couples.map(({ left, right }) => {
        const a = at(left);
        const b = at(right);
        if (!a || !b) return null;
        return (
          <line key={`c-${left}-${right}`} x1={a.x + HALF} y1={a.y} x2={b.x - HALF} y2={b.y} />
        );
      })}
      {layout.families.map(({ parents, children }) => {
        const parentNodes = parents.map(at).filter((n): n is LayoutNode => n !== undefined);
        const childNodes = children.map(at).filter((n): n is LayoutNode => n !== undefined);
        if (parentNodes.length === 0 || childNodes.length === 0) return null;
        const dropX = parentNodes.reduce((s, n) => s + n.x, 0) / parentNodes.length;
        const dropY = Math.max(...parentNodes.map((n) => n.y));
        const sibshipY = Math.min(...childNodes.map((n) => n.y)) - GENERATION_SPACING / 2 + HALF;
        const xs = [dropX, ...childNodes.map((n) => n.x)];
        return (
          <g key={`f-${parents.join("-")}`}>
            <line x1={dropX} y1={dropY} x2={dropX} y2={sibshipY} />
            <line x1={Math.min(...xs)} y1={sibshipY} x2={Math.max(...xs)} y2={sibshipY} />
            {childNodes.map((c) => (
              <line key={c.id} x1={c.x} y1={sibshipY} x2={c.x} y2={c.y - HALF * 1.2} />
            ))}
          </g>
        );
      })}
    </g>
  );
}

export function PedigreeChart({ pedigree, selectedId, onSelect, highlight }: PedigreeChartProps) {
  const result = useMemo(() => {
    try {
      return { layout: layoutPedigree(pedigree), error: null };
    } catch (err) {
      if (err instanceof PedigreeCycleError) return { layout: null, error: err.message };
      throw err;
    }
  }, [pedigree]);

  if (result.layout === null) {
    return (
      <p className="pedigree-error" role="alert">
        {result.error}
      </p>
    );
  }
  const layout = result.layout;

  if (layout.nodes.size === 0) {
    return (
      <div className="pedigree-empty">
        <span className="pedigree-mark pedigree-mark--empty" aria-hidden="true"><i /><i /><i /></span>
        <strong>Soyağacın burada görünecek</strong>
        <p>Bir kurucu birey ekle veya kütüphaneden bir örnek seç.</p>
      </div>
    );
  }

  const handleKey = (event: KeyboardEvent, id: string) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      onSelect(id);
    }
  };

  return (
    <svg
      className="pedigree-chart"
      width={layout.width}
      height={layout.height}
      viewBox={`0 0 ${layout.width} ${layout.height}`}
      // "img" olsaydı ekran okuyucular içindeki birey düğmelerini gizlerdi.
      role="group"
      aria-label="Soyağacı çizimi"
      onClick={() => onSelect(null)}
    >
      {Array.from({ length: layout.generationCount }, (_, g) => {
        const node = [...layout.nodes.values()].find((n) => n.generation === g);
        return node ? (
          <text key={`gen-${g}`} className="generation-label" x={4} y={node.y + 5}>
            {toRoman(g + 1)}
          </text>
        ) : null;
      })}
      <Lines layout={layout} />
      {pedigree.individuals.map((individual) => {
        const node = layout.nodes.get(individual.id);
        if (!node) return null;
        const name = displayName(individual.label, node.positionLabel);
        const label = individual.label.trim();
        const selected = individual.id === selectedId;
        const classes = ["pedigree-node"];
        if (selected) classes.push("pedigree-node--selected");
        if (highlight?.primary.includes(individual.id)) classes.push("pedigree-node--violation");
        else if (highlight?.related.includes(individual.id)) classes.push("pedigree-node--related");
        return (
          <g
            key={individual.id}
            className={classes.join(" ")}
            role="button"
            tabIndex={0}
            aria-pressed={selected}
            aria-label={`${name}: ${SEX_TEXT[individual.sex]}, ${PHENOTYPE_TEXT[individual.phenotype]}`}
            onClick={(event) => {
              event.stopPropagation();
              onSelect(individual.id);
            }}
            onKeyDown={(event) => handleKey(event, individual.id)}
          >
            <PedigreeSymbol individual={individual} x={node.x} y={node.y} />
            {/* Konum etiketi her zaman görünür: analiz gerekçeleri bireyleri bu adla anar. */}
            <text className="node-label" x={node.x} y={node.y + HALF + 18} textAnchor="middle">
              {label || node.positionLabel}
            </text>
            {label && (
              <text
                className="node-position"
                x={node.x}
                y={node.y + HALF + 32}
                textAnchor="middle"
              >
                {node.positionLabel}
              </text>
            )}
          </g>
        );
      })}
    </svg>
  );
}
