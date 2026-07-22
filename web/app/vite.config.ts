import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The preview harness assigns a port via the PORT env var.
const port = Number(process.env.PORT) || 5173;

export default defineConfig(({ command }) => ({
  // Project Pages serve from https://<user>.github.io/fitch-proof-checker/,
  // so the production build needs that subpath as its base; dev stays at
  // root. Asset and worker URLs derive from import.meta.env.BASE_URL, so
  // both modes resolve correctly.
  base: command === "build" ? "/fitch-proof-checker/" : "/",
  plugins: [react()],
  server: { port, host: "127.0.0.1" },
}));
