import { useState } from "react";
import { api, errorMessages } from "../api";
import { keysToIds, toApiPedigree } from "../api/mapping";
import type { AnalysisParams, AnalyzeResponse, ModeResult, Violation } from "../api/types";
import { formatPercent } from "../format";
import { PedigreeCycleError } from "../layout/layout";
import type { Pedigree } from "../pedigree/types";
import { MODE_NAMES, STATUS_TEXT } from "./modeNames";
import type { ChartHighlight } from "./PedigreeChart";

interface AnalysisRun {
  /** Analizin yapıldığı soyağacı; değişirse sonuç bayattır. */
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly response: AnalyzeResponse;
  readonly keyToId: ReadonlyMap<string, string>;
}

interface AnalysisPanelProps {
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly onHighlight: (highlight: ChartHighlight | null) => void;
}

function ModeCard({
  result,
  isBest,
  activeViolation,
  onViolation,
}: {
  result: ModeResult;
  isBest: boolean;
  activeViolation: string | null;
  onViolation: (id: string, violation: Violation) => void;
}) {
  return (
    <article
      className={`mode-card mode-card--${result.status}${isBest ? " mode-card--best" : ""}`}
      aria-label={`${MODE_NAMES[result.mode]}: ${STATUS_TEXT[result.status]}`}
    >
      <header className="mode-card__header">
        <span className="mode-card__code">{result.mode}</span>
        <span className={`status-badge status-badge--${result.status}`}>
          {STATUS_TEXT[result.status]}
        </span>
      </header>
      <h3 className="mode-card__name">{MODE_NAMES[result.mode]}</h3>
      {result.status === "consistent" && result.posterior !== null && (
        <p className="mode-card__posterior">
          <strong>{formatPercent(result.posterior)}</strong> sonsal olasılık
          {isBest && <span className="best-tag">En olası</span>}
        </p>
      )}
      {result.status === "too_complex" && (
        <p className="mode-card__note">Soyağacı bu model için tam sayıma fazla büyük.</p>
      )}
      {result.violations.length > 0 && (
        <ul className="violations">
          {result.violations.map((v, index) => {
            const id = `${result.mode}-${index}`;
            return (
              <li key={id}>
                <button
                  type="button"
                  className={`violation${activeViolation === id ? " violation--active" : ""}`}
                  aria-pressed={activeViolation === id}
                  onClick={() => onViolation(id, v)}
                >
                  {v.message}
                </button>
              </li>
            );
          })}
        </ul>
      )}
    </article>
  );
}

export function AnalysisPanel({ pedigree, params, onHighlight }: AnalysisPanelProps) {
  const [run, setRun] = useState<AnalysisRun | null>(null);
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [selectedViolation, setSelectedViolation] = useState<string | null>(null);

  const stale = run !== null && (run.pedigree !== pedigree || run.params !== params);
  // Soyağacı değişince vurgu temizlenir; bayat sonuçta hiçbir gerekçe basılı görünmemeli.
  const activeViolation = stale ? null : selectedViolation;
  const modes = run?.response.modes ?? [];
  const incomplete = modes.some((result) => result.status === "too_complex");
  const best = modes.find((result) => result.mode === run?.response.best_mode);
  const bestPercent = best?.posterior == null ? null : formatPercent(best.posterior);
  // Aynı yüzdeyi gösteren tutarlı modellerden birine tek başına üstünlük atfetme.
  const showBest = !incomplete && bestPercent !== null && modes.filter(
    (result) => result.status === "consistent" && result.posterior !== null &&
      formatPercent(result.posterior) === bestPercent,
  ).length === 1;

  const analyze = async () => {
    setLoading(true);
    setErrors([]);
    setSelectedViolation(null);
    onHighlight(null);
    try {
      const { pedigree: request, keyToId } = toApiPedigree(pedigree, params);
      const response = await api.analyze(request);
      setRun({ pedigree, params, response, keyToId });
    } catch (err) {
      setRun(null);
      setErrors(err instanceof PedigreeCycleError ? [err.message] : errorMessages(err));
    } finally {
      setLoading(false);
    }
  };

  const selectViolation = (id: string, violation: Violation) => {
    if (!run || stale) return;
    if (activeViolation === id) {
      setSelectedViolation(null);
      onHighlight(null);
      return;
    }
    setSelectedViolation(id);
    onHighlight({
      primary: violation.individual === null ? [] : keysToIds([violation.individual], run.keyToId),
      related: keysToIds(violation.related, run.keyToId),
    });
  };

  return (
    <section className="analysis" aria-labelledby="analysis-title">
      <div className="panel-header">
        <h2 id="analysis-title">Kalıtım modeli analizi</h2>
        <button
          type="button"
          className="primary"
          onClick={() => void analyze()}
          disabled={loading || pedigree.individuals.length === 0}
        >
          {loading ? "Analiz ediliyor…" : "Analiz et"}
        </button>
      </div>

      <p className="visually-hidden" role="status" aria-atomic="true">
        {loading ? "Analiz ediliyor…" : run && !stale ? "Kalıtım modeli analizi tamamlandı." : ""}
      </p>

      {errors.length > 0 && (
        <div className="editor-error" role="alert">
          {errors.map((message) => (
            <p key={message}>{message}</p>
          ))}
        </div>
      )}

      {run === null && errors.length === 0 && (
        <p className="panel-hint">
          Soyağacını çizdikten sonra “Analiz et” ile altı kalıtım modelinin hangilerinin mümkün
          olduğunu gerekçeleriyle görün.
        </p>
      )}

      {run && (
        <>
          {stale && (
            <p className="stale-note" role="status">
              Soyağacı ya da parametreler analizden sonra değişti; sonuçlar güncel değil. Yeniden
              analiz edin.
            </p>
          )}
          <p className="panel-hint">
            Bir gerekçeye tıklayınca ilgili birey çizimde <span className="key-violation">kırmızı</span>,
            bağlantılı bireyler <span className="key-related">turuncu</span> çerçevelenir.
            {activeViolation && (
              <> <a href="#editor-title">Vurguyu çizimde gör ↑</a></>
            )}
          </p>
          <div className={`mode-grid${stale ? " mode-grid--stale" : ""}`}>
            {run.response.modes.map((result) => (
              <ModeCard
                key={result.mode}
                result={result}
                isBest={showBest && result.mode === best?.mode}
                activeViolation={activeViolation}
                onViolation={selectViolation}
              />
            ))}
          </div>
          {incomplete && (
            <p className="panel-hint">
              Bazı modeller hesaplanamadı. Olasılıklar hesaplanabilen tutarlı modeller içindir.
            </p>
          )}
          {run.response.best_mode === null && !incomplete && (
            <p className="panel-hint">
              Hiçbir model bu soyağacını açıklayamıyor. Fenotipleri ve ebeveyn bağlarını kontrol edin.
            </p>
          )}
        </>
      )}
    </section>
  );
}
