# Pyodide bridge (WEB_PLAN Phase 1)

Runs the unchanged `fitch_core` Python checker client-side via
[Pyodide](https://pyodide.org/) in a Web Worker. `index.html` is a test
harness for the bridge, not the student UI (that is Phase 2, which will
reuse `fitch-worker.js`).

## Build & run

From the repo root:

```
python -m build --wheel
copy dist\fitch_core-*.whl web\bridge\
python web\bridge\generate_parity_bundle.py
python -m http.server 8341 -d web/bridge
```

Then open <http://localhost:8341/>. Loading needs network access for the
Pyodide CDN (~10 MB, cached by the browser afterwards).

## Parity test

"Run parity test" replays every local `.proof` file through Pyodide and
compares the full validation results with CPython's (recorded in
`parity_bundle.json` by the generator). All files must report
"identical" — this guards against any CPython/WebAssembly platform
difference in the checker.

The wheel and `parity_bundle.json` are build artifacts / contain the
untracked `.proof` content, so both stay out of git.
