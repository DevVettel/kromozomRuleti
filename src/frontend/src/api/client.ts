import type {
  AnalyzeResponse,
  ApiErrorBody,
  ApiPedigree,
  HealthResponse,
  RiskRequest,
  RiskResponse,
  RouletteRequest,
  RouletteResponse,
  Sample,
  SampleListResponse,
  SampleSummary,
  SavePedigreeRequest,
  StoredPedigree,
} from "./types";

/** Frontend'in backend'le konuştuğu tek arayüz; gerçek ve mock istemci bunu uygular. */
export interface ApiClient {
  health(): Promise<HealthResponse>;
  analyze(pedigree: ApiPedigree): Promise<AnalyzeResponse>;
  risk(request: RiskRequest): Promise<RiskResponse>;
  roulette(request: RouletteRequest): Promise<RouletteResponse>;
  listSamples(): Promise<readonly SampleSummary[]>;
  getSample(id: string): Promise<Sample>;
  savePedigree(request: SavePedigreeRequest): Promise<StoredPedigree>;
  getPedigree(slug: string): Promise<StoredPedigree>;
  updatePedigree(slug: string, request: SavePedigreeRequest): Promise<StoredPedigree>;
}

/** Backend'in ortak hata gövdesini (`{error: {code, message, details}}`) taşır. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  if (typeof value !== "object" || value === null || !("error" in value)) return false;
  const error: unknown = value.error;
  return (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    typeof error.code === "string" &&
    "message" in error &&
    typeof error.message === "string"
  );
}

/** 422 yapısal hata ayrıntısındaki Türkçe mesajları toplar (varsa). */
export function structuralMessages(error: ApiError): string[] {
  const details: unknown = error.details;
  if (typeof details !== "object" || details === null || !("issues" in details)) return [];
  const issues: unknown = details.issues;
  if (!Array.isArray(issues)) return [];
  return issues.flatMap((issue: unknown) =>
    typeof issue === "object" && issue !== null && "message" in issue && typeof issue.message === "string"
      ? [issue.message]
      : [],
  );
}

/** Arayüzde gösterilecek Türkçe hata satırları: ana mesaj + varsa yapısal sorunlar. */
export function errorMessages(error: unknown): string[] {
  if (error instanceof ApiError) return [error.message, ...structuralMessages(error)];
  return ["Beklenmeyen bir hata oluştu."];
}

type FetchFn = (input: string, init?: RequestInit) => Promise<Response>;

export function createHttpClient(fetchFn: FetchFn = (i, init) => fetch(i, init), baseUrl = ""): ApiClient {
  async function request<T>(path: string, init?: RequestInit): Promise<T> {
    let response: Response;
    try {
      response = await fetchFn(`${baseUrl}${path}`, {
        ...init,
        headers: { "Content-Type": "application/json", ...init?.headers },
      });
    } catch {
      throw new ApiError(0, "network_error", "Sunucuya ulaşılamadı. Bağlantınızı kontrol edin.");
    }

    const body: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      if (isApiErrorBody(body)) {
        throw new ApiError(response.status, body.error.code, body.error.message, body.error.details);
      }
      throw new ApiError(response.status, "http_error", `Sunucu ${response.status} hatası döndürdü.`);
    }
    // Yanıt şekli backend'in pydantic modelleriyle garanti; burada yeniden doğrulamıyoruz.
    return body as T;
  }

  const post = <T>(path: string, payload: unknown): Promise<T> =>
    request<T>(path, { method: "POST", body: JSON.stringify(payload) });

  return {
    health: () => request<HealthResponse>("/health"),
    analyze: (pedigree) => post<AnalyzeResponse>("/api/analyze", pedigree),
    risk: (req) => post<RiskResponse>("/api/risk", req),
    roulette: (req) => post<RouletteResponse>("/api/roulette", req),
    listSamples: async () => (await request<SampleListResponse>("/api/samples")).samples,
    getSample: (id) => request<Sample>(`/api/samples/${encodeURIComponent(id)}`),
    savePedigree: (req) => post<StoredPedigree>("/api/pedigrees", req),
    getPedigree: (slug) => request<StoredPedigree>(`/api/pedigrees/${encodeURIComponent(slug)}`),
    updatePedigree: (slug, req) =>
      request<StoredPedigree>(`/api/pedigrees/${encodeURIComponent(slug)}`, {
        method: "PUT",
        body: JSON.stringify(req),
      }),
  };
}
