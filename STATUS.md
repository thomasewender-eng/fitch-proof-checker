# Project status — Fitch Proof Checker web conversion

Last updated: 2026-07-12 (see WEB_PLAN.md for the full plan; this file
tracks where the work actually stands.)

## Summary

The PyQt5 desktop checker is being converted into a fully client-side
web app: the unchanged Python validation core (`fitch_core`) runs in
the browser via Pyodide in a Web Worker; the UI is TypeScript + React
(Vite) under `web/app/`. Phases 0 and 1 are complete; Phase 2 (the
student-facing editor) is well underway and already usable end to end.

## Phase 0 — `fitch_core` package: DONE

- The ten UI-free logic modules live in `fitch_core/` (relative
  imports, no PyQt5); the desktop app imports from the package, so both
  frontends share one checker. Leftover debug prints were removed from
  the core.
- JSON entry point `fitch_core.api.check_proof` (`.proof`
  format_version 2 in → per-line + goal verdicts out) and a CLI:
  `python -m fitch_core check FILE.proof …`
- Pure-Python wheel via `python -m build --wheel` (requires
  Python ≥ 3.10).
- Tests: 33 passing. `test_proof_fixtures.py` pins the full validation
  results of the local `.proof` files against
  `proof_fixture_expectations.json` (regenerate/add with
  `python test_proof_fixtures.py --update [FILE…]`).
- GitHub Actions CI (`.github/workflows/ci.yml`): pytest on Python
  3.10 + 3.12, wheel build with content check.

## Phase 1 — Pyodide bridge: DONE

- `web/bridge/fitch-worker.js`: Web Worker boots Pyodide 0.26.4
  (Python 3.12) from the jsdelivr CDN, installs the wheel via micropip,
  answers `{id, proofJson} → {id, ok, result}`; staged boot progress;
  requests sent during boot are queued, boot failures are surfaced.
- `web/bridge/index.html`: test harness with a parity runner —
  **25/25 local `.proof` files validate identically under CPython and
  Pyodide** (inputs from `generate_parity_bundle.py`, untracked).

## Phase 2 — Web editor (`web/app/`): IN PROGRESS, usable

Done and verified in the browser:

- Fitch-style editor: premises / inferred block / goal, one vertical
  bar per nesting depth, horizontal bar under premises and assumptions,
  boxed fresh-constant input on assumption lines.
- Keyboard-first: Enter = new line, Tab / Shift+Tab = open/close
  subproof, Backspace on an empty line deletes it, arrows move between
  lines, Ctrl+Enter = check.
- Live ASCII→symbol replacement while typing
  (`& | ! ~ -> <-> @ € #` → `∧ ∨ ¬ → ↔ ∀ ∃ ⊥`), three clickable
  palettes (symbols / rules / Tarski's World predicates), rule-name
  autocomplete on justification fields.
- Per-line ✓/✗/! with the validator's message inline, goal banner;
  auto-check debounced 700 ms after each edit (checks queue during
  Pyodide boot).
- **Citation renumbering**: inserting a line shifts every justification
  reference to a later line by +1 (incl. range bounds like `4-10`);
  deleting shifts by −1 and turns references to the deleted line into
  `?`, which the checker flags.
- Persistence: autosave to localStorage; Open/Save `.proof`
  (format_version 2, fully compatible with the desktop app).
- **Problem links**: the Link… button encodes premises + goal into
  `#problem=…`; opening such a link locks premises and goal, students'
  work autosaves per problem; New exits problem mode.

Still open in Phase 2: recent-proofs list, built-in exercise browser,
click-to-cite line numbers, LaTeX export (nice-to-have).

## Phase 3 — Deployment: NOT STARTED, decided

- **Decision (2026-07-12): host publicly on GitHub Pages under the
  owner's GitHub account.** (Login-gating via mygit.th-deg.de GitLab
  Pages was considered and dropped — no student data leaves the
  browser, exercise solutions are not in the repo, and public hosting
  avoids login friction.)
- To do: push the repo to GitHub, add a Pages deploy job (build wheel →
  sync assets → `vite build` → publish `web/app/dist/`), set the Vite
  `base` path for project pages, then service worker + pilot.

## Development quick reference

```
# core tests                    (repo root)
python -m pytest -q

# web app dev server            (web/app/; syncs worker + wheel first)
npm run dev

# rebuild the wheel after changing fitch_core
python -m build --wheel
```

Repo conventions:

- **No `.proof` file is tracked** (exercise solutions stay private).
  Fixture/parity tooling reads whatever `.proof` files exist locally
  and skips them elsewhere (CI runs fixture tests as skips).
- `web/bridge/fitch-worker.js` is the single worker source;
  `web/app/scripts/sync-assets.mjs` copies it + the wheel into
  `web/app/public/` on every dev/build.
- The editor serializes to `.proof` v2; assumption lines must carry the
  `subproof: {depth, parent_subproof}` key or `import_from_json` will
  not create subproofs.
