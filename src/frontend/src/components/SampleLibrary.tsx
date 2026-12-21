import { useEffect, useState } from "react";
import { api, errorMessages } from "../api";
import { fromApiPedigree } from "../api/mapping";
import type { AnalysisParams, SampleSummary } from "../api/types";
import type { Pedigree } from "../pedigree/types";
import { MODE_NAMES } from "./modeNames";

interface SampleLibraryProps {
  readonly onLoad: (pedigree: Pedigree, params: AnalysisParams) => void;
}

/** Ders kitabı örnekleri: listeden seç, tek tıkla editöre yükle. */
export function SampleLibrary({ onLoad }: SampleLibraryProps) {
  const [samples, setSamples] = useState<readonly SampleSummary[] | null>(null);
  const [selected, setSelected] = useState("");
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);

  useEffect(() => {
    let cancelled = false;
    api
      .listSamples()
      .then((list) => {
        if (!cancelled) setSamples(list);
      })
      .catch((err: unknown) => {
        if (!cancelled) setErrors(errorMessages(err));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const chosen = samples?.find((s) => s.id === selected);

  const load = async () => {
    if (!chosen) return;
    setLoading(true);
    setErrors([]);
    try {
      const sample = await api.getSample(chosen.id);
      onLoad(fromApiPedigree(sample.pedigree), sample.pedigree.params);
    } catch (err) {
      setErrors(errorMessages(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <section className="samples" aria-labelledby="samples-title">
      <div className="sample-icon" aria-hidden="true"><span /></div>
      <h2 id="samples-title">Örnek kütüphanesi</h2>
      <p className="panel-hint">Hazır bir ders kitabı vakasını editöre yükleyip incele.</p>
      {samples === null && errors.length === 0 && <p role="status">Örnekler yükleniyor…</p>}
      {samples !== null && (
        <div className="samples-row">
          <label>
            Ders kitabı vakası
            <select value={selected} onChange={(e) => setSelected(e.target.value)}>
              <option value="">Bir örnek seçin…</option>
              {samples.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title} ({s.expected_mode})
                </option>
              ))}
            </select>
          </label>
          <button className="primary" type="button" disabled={!chosen || loading} onClick={() => void load()}>
            {loading ? "Yükleniyor…" : "Editöre yükle"} <span aria-hidden="true">→</span>
          </button>
        </div>
      )}
      {chosen && (
        <p className="panel-hint">
          <strong>{MODE_NAMES[chosen.expected_mode]}</strong> — {chosen.description} Yüklenen örnek mevcut
          soyağacının yerine geçer.
        </p>
      )}
      {errors.length > 0 && (
        <div className="editor-error" role="alert">
          {errors.map((message) => (
            <p key={message}>{message}</p>
          ))}
        </div>
      )}
    </section>
  );
}
