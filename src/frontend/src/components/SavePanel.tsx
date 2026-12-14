import { useEffect, useRef, useState } from "react";
import { api, errorMessages } from "../api";
import { toApiPedigree } from "../api/mapping";
import {
  MAX_DESCRIPTION_LENGTH,
  MAX_TITLE_LENGTH,
  type AnalysisParams,
  type StoredPedigree,
} from "../api/types";
import { PedigreeCycleError } from "../layout/layout";
import type { Pedigree } from "../pedigree/types";
import { copyText, shareUrl } from "../share";

/** Açık belgenin kayıtlı hâli: hangi slug'a, hangi soyağacı anlık görüntüsüyle kaydedildi. */
export interface SavedDocument {
  readonly record: StoredPedigree;
  /** Kaydedilen (ya da bağlantıdan açılan) soyağacı; değişince "kaydedilmemiş değişiklik" uyarısı. */
  readonly pedigree: Pedigree;
}

interface SavePanelProps {
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly saved: SavedDocument | null;
  readonly onSaved: (saved: SavedDocument) => void;
}

type CopyState = "idle" | "copied" | "failed";

export function SavePanel({ pedigree, params, saved, onSaved }: SavePanelProps) {
  const [title, setTitle] = useState(saved?.record.title ?? "");
  const [description, setDescription] = useState(saved?.record.description ?? "");
  const [busy, setBusy] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [copyState, setCopyState] = useState<CopyState>("idle");
  // Panel belge değişince yeniden kurulur (key); eski belgenin kaydı yeni belgeye bağlanmasın.
  const mounted = useRef(true);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const dirty =
    saved !== null &&
    (saved.pedigree !== pedigree ||
      saved.record.pedigree.params.allele_freq !== params.allele_freq ||
      saved.record.pedigree.params.penetrance !== params.penetrance ||
      saved.record.title !== title.trim() ||
      saved.record.description !== description.trim());
  const canSave = pedigree.individuals.length > 0 && title.trim().length > 0 && !busy;
  const link = saved ? shareUrl(window.location.href, saved.record.slug) : null;

  const save = async (asNew: boolean) => {
    setBusy(true);
    setErrors([]);
    setCopyState("idle");
    try {
      const request = {
        title: title.trim(),
        description: description.trim(),
        pedigree: toApiPedigree(pedigree, params).pedigree,
      };
      const record =
        saved && !asNew
          ? await api.updatePedigree(saved.record.slug, request)
          : await api.savePedigree(request);
      if (mounted.current) onSaved({ record, pedigree });
    } catch (err) {
      setErrors(err instanceof PedigreeCycleError ? [err.message] : errorMessages(err));
    } finally {
      setBusy(false);
    }
  };

  const copy = async () => {
    if (link) setCopyState((await copyText(link)) ? "copied" : "failed");
  };

  return (
    <section className="save" aria-labelledby="save-title">
      <h2 id="save-title">Kaydet ve paylaş</h2>
      <div className="save-fields">
        <label>
          Başlık
          <input
            type="text"
            value={title}
            maxLength={MAX_TITLE_LENGTH}
            placeholder="ör. Kistik fibrozis — 3 kuşak"
            onChange={(e) => setTitle(e.target.value)}
          />
        </label>
        <label>
          Açıklama <span className="optional">(isteğe bağlı)</span>
          <textarea
            value={description}
            maxLength={MAX_DESCRIPTION_LENGTH}
            rows={2}
            onChange={(e) => setDescription(e.target.value)}
          />
        </label>
      </div>
      <div className="save-actions">
        {saved ? (
          <>
            <button
              type="button"
              className="primary"
              disabled={!canSave || !dirty}
              onClick={() => void save(false)}
            >
              {busy ? "Kaydediliyor…" : "Değişiklikleri kaydet"}
            </button>
            <button type="button" disabled={!canSave} onClick={() => void save(true)}>
              Yeni kayıt olarak kaydet
            </button>
          </>
        ) : (
          <button
            type="button"
            className="primary"
            disabled={!canSave}
            onClick={() => void save(false)}
          >
            {busy ? "Kaydediliyor…" : "Kaydet"}
          </button>
        )}
        {pedigree.individuals.length === 0 && (
          <span className="panel-hint">Kaydetmek için önce soyağacına birey ekleyin.</span>
        )}
      </div>

      {dirty && (
        <p className="stale-note" role="status">
          Son kayıttan sonra değişiklik var; bağlantıyı açan kişi eski hâli görür.
        </p>
      )}

      {link && (
        <div className="share-row">
          <label>
            Paylaşım bağlantısı
            <input type="text" readOnly value={link} onFocus={(e) => e.target.select()} />
          </label>
          <button type="button" onClick={() => void copy()}>
            Bağlantıyı kopyala
          </button>
          <span className="share-feedback" role="status">
            {copyState === "copied" && "Kopyalandı."}
            {copyState === "failed" && "Kopyalanamadı; bağlantıyı seçip elle kopyalayın."}
          </span>
        </div>
      )}

      {errors.length > 0 && (
        <div className="editor-error" role="alert">
          {errors.map((message) => (
            <p key={message}>{message}</p>
          ))}
        </div>
      )}

      <p className="panel-hint">
        Bağlantıyı bilen herkes soyağacını açabilir ve değiştirebilir. Gerçek isim ya da kişisel
        bilgi girmeyin; bireyleri “Anne”, “II-3” gibi etiketlerle adlandırın.
      </p>
    </section>
  );
}
