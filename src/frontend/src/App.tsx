import { useState } from "react";
import { AnalysisPanel } from "./components/AnalysisPanel";
import type { ChartHighlight } from "./components/PedigreeChart";
import { PedigreeEditor } from "./components/PedigreeEditor";
import { RiskPanel } from "./components/RiskPanel";
import { SampleLibrary } from "./components/SampleLibrary";
import { ServerStatusBanner } from "./components/ServerStatusBanner";
import { EDUCATIONAL_DISCLAIMER } from "./disclaimer";
import { EMPTY_PEDIGREE, type Pedigree } from "./pedigree/types";

export function App() {
  const [pedigree, setPedigree] = useState<Pedigree>(EMPTY_PEDIGREE);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [highlight, setHighlight] = useState<ChartHighlight | null>(null);

  const changePedigree = (next: Pedigree) => {
    setPedigree(next);
    // Vurgulama eski analizin anahtarlarına dayanır; soyağacı değişince geçersizdir.
    setHighlight(null);
  };

  const loadSample = (next: Pedigree) => {
    changePedigree(next);
    setSelectedId(null);
  };

  return (
    <>
      {/* CLAUDE.md §1: eğitim amaçlı uyarı arayüzde her zaman görünür kalır (sayfa kaysa da). */}
      <p className="disclaimer" role="note">
        {EDUCATIONAL_DISCLAIMER}
      </p>
      <main className="app">
        <h1>Kromozom Ruleti</h1>
        <p>
          Soyağacını çiz, hangi kalıtım modellerinin mümkün olduğunu gerekçesiyle gör, sonraki
          çocuğun riskini hesapla.
        </p>
        <ServerStatusBanner />
        <SampleLibrary onLoad={loadSample} />
        <PedigreeEditor
          pedigree={pedigree}
          onChange={changePedigree}
          selectedId={selectedId}
          onSelect={setSelectedId}
          highlight={highlight ?? undefined}
        />
        <AnalysisPanel pedigree={pedigree} onHighlight={setHighlight} />
        <RiskPanel pedigree={pedigree} selectedId={selectedId} />
      </main>
    </>
  );
}
