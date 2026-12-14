// Rulet çarkı ve yakınsama grafiği için saf geometri; React'ten bağımsız, birim testli.
// Açılar saat yönünde, tepeden (ibrenin durduğu yerden) derece cinsinden ölçülür.

const FULL_TURN = 360;
/** Her çevirişte çark en az bu kadar tam tur atar. */
const MIN_TURNS = 4;

/** Çarkta etkilenmiş diliminin kapladığı açı: [0, affectedSweep), geri kalanı etkilenmemiş. */
export function affectedSweep(expectedAffected: number): number {
  return Math.min(1, Math.max(0, expectedAffected)) * FULL_TURN;
}

/** Tekrarlanabilir [0, 1) sayı: aynı seed aynı çocuğu verdiği gibi çark da aynı yere dursun. */
function unitHash(seed: number): number {
  const x = Math.sin(seed * 12.9898 + 78.233) * 43758.5453;
  return x - Math.floor(x);
}

/**
 * Çarkın yeni dönüş açısı: öncekinden en az MIN_TURNS tur ileride ve ibre çocuğun
 * sonucuna ait dilimin içinde (kenarlara yapışmadan) duracak şekilde.
 */
export function landingRotation(
  previous: number,
  affected: boolean,
  expectedAffected: number,
  seed: number,
): number {
  const sweep = affectedSweep(expectedAffected);
  const [start, size] = affected ? [0, sweep] : [sweep, FULL_TURN - sweep];
  // Dilimin %20–%80'lik orta bandı: ibre dilim sınırında durup belirsiz görünmesin.
  const angle = start + size * (0.2 + 0.6 * unitHash(seed));
  const base = Math.ceil(previous / FULL_TURN) * FULL_TURN + MIN_TURNS * FULL_TURN;
  // Çark R kadar dönünce tepedeki ibre çarkın (−R mod 360) noktasını gösterir.
  return base + ((FULL_TURN - angle) % FULL_TURN);
}

/** İbrenin gösterdiği çark açısı (test ve erişilebilirlik için). */
export function pointedAngle(rotation: number): number {
  return (((-rotation % FULL_TURN) + FULL_TURN) % FULL_TURN);
}

function polar(cx: number, cy: number, r: number, degrees: number): [number, number] {
  const rad = ((degrees - 90) * Math.PI) / 180;
  return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
}

/** Saat yönünde [start, end) dilimi için SVG yolu; tam daire ayrıca çizilmeli. */
export function sectorPath(cx: number, cy: number, r: number, start: number, end: number): string {
  const [x1, y1] = polar(cx, cy, r, start);
  const [x2, y2] = polar(cx, cy, r, end);
  const largeArc = end - start > 180 ? 1 : 0;
  const f = (n: number) => n.toFixed(2);
  return `M ${f(cx)} ${f(cy)} L ${f(x1)} ${f(y1)} A ${r} ${r} 0 ${largeArc} 1 ${f(x2)} ${f(y2)} Z`;
}

export interface PlotBox {
  readonly left: number;
  readonly top: number;
  readonly width: number;
  readonly height: number;
}

/** i. çocuğun (0 tabanlı) yatay konumu; tek çocukta ortada. */
export function xOf(index: number, count: number, box: PlotBox): number {
  if (count <= 1) return box.left + box.width / 2;
  return box.left + (index / (count - 1)) * box.width;
}

/** [0, 1] oranın dikey konumu (0 altta). */
export function yOf(ratio: number, box: PlotBox): number {
  return box.top + (1 - Math.min(1, Math.max(0, ratio))) * box.height;
}

/** Kümülatif gözlenen oran çizgisi. */
export function ratioPath(ratios: readonly number[], box: PlotBox): string {
  return ratios
    .map((r, i) => `${i === 0 ? "M" : "L"} ${xOf(i, ratios.length, box).toFixed(2)} ${yOf(r, box).toFixed(2)}`)
    .join(" ");
}

/** İmlecin yatay konumuna en yakın çocuğun sırası. */
export function nearestIndex(x: number, count: number, box: PlotBox): number {
  if (count <= 1) return 0;
  const t = (x - box.left) / box.width;
  return Math.min(count - 1, Math.max(0, Math.round(t * (count - 1))));
}

/** x ekseni işaretleri (1 tabanlı çocuk numaraları): ilk, son ve aradaki yuvarlak çeyrekler. */
export function xTicks(count: number): number[] {
  if (count <= 1) return [1];
  const ticks = new Set<number>([1, count]);
  for (const q of [0.25, 0.5, 0.75]) {
    const t = Math.round(count * q);
    if (t > 1 && t < count) ticks.add(t);
  }
  return [...ticks].sort((a, b) => a - b);
}
