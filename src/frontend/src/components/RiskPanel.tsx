import { useMemo, useState } from "react";
import { api, errorMessages } from "../api";
import { toApiPedigree } from "../api/mapping";
import type { AnalysisParams, EstimateSlot, RiskResponse, RiskTarget } from "../api/types";
import { formatPercent } from "../format";
import { PedigreeCycleError, layoutPedigree } from "../layout/layout";
import { partnersOf } from "../pedigree/editor";
import { displayName } from "../pedigree/names";
import type { Individual, Pedigree } from "../pedigree/types";
import { MODE_NAMES } from "./modeNames";

interface RiskRun {
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly response: RiskResponse;
  readonly title: string;
}

interface RiskPanelProps {
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly selectedId: string | null;
}

function RiskTable({
  response,
  slot,
  caption,
}: {
  response: RiskResponse;
  slot: EstimateSlot;
  caption: string;
}) {
  // Yalnızca tutarlı modeller tahmin taşır; tutarsız modeller tabloda yer almaz.
  const rows = response.modes.flatMap((m) => {
    const estimate = m.estimates?.[slot];
    return estimate ? [{ mode: m.mode, posterior: m.posterior, estimate }] : [];
  });
  const average = response.average?.[slot] ?? null;
  return (
    <table className="risk-table">
      <caption>{caption}</caption>
      <thead>
        <tr>
          <th scope="col">Model</th>
          <th scope="col">Model olasılığı</th>
          <th scope="col">Etkilenme</th>
          <th scope="col">Taşıyıcılık</th>
        </tr>
      </thead>
      <tbody>
        {rows.map((m) => (
          <tr key={m.mode}>
            <th scope="row">
              {m.mode} <span className="risk-table__mode">{MODE_NAMES[m.mode]}</span>
            </th>
            <td>{m.posterior === null ? "—" : formatPercent(m.posterior)}</td>
            <td>{formatPercent(m.estimate.affected)}</td>
            <td>{formatPercent(m.estimate.carrier)}</td>
          </tr>
        ))}
      </tbody>
      <tfoot>
        <tr>
          <th scope="row" colSpan={2}>
            Model ortalaması
          </th>
          <td>
            <strong>{average ? formatPercent(average.affected) : "—"}</strong>
          </td>
          <td>
            <strong>{average ? formatPercent(average.carrier) : "—"}</strong>
          </td>
        </tr>
      </tfoot>
    </table>
  );
}

