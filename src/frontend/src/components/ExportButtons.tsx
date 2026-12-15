import { useState } from "react";
import { downloadPng, downloadSvg } from "../export/download";
import { PedigreeCycleError } from "../layout/layout";
import type { Pedigree } from "../pedigree/types";

/** Soyağacını seçim ve vurgu olmadan SVG ya da PNG olarak indirir. */
export function ExportButtons({ pedigree }: { pedigree: Pedigree }) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = async (exporter: (p: Pedigree) => Promise<void>) => {
    setBusy(true);
    setError(null);
    try {
      await exporter(pedigree);
    } catch (err) {
      setError(
        err instanceof PedigreeCycleError ? err.message : "Çizim dışa aktarılamadı. Tekrar deneyin.",
      );
    } finally {
      setBusy(false);
    }
  };

  const disabled = busy || pedigree.individuals.length === 0;
  return (
    <span className="export-actions" role="group" aria-label="Çizimi indir">
      <button type="button" disabled={disabled} onClick={() => void run(downloadSvg)}>
        SVG indir
      </button>
      <button type="button" disabled={disabled} onClick={() => void run(downloadPng)}>
        PNG indir
      </button>
      {error && (
        <span className="editor-error" role="alert">
          {error}
        </span>
      )}
    </span>
  );
}
