const NUMERALS: readonly (readonly [number, string])[] = [
  [1000, "M"],
  [900, "CM"],
  [500, "D"],
  [400, "CD"],
  [100, "C"],
  [90, "XC"],
  [50, "L"],
  [40, "XL"],
  [10, "X"],
  [9, "IX"],
  [5, "V"],
  [4, "IV"],
  [1, "I"],
];

/** Pozitif tam sayıyı Romen rakamına çevirir (soyağacı kuşak numaraları için). */
export function toRoman(value: number): string {
  if (!Number.isInteger(value) || value < 1) {
    throw new RangeError(`Romen rakamı yalnızca pozitif tam sayılar için: ${value}`);
  }
  let rest = value;
  let result = "";
  for (const [amount, symbol] of NUMERALS) {
    while (rest >= amount) {
      result += symbol;
      rest -= amount;
    }
  }
  return result;
}
