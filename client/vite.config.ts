import { defineConfig, type ProxyOptions } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

const apiProxy: ProxyOptions = {
  target: process.env.E2E_API_URL || "http://127.0.0.1:8000",
  bypass(req) {
    if (
      req.method === "GET" &&
      req.headers.accept?.includes("text/html") &&
      !req.url?.startsWith("/runs/export")
    )
      return "/index.html";
  },
};

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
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
