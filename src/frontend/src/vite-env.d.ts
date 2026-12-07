/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** "true" ise frontend backend yerine sahte istemciyi (src/api/mock.ts) kullanır. */
  readonly VITE_API_MOCK?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
