// Paylaşım bağlantısı: kayıtlı soyağacı `?p=<slug>` sorgu parametresiyle açılır.
// Yönlendirici (router) eklememek için tek sayfalık uygulamada sorgu parametresi yeterli;
// FastAPI kök adresi her zaman index.html'i sunar.

export const SHARE_PARAM = "p";

/** Adres çubuğundaki sorgudan slug'ı okur; yoksa ya da boşsa `null`. */
export function readSlug(search: string): string | null {
  const slug = new URLSearchParams(search).get(SHARE_PARAM)?.trim();
  return slug ? slug : null;
}

/** Diğer sorgu parametrelerini koruyarak slug'lı paylaşım bağlantısını üretir. */
export function shareUrl(href: string, slug: string): string {
  const url = new URL(href);
  url.searchParams.set(SHARE_PARAM, slug);
  url.hash = "";
  return url.toString();
}

/** Panoya kopyalar; tarayıcı izin vermezse (ör. http üzerinde) `false` döner. */
export async function copyText(text: string): Promise<boolean> {
  try {
    await navigator.clipboard.writeText(text);
    return true;
  } catch {
    return false;
  }
}
