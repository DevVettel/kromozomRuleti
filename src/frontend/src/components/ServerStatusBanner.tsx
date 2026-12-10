import { useEffect, useState } from "react";
import { api } from "../api";
import { checkServer, type ServerStatus } from "../api/serverStatus";

/** Sayfa açılınca sunucuyu yoklar; Render uyanırken ve erişilemezse kullanıcıyı bilgilendirir. */
export function ServerStatusBanner() {
  const [status, setStatus] = useState<ServerStatus>("checking");
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    void checkServer(api, () => {
      if (!cancelled) setStatus("waking");
    }).then((result) => {
      if (!cancelled) setStatus(result);
    });
    return () => {
      cancelled = true;
    };
  }, [attempt]);

  if (status === "waking") {
    return (
      <p className="server-banner server-banner--waking" role="status">
        <span className="spinner" aria-hidden="true" />
        Sunucu uyanıyor… Ücretsiz sunucu bir süre kullanılmayınca uykuya geçer; ilk açılış 30–60
        saniye sürebilir.
      </p>
    );
  }
  if (status === "unreachable") {
    return (
      <p className="server-banner server-banner--error" role="alert">
        Sunucuya ulaşılamadı. Analiz ve örnekler şu an çalışmayabilir.{" "}
        <button
          type="button"
          onClick={() => {
            setStatus("checking");
            setAttempt((a) => a + 1);
          }}
        >
          Tekrar dene
        </button>
      </p>
    );
  }
  return null;
}
