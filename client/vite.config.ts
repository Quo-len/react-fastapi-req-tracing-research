import { defineConfig, type ProxyOptions } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// E2E_API_URL lets the Docker test stack point the dev/preview proxy at its own API container.
const apiProxy: ProxyOptions = {
  target: process.env.E2E_API_URL || "http://127.0.0.1:8000",
  bypass(req) {
    // Page navigations belong to the SPA; fetch requests belong to FastAPI.
    if (req.method === "GET" && req.headers.accept?.includes("text/html") && !req.url?.startsWith("/runs/export")) return "/index.html";
  },
};

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // The Docker e2e runner reaches the preview server by its service name "web".
  preview: { allowedHosts: ["web", "localhost", "127.0.0.1"] },
  server: {
    port: 5173,
    proxy: {
      "/health": apiProxy,
      "/config": apiProxy,
      "/datasets": apiProxy,
      "/lab": apiProxy,
      "/sweep": apiProxy,
      "/transfer": apiProxy,
      "/impact": apiProxy,
      "/benchmark": apiProxy,
      "/jobs": apiProxy,
      "/runs": apiProxy,
      "/projects": apiProxy,
      "/tracing": apiProxy,
    },
  },
});
