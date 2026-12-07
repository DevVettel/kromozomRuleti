import { createHttpClient, type ApiClient } from "./client";
import { createMockClient } from "./mock";

// Mock ↔ gerçek backend geçişi tek yerden: src/frontend/.env.local içinde VITE_API_MOCK=true.
export const api: ApiClient =
  import.meta.env.VITE_API_MOCK === "true" ? createMockClient() : createHttpClient();

export { ApiError, errorMessages, structuralMessages, type ApiClient } from "./client";
