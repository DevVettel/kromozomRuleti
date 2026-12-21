import { useMemo, useRef, useState } from "react";
import { layoutPedigree } from "../layout/layout";
import {
  MAX_INDIVIDUALS,
  MAX_LABEL_LENGTH,
  addChild,
  addFounder,
  addSpouse,
  removeIndividual,
  updateIndividual,
  type EditResult,
} from "../pedigree/editor";
import type { Pedigree, Phenotype, Sex } from "../pedigree/types";
import { displayName } from "../pedigree/names";
import { ExportButtons } from "./ExportButtons";
import { PedigreeChart, type ChartHighlight } from "./PedigreeChart";

const SEX_OPTIONS: readonly { value: Sex; label: string }[] = [
  { value: "M", label: "Erkek" },
  { value: "F", label: "Kadın" },
  { value: "U", label: "Bilinmiyor" },
];

const PHENOTYPE_OPTIONS: readonly { value: Phenotype; label: string }[] = [
  { value: "affected", label: "Etkilenmiş" },
  { value: "unaffected", label: "Etkilenmemiş" },
  { value: "unknown", label: "Bilinmiyor" },
];

function isSex(value: string): value is Sex {
  return SEX_OPTIONS.some((o) => o.value === value);
}

function isPhenotype(value: string): value is Phenotype {
  return PHENOTYPE_OPTIONS.some((o) => o.value === value);
}

function positionLabelOf(pedigree: Pedigree, id: string): string {
  try {
    return layoutPedigree(pedigree).nodes.get(id)?.positionLabel ?? id;
  } catch {
    return id;
  }
}

interface PedigreeEditorProps {
  readonly pedigree: Pedigree;
  readonly onChange: (pedigree: Pedigree) => void;
  readonly selectedId: string | null;
  readonly onSelect: (id: string | null) => void;
  readonly highlight?: ChartHighlight;
}

/** Soyağacı state'i üst bileşende tutulur; analiz ve risk panelleri aynı soyağacını okur. */
export function PedigreeEditor({
  pedigree,
  onChange: setPedigree,
  selectedId,
  onSelect: setSelectedId,
  highlight,
}: PedigreeEditorProps) {
  const [error, setError] = useState<string | null>(null);
  const titleRef = useRef<HTMLHeadingElement>(null);

  const selected = pedigree.individuals.find((i) => i.id === selectedId) ?? null;
  const selectedPosition = useMemo(
    () => (selectedId ? positionLabelOf(pedigree, selectedId) : ""),
    [pedigree, selectedId],
  );

  /** Bir düzenleme sonucunu uygular; yeni birey oluştuysa onu seçer. */
  const apply = (result: EditResult, selectCreated = false) => {
    if (!result.ok) {
      setError(result.error);
      return;
    }
    setError(null);
    setPedigree(result.pedigree);
    if (selectCreated && result.createdId) setSelectedId(result.createdId);
  };

  return (
    <section className="editor" aria-labelledby="editor-title">
      <div className="panel-header">
        <h2 id="editor-title" ref={titleRef} tabIndex={-1}>Soyağacı editörü</h2>
        <span className="editor-count">
          <strong>{pedigree.individuals.length}</strong> / {MAX_INDIVIDUALS} birey
        </span>
      </div>

      <div className="editor-toolbar" role="group" aria-label="Kurucu birey ekle ve çizimi indir">
        <div className="founder-actions">
          <span>Kurucu ekle</span>
          <button type="button" onClick={() => apply(addFounder(pedigree, "M"), true)}>
            <i className="pedigree-key" aria-hidden="true" /> Erkek
          </button>
          <button type="button" onClick={() => apply(addFounder(pedigree, "F"), true)}>
            <i className="pedigree-key pedigree-key--circle" aria-hidden="true" /> Kadın
          </button>
          <button type="button" onClick={() => apply(addFounder(pedigree, "U"), true)}>
            <i className="pedigree-key pedigree-key--diamond" aria-hidden="true" /> Cinsiyeti bilinmiyor
          </button>
        </div>
        <ExportButtons pedigree={pedigree} />
      </div>

      {error && (
        <p className="editor-error" role="alert">
          {error}
        </p>
      )}

      <div className="editor-body">
        <div className="pedigree-canvas">
          <PedigreeChart
            pedigree={pedigree}
            selectedId={selectedId}
            onSelect={setSelectedId}
            highlight={highlight}
          />
        </div>

        {selected && (
          <aside className="editor-panel" aria-label="Seçili birey">
            <h3>{displayName(selected.label, selectedPosition)}</h3>

            <label>
              Etiket
              <input
                type="text"
                value={selected.label}
                maxLength={MAX_LABEL_LENGTH}
                placeholder={selectedPosition}
                onChange={(e) => apply(updateIndividual(pedigree, selected.id, { label: e.target.value }))}
              />
            </label>
            <p className="editor-hint">Gerçek isim yazmayın; “Anne”, “Dede” gibi etiketler yeterli. “II-3” gibi adlar otomatik verilir.</p>

            <label>
              Cinsiyet
              <select
                value={selected.sex}
                onChange={(e) => {
                  const sex = e.target.value;
                  if (isSex(sex)) apply(updateIndividual(pedigree, selected.id, { sex }));
                }}
              >
                {SEX_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Fenotip
              <select
                value={selected.phenotype}
                onChange={(e) => {
                  const phenotype = e.target.value;
                  if (isPhenotype(phenotype)) {
                    apply(updateIndividual(pedigree, selected.id, { phenotype }));
                  }
                }}
              >
                {PHENOTYPE_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            </label>

            <div className="editor-actions">
              <button type="button" onClick={() => apply(addSpouse(pedigree, selected.id), true)}>
                Eş ekle
              </button>
              <button type="button" onClick={() => apply(addChild(pedigree, selected.id, "M"), true)}>
                Oğul ekle
              </button>
              <button type="button" onClick={() => apply(addChild(pedigree, selected.id, "F"), true)}>
                Kız ekle
              </button>
              <button type="button" onClick={() => apply(addChild(pedigree, selected.id, "U"), true)}>
                Çocuk ekle (cinsiyet bilinmiyor)
              </button>
              <button
                type="button"
                className="danger"
                onClick={() => {
                  apply(removeIndividual(pedigree, selected.id));
                  setSelectedId(null);
                  // Panel kapanınca odak sayfa başına düşmesin; klavye kullanıcısı editörde kalsın.
                  titleRef.current?.focus();
                }}
              >
                Sil
              </button>
            </div>
          </aside>
        )}
      </div>
      <ul className="pedigree-legend" aria-label="Soyağacı sembolleri">
        <li><i className="pedigree-key" aria-hidden="true" /> Erkek</li>
        <li><i className="pedigree-key pedigree-key--circle" aria-hidden="true" /> Kadın</li>
        <li><i className="pedigree-key pedigree-key--diamond" aria-hidden="true" /> Cinsiyeti bilinmiyor</li>
        <li><i className="pedigree-key pedigree-key--filled" aria-hidden="true" /> Etkilenmiş</li>
      </ul>
    </section>
  );
}
