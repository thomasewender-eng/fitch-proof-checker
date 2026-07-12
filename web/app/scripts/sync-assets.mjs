// Copies the Pyodide worker (single source: web/bridge/fitch-worker.js) and
// the built fitch_core wheel into public/ so the dev server / build can serve
// them. Runs automatically via the predev/prebuild npm hooks.
import { copyFileSync, mkdirSync, readdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const appDir = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const repoRoot = path.resolve(appDir, "..", "..");
const publicDir = path.join(appDir, "public");
mkdirSync(publicDir, { recursive: true });

copyFileSync(
  path.join(repoRoot, "web", "bridge", "fitch-worker.js"),
  path.join(publicDir, "fitch-worker.js"),
);

const distDir = path.join(repoRoot, "dist");
let wheel;
try {
  wheel = readdirSync(distDir).find((f) => f.endsWith(".whl"));
} catch {
  wheel = undefined;
}
if (!wheel) {
  console.error("No wheel in dist/ — run from the repo root: python -m build --wheel");
  process.exit(1);
}
copyFileSync(path.join(distDir, wheel), path.join(publicDir, wheel));
console.log(`synced fitch-worker.js and ${wheel} into public/`);
