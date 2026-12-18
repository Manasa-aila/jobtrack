import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// The dev proxy makes the API same-origin, so the httpOnly refresh cookie just works.
export default defineConfig({
  plugins: [react()],
  test: { environment: "jsdom" },
  server: {
    port: 5173,
    proxy: { "/api": process.env.API_PROXY_TARGET ?? "http://localhost:8000" },
  },
});
