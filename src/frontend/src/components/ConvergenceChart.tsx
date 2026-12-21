import { useState, type PointerEvent } from "react";
import type { SimulatedChild } from "../api/types";
import { formatPercent } from "../format";
import { nearestIndex, ratioPath, xOf, xTicks, yOf, type PlotBox } from "../roulette/geometry";

interface ConvergenceChartProps {
  readonly items: readonly SimulatedChild[];
  readonly expectedAffected: number;
}

const WIDTH = 640;
const HEIGHT = 260;
const BOX: PlotBox = { left: 44, top: 12, width: WIDTH - 44 - 96, height: HEIGHT - 12 - 36 };
const Y_TICKS = [0, 0.25, 0.5, 0.75, 1];

/** Kümülatif gözlenen etkilenme oranının beklenen olasılığa yakınsaması (büyük sayılar yasası). */
export function ConvergenceChart({ items: children, expectedAffected }: ConvergenceChartProps) {
  const [hover, setHover] = useState<number | null>(null);
  const count = children.length;
  const ratios = children.map((c) => c.affected_ratio);
  const expectedY = yOf(expectedAffected, BOX);
  const last = children[count - 1];

  const onMove = (e: PointerEvent<SVGRectElement>) => {
    const svg = e.currentTarget.ownerSVGElement;
    if (!svg) return;
    const rect = svg.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * WIDTH;
    setHover(nearestIndex(x, count, BOX));
  };

  const hovered = hover === null ? undefined : children[hover];
  const affectedSoFar = (i: number) => children.slice(0, i + 1).filter((c) => c.affected).length;

  return (
    <figure className="convergence" tabIndex={0} aria-label="Yakınsama grafiği">
      <div className="convergence__plot">
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          role="img"
          aria-label={`${count} çocukta gözlenen etkilenme oranı ${last ? formatPercent(last.affected_ratio) : "—"}; beklenen ${formatPercent(expectedAffected)}.`}
        >
          {Y_TICKS.map((t) => (
            <g key={t} className="chart-grid">
              <line x1={BOX.left} x2={BOX.left + BOX.width} y1={yOf(t, BOX)} y2={yOf(t, BOX)} />
              <text x={BOX.left - 6} y={yOf(t, BOX)} textAnchor="end" dominantBaseline="middle">
                {formatPercent(t)}
              </text>
            </g>
          ))}
          {xTicks(count).map((t) => (
            <text
              key={t}
              className="chart-axis-label"
              x={xOf(t - 1, count, BOX)}
              y={BOX.top + BOX.height + 18}
              textAnchor="middle"
            >
              {t}
            </text>
          ))}
          <text
            className="chart-axis-label"
            x={BOX.left + BOX.width / 2}
            y={HEIGHT - 2}
            textAnchor="middle"
          >
            Çocuk sayısı
          </text>

          <line
            className="chart-expected"
            x1={BOX.left}
            x2={BOX.left + BOX.width}
            y1={expectedY}
            y2={expectedY}
          />
          <text className="chart-direct-label" x={BOX.left + BOX.width + 6} y={expectedY} dominantBaseline="middle">
            Beklenen {formatPercent(expectedAffected)}
          </text>

          <path className="chart-line" d={ratioPath(ratios, BOX)} />
          {last && (
            <text
              className="chart-direct-label chart-direct-label--strong"
              x={BOX.left + BOX.width + 6}
              y={yOf(last.affected_ratio, BOX) + (Math.abs(yOf(last.affected_ratio, BOX) - expectedY) < 14 ? 14 : 0)}
              dominantBaseline="middle"
            >
              Gözlenen {formatPercent(last.affected_ratio)}
            </text>
          )}

          {hovered && hover !== null && (
            <g className="chart-crosshair">
              <line
                x1={xOf(hover, count, BOX)}
                x2={xOf(hover, count, BOX)}
                y1={BOX.top}
                y2={BOX.top + BOX.height}
              />
              <circle cx={xOf(hover, count, BOX)} cy={yOf(hovered.affected_ratio, BOX)} r={4} />
            </g>
          )}
          {/* Hedef alanı çizgiden geniş: imleç tüm çizim kutusunda en yakın çocuğu bulur. */}
          <rect
            className="chart-hit"
            x={BOX.left}
            y={BOX.top}
            width={BOX.width}
            height={BOX.height}
            onPointerMove={onMove}
            onPointerLeave={() => setHover(null)}
          />
        </svg>
        {hovered && hover !== null && (
          <div
            className="chart-tooltip"
            style={{
              left: `${(xOf(hover, count, BOX) / WIDTH) * 100}%`,
              top: `${(yOf(hovered.affected_ratio, BOX) / HEIGHT) * 100}%`,
            }}
          >
            <strong>{hover + 1}. çocuk</strong>
            <span>
              {hovered.sex === "M" ? "Oğul" : "Kız"}, {hovered.display},{" "}
              {hovered.affected ? "etkilenmiş" : "etkilenmemiş"}
            </span>
            <span>
              Gözlenen oran {formatPercent(hovered.affected_ratio)} ({affectedSoFar(hover)}/{hover + 1})
            </span>
          </div>
        )}
      </div>
      <figcaption className="panel-hint">
        Çocuk sayısı arttıkça gözlenen oran beklenen olasılığa yaklaşır; az sayıda çocukta
        sapma büyüktür. Simüle edilmiş veridir.
      </figcaption>
    </figure>
  );
}