export function RiskPanel({ pedigree, params, selectedId }: RiskPanelProps) {
  const [run, setRun] = useState<RiskRun | null>(null);
  const [loading, setLoading] = useState(false);
  const [errors, setErrors] = useState<string[]>([]);
  const [chosenFather, setChosenFather] = useState<string | null>(null);
  const [chosenMother, setChosenMother] = useState<string | null>(null);

  const names = useMemo(() => {
    const map = new Map<string, string>();
    try {
      const layout = layoutPedigree(pedigree);
      for (const ind of pedigree.individuals) {
        map.set(ind.id, displayName(ind.label, layout.nodes.get(ind.id)?.positionLabel ?? ind.id));
      }
    } catch {
      for (const ind of pedigree.individuals) map.set(ind.id, ind.label.trim() || ind.id);
    }
    return map;
  }, [pedigree]);
  const nameOf = (id: string) => names.get(id) ?? id;

  const byId = (id: string | null): Individual | undefined =>
    id === null ? undefined : pedigree.individuals.find((i) => i.id === id);
  const selected = byId(selectedId);
  const males = pedigree.individuals.filter((i) => i.sex === "M");
  const females = pedigree.individuals.filter((i) => i.sex === "F");

  // Varsayılan çift: seçili birey ve ilk karşı cins eşi. Kullanıcı açılır listelerden değiştirebilir.
  const partner = selected
    ? byId(partnersOf(pedigree, selected.id).find((p) => byId(p)?.sex !== selected.sex) ?? null)
    : undefined;
  const defaultFather = selected?.sex === "M" ? selected : partner?.sex === "M" ? partner : undefined;
  const defaultMother = selected?.sex === "F" ? selected : partner?.sex === "F" ? partner : undefined;
  const father = byId(chosenFather)?.sex === "M" ? byId(chosenFather) : defaultFather;
  const mother = byId(chosenMother)?.sex === "F" ? byId(chosenMother) : defaultMother;

  const stale = run !== null && (run.pedigree !== pedigree || run.params !== params);

  const calculate = async (target: (idToKey: ReadonlyMap<string, string>) => RiskTarget, title: string) => {
    setLoading(true);
    setErrors([]);
    try {
      const { pedigree: request, idToKey } = toApiPedigree(pedigree, params);
      const response = await api.risk({ pedigree: request, target: target(idToKey) });
      setRun({ pedigree, params, response, title });
    } catch (err) {
      setRun(null);
      setErrors(err instanceof PedigreeCycleError ? [err.message] : errorMessages(err));
    } finally {
      setLoading(false);
    }
  };

  const keyOf = (idToKey: ReadonlyMap<string, string>, id: string) => idToKey.get(id) ?? id;

  return (
    <section className="risk" aria-labelledby="risk-title">
      <h2 id="risk-title">Risk hesabı</h2>

      <div className="risk-forms">
        <div className="risk-form">
          <h3>Seçili birey</h3>
          {selected ? (
            <>
              <p>
                <strong>{nameOf(selected.id)}</strong> için etkilenme ve taşıyıcılık olasılığı.
              </p>
              <button
                type="button"
                disabled={loading}
                onClick={() =>
                  void calculate(
                    (m) => ({ type: "individual", key: keyOf(m, selected.id) }),
                    `${nameOf(selected.id)} için risk`,
                  )
                }
              >
                Bireyin riskini hesapla
              </button>
            </>
          ) : (
            <p className="panel-hint">Çizimde bir bireye tıklayarak seçin.</p>
          )}
        </div>

        <div className="risk-form">
          <h3>Varsayımsal çocuk</h3>
          <label>
            Baba
            <select
              value={father?.id ?? ""}
              onChange={(e) => setChosenFather(e.target.value || null)}
            >
              <option value="">Seçin…</option>
              {males.map((m) => (
                <option key={m.id} value={m.id}>
                  {nameOf(m.id)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Anne
            <select
              value={mother?.id ?? ""}
              onChange={(e) => setChosenMother(e.target.value || null)}
            >
              <option value="">Seçin…</option>
              {females.map((f) => (
                <option key={f.id} value={f.id}>
                  {nameOf(f.id)}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            disabled={loading || !father || !mother}
            onClick={() => {
              if (!father || !mother) return;
              void calculate(
                (m) => ({ type: "child", father: keyOf(m, father.id), mother: keyOf(m, mother.id) }),
                `${nameOf(father.id)} × ${nameOf(mother.id)} çiftinin bir sonraki çocuğu`,
              );
            }}
          >
            Oğul ve kız riskini hesapla
          </button>
        </div>
      </div>

      <p className={loading ? undefined : "visually-hidden"} role="status" aria-atomic="true">
        {loading ? "Hesaplanıyor…" : run && !stale ? "Risk hesabı tamamlandı." : ""}
      </p>

      {errors.length > 0 && (
        <div className="editor-error" role="alert">
          {errors.map((message) => (
            <p key={message}>{message}</p>
          ))}
        </div>
      )}

      {run && (
        <div className={`risk-result${stale ? " risk-result--stale" : ""}`}>
          {stale && (
            <p className="stale-note" role="status">
              Soyağacı hesaptan sonra değişti; sonuçlar güncel değil. Yeniden hesaplayın.
            </p>
          )}
          <h3>{run.title}</h3>
          {run.response.average === null && (
            <p className="panel-hint">
              Hiçbir kalıtım modeli bu soyağacıyla tutarlı değil; risk hesaplanamadı.
            </p>
          )}
          {run.response.target.type === "individual" ? (
            <RiskTable response={run.response} slot="individual" caption="Tutarlı modellere göre risk" />
          ) : (
            <div className="risk-children">
              <RiskTable response={run.response} slot="son" caption="Oğul" />
              <RiskTable response={run.response} slot="daughter" caption="Kız" />
            </div>
          )}
          <p className="panel-hint">
            Yalnızca soyağacıyla tutarlı modeller listelenir. Model ortalaması, her modelin
            riskinin o modelin olasılığıyla ağırlıklandırılmış toplamıdır.
          </p>
        </div>
      )}
    </section>
  );
}
