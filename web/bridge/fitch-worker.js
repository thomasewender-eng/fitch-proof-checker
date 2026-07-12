/*
 * Web Worker that runs the Python proof checker (fitch_core) via Pyodide.
 *
 * Protocol (all messages are structured-clone objects):
 *   -> { id, proofJson }                     check a proof (.proof format_version 2 JSON string)
 *   <- { type: "progress", stage }           boot progress: "loading-pyodide" | "starting-python"
 *                                            | "loading-micropip" | "installing-fitch-core"
 *   <- { type: "ready", pythonVersion }      sent once after boot
 *   <- { type: "boot-error", error }         boot failed (e.g. wheel missing, CDN unreachable)
 *   <- { id, ok: true, result }              result = { lines: {...}, goal: {...} }
 *   <- { id, ok: false, error }
 *
 * Requests sent before boot finishes are queued (await pyodideReady) and
 * answered once Python is up.
 *
 * The wheel next to this file must match the built package:
 *   python -m build --wheel && copy dist\fitch_core-*.whl web\bridge\
 */

const PYODIDE_VERSION = "0.26.4";
const WHEEL = "fitch_core-0.82.0-py3-none-any.whl";

function progress(stage) {
  self.postMessage({ type: "progress", stage });
}

progress("loading-pyodide");
importScripts(`https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/pyodide.js`);

const pyodideReady = (async () => {
  progress("starting-python");
  const pyodide = await loadPyodide();
  progress("loading-micropip");
  await pyodide.loadPackage("micropip");
  progress("installing-fitch-core");
  const micropip = pyodide.pyimport("micropip");
  await micropip.install(new URL(WHEEL, self.location).href);
  pyodide.runPython("from fitch_core.api import check_proof");
  self.postMessage({
    type: "ready",
    pythonVersion: pyodide.runPython("import sys; sys.version"),
  });
  return pyodide;
})();

pyodideReady.catch((error) => {
  self.postMessage({ type: "boot-error", error: String(error) });
});

self.onmessage = async (event) => {
  const { id, proofJson } = event.data;
  try {
    const pyodide = await pyodideReady;
    const checkProof = pyodide.globals.get("check_proof");
    const resultJson = checkProof(proofJson);
    self.postMessage({ id, ok: true, result: JSON.parse(resultJson) });
  } catch (error) {
    self.postMessage({ id, ok: false, error: String(error) });
  }
};
