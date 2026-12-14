// Mock istemcinin verisi: backend'in gerçek motor çıktısından ürettiği örnek yanıtların
// (`tests/fixtures/`) kopyaları. Kopyaları `npm run fixtures:sync` günceller,
// güncelliklerini `contract.test.ts` denetler. Elle düzenlemeyin.
//
// JSON içe aktarımında TypeScript dizgeleri `string` sayar ("AR" → string); sözleşme
// tiplerine `as` ile daraltılır. Şeklin doğruluğunu sözleşme testi güvenceye alır.

import analyzeRequest from "./fixtures/analyze_request.json";
import analyzeResponse from "./fixtures/analyze_response.json";
import error404 from "./fixtures/error_404_not_found.json";
import error422 from "./fixtures/error_422_structural.json";
import riskChild from "./fixtures/risk_response_child.json";
import riskIndividual from "./fixtures/risk_response_individual.json";
import roulette from "./fixtures/roulette_response.json";
import sampleDetail from "./fixtures/sample_detail_response.json";
import samples from "./fixtures/samples_response.json";
import type {
  AnalyzeResponse,
  ApiErrorBody,
  ApiPedigree,
  RiskResponse,
  RouletteResponse,
  Sample,
  SampleListResponse,
} from "./types";

/** Kistik fibrozis örneği: etkilenmemiş iki ebeveyn, etkilenmiş kız II-2 (yalnızca AR tutarlı). */
export const DEMO_PEDIGREE = analyzeRequest as ApiPedigree;
export const DEMO_ANALYZE_RESPONSE = analyzeResponse as AnalyzeResponse;
/** Hemofili örneğinde III-2'nin riski. */
export const DEMO_INDIVIDUAL_RISK = riskIndividual as RiskResponse;
/** Kistik fibrozis örneğinde I-1 × I-2'nin sonraki çocuğu (AR: %25). */
export const DEMO_CHILD_RISK = riskChild as RiskResponse;
/** Kistik fibrozis örneğinde I-1 × I-2'den 20 çocuk, seed 42. */
export const DEMO_ROULETTE = roulette as RouletteResponse;
export const SAMPLE_LIST = samples as SampleListResponse;
/** Hemofili A örneğinin ayrıntısı. JSON dizisi ikili (tuple) sayılmadığı için `unknown` üzerinden. */
export const SAMPLE_DETAIL = sampleDetail as unknown as Sample;
export const ERROR_422_STRUCTURAL = error422 as ApiErrorBody;
export const ERROR_404_NOT_FOUND = error404 as ApiErrorBody;
