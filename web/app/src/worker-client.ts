/*
 * Promise wrapper around the Pyodide worker (public/fitch-worker.js, single
 * source in web/bridge/). The worker queues check requests internally until
 * Python is up, so check() can be called at any time after construction.
 */

export interface LineResult {
  state: "valid" | "invalid" | "error" | "pending";
  message: string;
}

export interface CheckResult {
  lines: Record<string, LineResult>;
  goal: LineResult;
}

export type BootState =
  | { phase: "loading"; stage: string }
  | { phase: "ready"; pythonVersion: string }
  | { phase: "failed"; error: string };

const STAGE_LABELS: Record<string, string> = {
  "loading-pyodide": "Downloading the Python runtime …",
  "starting-python": "Starting Python …",
  "loading-micropip": "Loading the package installer …",
  "installing-fitch-core": "Installing the proof checker …",
};

export function stageLabel(stage: string): string {
  return STAGE_LABELS[stage] ?? stage;
}

interface Pending {
  resolve: (result: CheckResult) => void;
  reject: (error: Error) => void;
}

export class FitchChecker {
  private worker: Worker;
  private pending = new Map<number, Pending>();
  private nextId = 1;

  constructor(onBootState: (state: BootState) => void) {
    // BASE_URL ends with a slash ("/" in dev, "/fitch-proof-checker/" in
    // the Pages build), so the worker resolves under the deployed subpath.
    this.worker = new Worker(`${import.meta.env.BASE_URL}fitch-worker.js`);
    this.worker.addEventListener("message", (event: MessageEvent) => {
      const data = event.data;
      if (data.type === "progress") {
        onBootState({ phase: "loading", stage: data.stage });
        return;
      }
      if (data.type === "ready") {
        onBootState({ phase: "ready", pythonVersion: String(data.pythonVersion).split(" ")[0] });
        return;
      }
      if (data.type === "boot-error") {
        onBootState({ phase: "failed", error: data.error });
        return;
      }
      const entry = this.pending.get(data.id);
      if (!entry) return;
      this.pending.delete(data.id);
      if (data.ok) entry.resolve(data.result as CheckResult);
      else entry.reject(new Error(data.error));
    });
    this.worker.addEventListener("error", (event) => {
      onBootState({ phase: "failed", error: event.message || "worker error" });
    });
  }

  check(proofJson: string): Promise<CheckResult> {
    return new Promise((resolve, reject) => {
      const id = this.nextId++;
      this.pending.set(id, { resolve, reject });
      this.worker.postMessage({ id, proofJson });
    });
  }
}
