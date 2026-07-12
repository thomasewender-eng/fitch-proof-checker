import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The preview harness assigns a port via the PORT env var.
const port = Number(process.env.PORT) || 5173;

export default defineConfig({
  plugins: [react()],
  server: { port, host: "127.0.0.1" },
});
