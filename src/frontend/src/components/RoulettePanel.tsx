import { useEffect, useMemo, useRef, useState } from "react";
import { api, errorMessages } from "../api";
import { toApiPedigree } from "../api/mapping";
import { MAX_SEED, MODE_CODES, type AnalysisParams, type ModeCode, type RouletteResponse, type SimulatedChild } from "../api/types";
import { formatPercent } from "../format";
import { PedigreeCycleError, layoutPedigree } from "../layout/layout";
import { displayName } from "../pedigree/names";
import type { Pedigree } from "../pedigree/types";
import { defaultCouple } from "../roulette/couple";
import { landingRotation } from "../roulette/geometry";
import { ConvergenceChart } from "./ConvergenceChart";
import { MODE_NAMES } from "./modeNames";
import { RouletteWheel } from "./RouletteWheel";

const BATCH_SIZE = 100;
/** CSS'teki dönüş süresinden biraz uzun. */
const SPIN_FALLBACK_MS = 3200;

interface RoulettePanelProps {
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly selectedId: string | null;
}

interface Run {
  readonly pedigree: Pedigree;
  readonly params: AnalysisParams;
  readonly response: RouletteResponse;
}

/** Boşsa `undefined` (sunucu üretir); geçersizse `null`. */
function parseSeed(text: string): number | undefined | null {
  const trimmed = text.trim();
  if (trimmed === "") return undefined;
  if (!/^\d+$/.test(trimmed)) return null;
  const seed = Number(trimmed);
  return seed <= MAX_SEED ? seed : null;
}

const prefersReducedMotion = () =>
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function ChildSymbol({ child, index }: { child: SimulatedChild; index: number }) {
  const label = `${index + 1}. çocuk: ${child.sex === "M" ? "oğul" : "kız"}, ${child.display}, ${child.affected ? "etkilenmiş" : "etkilenmemiş"}`;
  return (
    <li className="child-symbol" title={label} aria-label={label}>
      <svg viewBox="0 0 20 20" aria-hidden="true">
        {child.sex === "M" ? (
          <rect className={`symbol symbol--${child.affected ? "affected" : "unaffected"}`} x="3" y="3" width="14" height="14" />
        ) : (
          <circle className={`symbol symbol--${child.affected ? "affected" : "unaffected"}`} cx="10" cy="10" r="7" />
        )}
      </svg>
    </li>
  );
}

function DrawSummary({ response, nameOf }: { response: RouletteResponse; nameOf: (key: string) => string }) {
  return (
    <p className="roulette-draw">
      Model <strong>{response.mode}</strong> ({MODE_NAMES[response.mode]}) · Ebeveyn genotipleri:{" "}
      {nameOf(response.father.key)} <strong>{response.father.display}</strong>,{" "}
      {nameOf(response.mother.key)} <strong>{response.mother.display}</strong> · Bu çift için
      bir çocuğun etkilenme olasılığı <strong>{formatPercent(response.expected_affected)}</strong>{" "}
      · seed <code>{response.seed}</code>
    </p>
  );
}

