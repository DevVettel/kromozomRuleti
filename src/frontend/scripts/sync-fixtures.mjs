// Backend'in örnek yanıtlarını (tests/fixtures/) mock istemcinin kullandığı kopyalara aktarır.
// Docker'da frontend tek başına derlendiği için kopyalar src/ altında tutulur; güncelliklerini
// src/api/contract.test.ts denetler. Backend fixture'ları değişince: npm run fixtures:sync
import { copyFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

export const FIXTURES = [
  "analyze_request.json",
  "analyze_response.json",
  "risk_response_individual.json",
  "risk_response_child.json",
  "samples_response.json",
  "sample_detail_response.json",
  "error_422_structural.json",
  "error_404_not_found.json",
  "roulette_request.json",
  "roulette_response.json",
];

const source = new URL("../../../tests/fixtures/", import.meta.url);
const target = new URL("../src/api/fixtures/", import.meta.url);

for (const name of FIXTURES) {
  copyFileSync(fileURLToPath(new URL(name, source)), fileURLToPath(new URL(name, target)));
  console.log(`kopyalandı: ${name}`);
}
