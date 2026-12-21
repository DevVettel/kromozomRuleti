import { useEffect, useRef, useState } from "react";
import { api, errorMessages } from "./api";
import { fromApiPedigree } from "./api/mapping";
import { DEFAULT_PARAMS, type AnalysisParams } from "./api/types";
import heroArtwork from "./assets/kalitim-hero.webp";
import { AnalysisPanel } from "./components/AnalysisPanel";
import type { ChartHighlight } from "./components/PedigreeChart";
import { ParamsPanel } from "./components/ParamsPanel";
import { PedigreeEditor } from "./components/PedigreeEditor";
import { RiskPanel } from "./components/RiskPanel";
import { RoulettePanel } from "./components/RoulettePanel";
import { SampleLibrary } from "./components/SampleLibrary";
import { SavePanel, type SavedDocument } from "./components/SavePanel";
import { ServerStatusBanner } from "./components/ServerStatusBanner";
import { EDUCATIONAL_DISCLAIMER } from "./disclaimer";
import { EMPTY_PEDIGREE, type Pedigree } from "./pedigree/types";
import { SHARE_PARAM, readSlug, shareUrl } from "./share";

/** Adres çubuğunu sayfayı yenilemeden günceller: kayıtlı belge açıkken `?p=<slug>`. */
function syncAddressBar(slug: string | null) {
  let next = window.location.href;
  if (slug) {
    next = shareUrl(next, slug);
  } else {
    const url = new URL(next);
    url.searchParams.delete(SHARE_PARAM);
    next = url.toString();
  }
  if (next !== window.location.href) window.history.replaceState(null, "", next);
}

export function App() {
  const [pedigree, setPedigree] = useState<Pedigree>(EMPTY_PEDIGREE);
  const [params, setParams] = useState<AnalysisParams>(DEFAULT_PARAMS);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [highlight, setHighlight] = useState<ChartHighlight | null>(null);
  // Yeni belge yüklenince artar: paneller sıfırdan başlar (eski seçim ve sonuçlar kalmaz).
  const [documentId, setDocumentId] = useState(0);
  const [saved, setSaved] = useState<SavedDocument | null>(null);
  const [initialSlug] = useState(() => readSlug(window.location.search));
  const [opening, setOpening] = useState(initialSlug !== null);
  const [openErrors, setOpenErrors] = useState<string[]>([]);
  // Kullanıcı bağlantı açılırken çizmeye ya da başka belge yüklemeye başladıysa, geç gelen
  // kayıt onun işinin üzerine yazılmasın.
  const userTookOver = useRef(false);

  const editPedigree = (next: Pedigree) => {
    userTookOver.current = true;
    changePedigree(next);
  };

  const changePedigree = (next: Pedigree) => {
    setPedigree(next);
    // Vurgulama eski analizin anahtarlarına dayanır; soyağacı değişince geçersizdir.
    setHighlight(null);
  };

  const loadDocument = (
    next: Pedigree,
    nextParams: AnalysisParams,
    savedDocument: SavedDocument | null,
  ) => {
    changePedigree(next);
    setParams(nextParams);
    setSelectedId(null);
    setSaved(savedDocument);
    setDocumentId((d) => d + 1);
    setOpenErrors([]);
    syncAddressBar(savedDocument?.record.slug ?? null);
  };

  // Paylaşım bağlantısıyla açıldıysa kayıtlı soyağacını yükle.
  useEffect(() => {
    if (initialSlug === null) return;
    let cancelled = false;
    api
      .getPedigree(initialSlug)
      .then((record) => {
        if (cancelled || userTookOver.current) return;
        const loaded = fromApiPedigree(record.pedigree);
        loadDocument(loaded, record.pedigree.params, { record, pedigree: loaded });
      })
      .catch((err: unknown) => {
        if (!cancelled) setOpenErrors(errorMessages(err));
      })
      .finally(() => {
        if (!cancelled) setOpening(false);
      });
    return () => {
      cancelled = true;
    };
    // loadDocument her render'da yenidir; bağlantı yalnızca açılışta bir kez okunur.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSlug]);

  const onSaved = (next: SavedDocument) => {
    setSaved(next);
    setOpenErrors([]);
    syncAddressBar(next.record.slug);
  };

  return (
    <>
      <a className="skip-link" href="#editor-title">Soyağacına geç</a>
      <header className="site-header" id="baslangic">
        <div className="site-header__inner">
          <a className="brand" href="#baslangic">
            <span className="pedigree-mark" aria-hidden="true"><i /><i /><i /></span>
            Kromozom <span>Ruleti</span>
          </a>
          <nav className="site-nav" aria-label="Çalışma alanı">
            <a href="#editor-title">Soyağacı</a>
            <a href="#analysis-title">Analiz</a>
            <a href="#risk-title">Risk</a>
            <a href="#roulette-title">Rulet</a>
          </nav>
          <a className="header-save" href="#save-title">
            Kaydet ve paylaş <span aria-hidden="true">↗</span>
          </a>
        </div>
      </header>
      {/* Eğitim uyarısı sayfa kaydırılırken görünür kalır. */}
      <p className="disclaimer" role="note">
        <span className="disclaimer__icon" aria-hidden="true">i</span>
        {EDUCATIONAL_DISCLAIMER}
      </p>
      <main className="app">
        <section className="hero" aria-labelledby="page-title">
          <img className="hero__art" src={heroArtwork} alt="" fetchPriority="high" />
          <div className="hero__content">
            <h1 id="page-title">Soyağacını çiz,<br /><span>kalıtımı keşfet.</span></h1>
            <p>Altı kalıtım modelini karşılaştır, çocuk riskini hesapla ve sonuçları ruletle simüle et.</p>
            <div className="hero__actions">
              <a href="#editor-title">Soyağacına başla <span aria-hidden="true">↓</span></a>
              <a href="#samples-title">Örnekleri aç <span aria-hidden="true">↗</span></a>
            </div>
          </div>
        </section>
        <ServerStatusBanner />
        {opening && <p role="status">Paylaşılan soyağacı açılıyor…</p>}
        {openErrors.length > 0 && (
          <div className="editor-error" role="alert">
            <p>Paylaşım bağlantısındaki soyağacı açılamadı.</p>
            {openErrors.map((message) => (
              <p key={message}>{message}</p>
            ))}
          </div>
        )}
        <div className="workspace">
          <PedigreeEditor
            pedigree={pedigree}
            onChange={editPedigree}
            selectedId={selectedId}
            onSelect={setSelectedId}
            highlight={highlight ?? undefined}
          />
          <aside className="workspace-sidebar" aria-label="Örnekler ve model ayarları">
            <SampleLibrary
              onLoad={(next, nextParams) => {
                userTookOver.current = true;
                loadDocument(next, nextParams, null);
                document.getElementById("editor-title")?.focus();
              }}
            />
            <ParamsPanel params={params} onChange={setParams} />
          </aside>
        </div>
        <AnalysisPanel
          key={`analysis-${documentId}`}
          pedigree={pedigree}
          params={params}
          onHighlight={setHighlight}
        />
        <div className="prediction-panels">
          <RiskPanel
            key={`risk-${documentId}`}
            pedigree={pedigree}
            params={params}
            selectedId={selectedId}
          />
          <RoulettePanel
            key={`roulette-${documentId}`}
            pedigree={pedigree}
            params={params}
            selectedId={selectedId}
          />
        </div>
        <SavePanel
          key={`save-${documentId}`}
          pedigree={pedigree}
          params={params}
          saved={saved}
          onSaved={onSaved}
        />
      </main>
    </>
  );
}
