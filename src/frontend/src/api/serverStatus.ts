// ADR-02: Render'ın ücretsiz servisi uykudan 30–60 sn'de uyanır. İlk /health isteği belirli
// bir süreden uzun sürerse kullanıcıya "sunucu uyanıyor" göstergesi gösterilir.

import type { ApiClient } from "./client";

export type ServerStatus = "checking" | "waking" | "ok" | "unreachable";

export const WAKE_THRESHOLD_MS = 1500;

/**
 * /health'i çağırır; yanıt `wakeAfterMs`'den uzun sürerse `onWaking`'i bir kez çağırır.
 * Sonuç olarak sunucunun erişilebilir olup olmadığını döndürür.
 */
export async function checkServer(
  client: Pick<ApiClient, "health">,
  onWaking: () => void,
  wakeAfterMs: number = WAKE_THRESHOLD_MS,
): Promise<"ok" | "unreachable"> {
  const timer = setTimeout(onWaking, wakeAfterMs);
  try {
    await client.health();
    return "ok";
  } catch {
    return "unreachable";
  } finally {
    clearTimeout(timer);
  }
}