export function RoulettePanel({ pedigree, params, selectedId }: RoulettePanelProps) {
  const [chosenFather, setChosenFather] = useState<string | null>(null);
  const [chosenMother, setChosenMother] = useState<string | null>(null);
  const [mode, setMode] = useState<ModeCode | "">("");
  const [seedText, setSeedText] = useState("");
  const [loading, setLoading] = useState<"spin" | "batch" | null>(null);
  const [errors, setErrors] = useState<string[]>([]);
  const [spin, setSpin] = useState<Run | null>(null);
  const [rotation, setRotation] = useState(0);
  const [spinning, setSpinning] = useState(false);
  // Yedek zamanlayıcı: her yeni dönüşte ve dönüş bitince temizlenir, yoksa eski dönüşün
  // zamanlayıcısı yenisini erken bitirir.
  const spinTimer = useRef<number | null>(null);
  const clearSpinTimer = () => {
    if (spinTimer.current !== null) window.clearTimeout(spinTimer.current);
    spinTimer.current = null;
  };
  const endSpin = () => {
    clearSpinTimer();
    setSpinning(false);
  };
  useEffect(() => clearSpinTimer, []);
  const [batch, setBatch] = useState<Run | null>(null);

  // Ekrandaki adlar (etiket ya da "II-3"); API anahtarları da kuşak/sıra etiketidir.
  const { idNames, keyNames } = useMemo(() => {
    const idNames = new Map<string, string>();
    const keyNames = new Map<string, string>();
    try {
      const layout = layoutPedigree(pedigree);
      for (const ind of pedigree.individuals) {
        const key = layout.nodes.get(ind.id)?.positionLabel ?? ind.id;
        idNames.set(ind.id, displayName(ind.label, key));
        keyNames.set(key, displayName(ind.label, key));
      }
    } catch {
      for (const ind of pedigree.individuals) idNames.set(ind.id, ind.label.trim() || ind.id);
    }
    return { idNames, keyNames };
  }, [pedigree]);

  const byId = (id: string | null) =>
    id === null ? undefined : pedigree.individuals.find((i) => i.id === id);
  const suggestion = defaultCouple(pedigree, selectedId);
  const father = byId(chosenFather)?.sex === "M" ? byId(chosenFather) : byId(suggestion?.father ?? null);
  const mother = byId(chosenMother)?.sex === "F" ? byId(chosenMother) : byId(suggestion?.mother ?? null);
  const males = pedigree.individuals.filter((i) => i.sex === "M");
  const females = pedigree.individuals.filter((i) => i.sex === "F");

  const run = async (n: number, kind: "spin" | "batch") => {
    if (!father || !mother) return;
    const seed = parseSeed(seedText);
    if (seed === null) {
      setErrors([`Seed 0 ile ${MAX_SEED.toLocaleString("tr-TR")} arasında bir tam sayı olmalı.`]);
      return;
    }
    setLoading(kind);
    setErrors([]);
    try {
      const { pedigree: request, idToKey } = toApiPedigree(pedigree, params);
      const response = await api.roulette({
        pedigree: request,
        father: idToKey.get(father.id) ?? father.id,
        mother: idToKey.get(mother.id) ?? mother.id,
        ...(mode ? { mode } : {}),
        n,
        ...(seed === undefined ? {} : { seed }),
      });
      if (kind === "batch") {
        setBatch({ pedigree, params, response });
        return;
      }
      const child = response.children[0];
      if (!child) return;
      setSpin({ pedigree, params, response });
      const target = landingRotation(rotation, child.affected, response.expected_affected, response.seed);
      if (prefersReducedMotion()) {
        setRotation(target);
        setSpinning(false);
      } else {
        setSpinning(true);
        // Çark önce yeni dilimlerle çizilsin, dönüş bir sonraki karede başlasın (geçiş görünür olur).
        requestAnimationFrame(() => requestAnimationFrame(() => setRotation(target)));
        // Geçiş bitiş olayı gelmezse (ör. sekme arka planda) sonuç yine de gösterilsin.
        clearSpinTimer();
        spinTimer.current = window.setTimeout(endSpin, SPIN_FALLBACK_MS);
      }
    } catch (err) {
      setErrors(err instanceof PedigreeCycleError ? [err.message] : errorMessages(err));
    } finally {
      setLoading(null);
    }
  };

  const nameOfKey = (key: string) => keyNames.get(key) ?? key;
  const spunChild = spin && !spinning ? spin.response.children[0] : undefined;
  const ready = father !== undefined && mother !== undefined && loading === null && !spinning;
  const staleSpin = spin !== null && (spin.pedigree !== pedigree || spin.params !== params);
  const staleBatch = batch !== null && (batch.pedigree !== pedigree || batch.params !== params);

  return (
    <section className="roulette" aria-labelledby="roulette-title">
      <h2 id="roulette-title">Ruleti çevir</h2>
      <p className="panel-hint">
        Seçilen çiftin varsayımsal çocuklarını kalıtım modeline göre simüle eder. Ebeveyn
        genotipleri soyağacına göre bir kez çekilir; kardeşler aynı ebeveynlerden doğar.
      </p>

      <div className="roulette-controls">
        <label>
          Baba
          <select value={father?.id ?? ""} onChange={(e) => setChosenFather(e.target.value || null)}>
            <option value="">Seçin…</option>
            {males.map((m) => (
              <option key={m.id} value={m.id}>
                {idNames.get(m.id) ?? m.id}
              </option>
            ))}
          </select>
        </label>
        <label>
          Anne
          <select value={mother?.id ?? ""} onChange={(e) => setChosenMother(e.target.value || null)}>
            <option value="">Seçin…</option>
            {females.map((f) => (
              <option key={f.id} value={f.id}>
                {idNames.get(f.id) ?? f.id}
              </option>
            ))}
          </select>
        </label>
        <label>
          Kalıtım modeli
          <select value={mode} onChange={(e) => setMode(e.target.value as ModeCode | "")}>
            <option value="">En olası model (otomatik)</option>
            {MODE_CODES.map((m) => (
              <option key={m} value={m}>
                {m} — {MODE_NAMES[m]}
              </option>
            ))}
          </select>
        </label>
        <label>
          Seed
          <input
            type="text"
            inputMode="numeric"
            value={seedText}
            placeholder="Boşsa rastgele, ör. 42"
            onChange={(e) => setSeedText(e.target.value)}
          />
        </label>
      </div>

      <div className="save-actions">
        <button type="button" className="primary" disabled={!ready} onClick={() => void run(1, "spin")}>
          {loading === "spin" || spinning ? "Çark dönüyor…" : "Ruleti çevir"}
        </button>
        <button type="button" disabled={!ready} onClick={() => void run(BATCH_SIZE, "batch")}>
          {loading === "batch" ? "Simüle ediliyor…" : `${BATCH_SIZE} çocuk simüle et`}
        </button>
        {(!father || !mother) && (
          <span className="panel-hint">Önce bir baba ve bir anne seçin.</span>
        )}
      </div>

      {errors.length > 0 && (
        <div className="editor-error" role="alert">
          {errors.map((message) => (
            <p key={message}>{message}</p>
          ))}
        </div>
      )}

      {(staleBatch || staleSpin) && (
        <p className="stale-note" role="status">
          Soyağacı ya da parametreler simülasyondan sonra değişti; sonuçlar güncel değil.
          Yeniden çevirin.
        </p>
      )}

      {spin && (
        <div className={`roulette-spin${staleSpin ? " roulette--stale" : ""}`}>
          <RouletteWheel
            expectedAffected={spin.response.expected_affected}
            rotation={rotation}
            spinning={spinning}
            onSpinEnd={endSpin}
          />
          <div className="roulette-outcome" aria-live="polite">
            {spunChild ? (
              <>
                <p className="roulette-outcome__title">
                  {spunChild.sex === "M" ? "Bir oğul" : "Bir kız"} doğdu:{" "}
                  <strong>{spunChild.affected ? "etkilenmiş" : "etkilenmemiş"}</strong>
                </p>
                <p>
                  Genotipi <strong>{spunChild.display}</strong>
                </p>
                <DrawSummary response={spin.response} nameOf={nameOfKey} />
                <button type="button" onClick={() => setSeedText(String(spin.response.seed))}>
                  Bu seed'i kullan
                </button>
              </>
            ) : (
              <p role="status">Çark dönüyor…</p>
            )}
          </div>
        </div>
      )}

      {batch && (
        <div className={`roulette-batch${staleBatch ? " roulette--stale" : ""}`}>
          <h3>
            Etkilenen çocuk: {batch.response.affected_count} / {batch.response.n} (
            {formatPercent(batch.response.affected_count / batch.response.n)})
          </h3>
          <DrawSummary response={batch.response} nameOf={nameOfKey} />
          <ConvergenceChart
            items={batch.response.children}
            expectedAffected={batch.response.expected_affected}
          />
          <ul className="child-strip" aria-label="Simüle edilen çocuklar, doğum sırasıyla">
            {batch.response.children.map((child, i) => (
              <ChildSymbol key={i} child={child} index={i} />
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
