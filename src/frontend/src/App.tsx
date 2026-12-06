import { PedigreeEditor } from "./components/PedigreeEditor";
import { EDUCATIONAL_DISCLAIMER } from "./disclaimer";

export function App() {
  return (
    <main className="app">
      <h1>Kromozom Ruleti</h1>
      <p>
        Soyağacını çiz, hangi kalıtım modellerinin mümkün olduğunu gerekçesiyle gör, sonraki
        çocuğun riskini hesapla.
      </p>
      {/* CLAUDE.md §1: eğitim amaçlı uyarı arayüzde her zaman görünür kalır. */}
      <p className="disclaimer" role="note">
        {EDUCATIONAL_DISCLAIMER}
      </p>
      <PedigreeEditor />
    </main>
  );
}
