import { DEFAULT_PARAMS, type AnalysisParams } from "../api/types";
import { formatPercent } from "../format";
import {
  FREQ_STEPS,
  MAX_PENETRANCE,
  MIN_PENETRANCE,
  describeFreq,
  freqFromStep,
  stepFromFreq,
} from "../params";

interface ParamsPanelProps {
  readonly params: AnalysisParams;
  readonly onChange: (params: AnalysisParams) => void;
}

/** Analiz, risk ve rulette kullanılan model parametreleri. */
export function ParamsPanel({ params, onChange }: ParamsPanelProps) {
  const isDefault =
    params.allele_freq === DEFAULT_PARAMS.allele_freq &&
    params.penetrance === DEFAULT_PARAMS.penetrance;

  return (
    <section className="params" aria-labelledby="params-title">
      {/* Başlık summary'nin dışında: summary düğme rolündedir ve içindeki başlık gezinmede kaybolur. */}
      <h2 id="params-title">Model parametreleri</h2>
      <details>
        <summary>
          <span className="params-summary">
            q = {describeFreq(params.allele_freq)} · penetrans {formatPercent(params.penetrance)}
          </span>{" "}
          <span className="params-toggle">Ayarla</span>
        </summary>
        <div className="params-fields">
          <label>
            Hastalık aleli frekansı (q): <strong>{describeFreq(params.allele_freq)}</strong>
            <input
              type="range"
              min={0}
              max={FREQ_STEPS}
              step={1}
              value={stepFromFreq(params.allele_freq)}
              aria-valuetext={describeFreq(params.allele_freq)}
              onChange={(e) =>
                onChange({ ...params, allele_freq: freqFromStep(Number(e.target.value)) })
              }
            />
            <span className="panel-hint">
              Alelin toplumda ne kadar yaygın olduğu; soyağacına dışarıdan katılan bireylerin
              taşıyıcı olma olasılığını etkiler.
            </span>
          </label>
          <label>
            Penetrans: <strong>{formatPercent(params.penetrance)}</strong>
            <input
              type="range"
              min={MIN_PENETRANCE}
              max={MAX_PENETRANCE}
              step={0.05}
              value={params.penetrance}
              aria-valuetext={formatPercent(params.penetrance)}
              onChange={(e) => onChange({ ...params, penetrance: Number(e.target.value) })}
            />
            <span className="panel-hint">
              Hastalık genotipini taşıyan birinin gerçekten etkilenme olasılığı. %100'ün altında,
              tam penetransta imkânsız görünen bazı modeller mümkün hâle gelebilir.
            </span>
          </label>
        </div>
        <button type="button" disabled={isDefault} onClick={() => onChange(DEFAULT_PARAMS)}>
          Varsayılanlara dön (q = 0,01, penetrans %100)
        </button>
      </details>
    </section>
  );
}
