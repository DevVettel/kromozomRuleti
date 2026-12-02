import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// Geliştirmede /api ve /health istekleri FastAPI'ye yönlendirilir (ADR-03: canlıda tek URL).
const backendUrl = "http://localhost:8000";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": backendUrl,
      "/health": backendUrl,
    },
  },
  test: {
    environment: "node",
  },
});
