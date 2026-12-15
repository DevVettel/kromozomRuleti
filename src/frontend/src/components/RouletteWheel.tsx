import { formatPercent } from "../format";
import { affectedSweep, sectorPath } from "../roulette/geometry";

interface RouletteWheelProps {
  /** Bu çift için bir çocuğun etkilenme olasılığı; dilimlerin oranını belirler. */
  readonly expectedAffected: number;
  /** Birikimli dönüş açısı (derece); değişince CSS geçişiyle döner. */
  readonly rotation: number;
  readonly spinning: boolean;
  readonly onSpinEnd: () => void;
}

const SIZE = 220;
const C = SIZE / 2;
const R = C - 8;

/** İki dilimli çark: etkilenmiş (koyu) ve etkilenmemiş (açık). Tepedeki ibre sonucu gösterir. */
export function RouletteWheel({ expectedAffected, rotation, spinning, onSpinEnd }: RouletteWheelProps) {
  const sweep = affectedSweep(expectedAffected);
  const full = (deg: number) => deg >= 359.999;

  return (
    <figure className="wheel">
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE + 12}`}
        role="img"
        aria-label={`Rulet çarkı: etkilenmiş dilimi ${formatPercent(expectedAffected)}, etkilenmemiş dilimi ${formatPercent(1 - expectedAffected)}`}
      >
        <g transform="translate(0 12)">
          <g
            className={`wheel__disc${spinning ? " wheel__disc--spinning" : ""}`}
            style={{ transform: `rotate(${rotation}deg)`, transformOrigin: `${C}px ${C}px` }}
            onTransitionEnd={onSpinEnd}
          >
            {full(sweep) ? (
              <circle className="wheel__affected" cx={C} cy={C} r={R} />
            ) : sweep <= 0.001 ? (
              <circle className="wheel__unaffected" cx={C} cy={C} r={R} />
            ) : (
              <>
                <path className="wheel__affected" d={sectorPath(C, C, R, 0, sweep)} />
                <path className="wheel__unaffected" d={sectorPath(C, C, R, sweep, 360)} />
              </>
            )}
            <circle className="wheel__rim" cx={C} cy={C} r={R} />
          </g>
          <circle className="wheel__hub" cx={C} cy={C} r={10} />
        </g>
        {/* İbre: çarkın tepesinde, aşağıyı gösteren üçgen. */}
        <path className="wheel__pointer" d={`M ${C - 9} 2 L ${C + 9} 2 L ${C} 22 Z`} />
      </svg>
      <figcaption className="wheel__legend">
        <span>
          <span className="swatch swatch--affected" aria-hidden="true" /> Etkilenmiş{" "}
          {formatPercent(expectedAffected)}
        </span>
        <span>
          <span className="swatch swatch--unaffected" aria-hidden="true" /> Etkilenmemiş{" "}
          {formatPercent(1 - expectedAffected)}
        </span>
      </figcaption>
    </figure>
  );
}
