/**
 * Bireyin kullanıcıya gösterilen adı. Konum etiketi ("II-3") her zaman görünür kalır, çünkü
 * analiz gerekçeleri bireyleri bu adla anar; kullanıcı etiketi varsa onun yanına eklenir.
 */
export function displayName(label: string, positionLabel: string): string {
  const trimmed = label.trim();
  return trimmed ? `${trimmed} (${positionLabel})` : positionLabel;
}
