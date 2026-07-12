# Plan: Fitch Proof Checker as an Online Tool

Goal: a browser-based Fitch proof editor in the style of
https://proofs.openlogicproject.org/, keeping this project's logic
exactly (rule names, boxed constants for ∀I/∃E, B&E dialect, Tarski's
World predicates), replacing the PyQt5 desktop UI that students found
hard to use.

Status of the codebase (2026-07): all inference rules are implemented
and tested in `proof_validation.py` (incl. citation ranges, scope /
availability checks, fresh-constant discipline). The core logic —
`proof_model.py`, `proof_structure.py`, `proof_validation.py`,
`proof_validation_service.py`, `predicate_parser.py`,
`predicate_evaluator.py`, `predicate_registry.py`, `fol_dialect.py`,
`validation_states.py` — is entirely PyQt5-free. A versioned JSON
`.proof` format (format_version 2) exists, along with a library of
exercise `.proof` files. **The remaining work is almost purely
frontend.**

---

## 1. Recommended architecture

**Frontend:** TypeScript + React (Vite build), fully client-side.
**Proof-checking logic:** the existing Python modules, unchanged, run in
the browser via **Pyodide** (CPython on WebAssembly) inside a Web Worker.
**Hosting:** static files only — GitHub Pages or THD web space.
No backend, no accounts, no server maintenance, no student data leaving
the browser.

Why:

- The validator is ~90 KB of carefully debugged, tested logic (subproof
  scoping, freshness, substitution/capture, dialect rules). Rewriting it
  in TypeScript would discard exactly the part of the project that is
  finished and verified. With Pyodide it runs 1:1 in the browser.
- Python remains the single source of truth: desktop app, web app, and
  any grading scripts share the same checker.
- Pyodide costs ~5–10 s on the first page load (cached afterwards; a
  service worker makes later loads instant and offline-capable).
  Validation itself is fast; only the load is slow, and a loading screen
  covers it.

Rejected alternatives: a FastAPI backend (needs a maintained THD server;
downtime risk during homework deadlines) and a TypeScript rewrite
(re-implements and re-verifies the one component that is already done).

### Division of labour between JS and Python

- **Python (Pyodide, in a worker):** everything semantic — parsing,
  rule validation, goal checking, loading/saving `.proof` v2.
- **TypeScript (UI thread):** everything interactive — editing, symbol
  auto-replacement while typing, subproof layout, palettes. No
  per-keystroke round-trips to Python; validation is invoked on
  "Check" and/or debounced after edits.

---

## 2. Phase 0 — Package the core as `fitch_core` (2–4 days)

1. Move the nine logic modules listed above into a `fitch_core/`
   package with relative imports; the PyQt app imports from it so both
   frontends stay in sync. (Split the Qt-free parts out of
   `text_processing.py` — symbol map, justification parsing — and
   `file_operations.py` — JSON (de)serialization — into the package too.)
2. Add one JSON entry point for the web UI, wrapping the existing
   `ProofValidationService`:
   `check_proof(proof_json: str) -> results_json`
   (per line: valid/invalid/error + message, as already produced by
   `ValidationFeedback`; plus the goal verdict).
   The input format **is** the existing `.proof` format_version 2 —
   no new format needed.
3. Make the existing test suite (`test_proof_validation*.py`, …) run
   against the package in CI; add the exercise `.proof` files in the
   repo as end-to-end regression fixtures ("this file validates fully",
   "the *_bug.proof files report exactly these errors").
4. Build the package as a wheel (pure Python → trivial) for Pyodide to
   load.

## 3. Phase 1 — Pyodide bridge (2–3 days)

1. Web Worker that boots Pyodide, installs the `fitch_core` wheel, and
   exposes `check(proofJson)` via postMessage.
2. Smoke test in the browser: every exercise `.proof` file in the repo
   validates identically under CPython and Pyodide (guards against any
   platform difference).
3. Loading/progress UI while Pyodide initializes.

## 4. Phase 2 — Web frontend (2–3 weeks; the student-facing fix)

Feature parity with the current GUI (v0.82), redesigned for ease of use:

1. **Proof editor**
   - Premises block, inferred-sentences block, goal line with
     "Check Goal" — same mental model as today.
   - Proper Fitch rendering: one vertical line per nesting depth with a
     horizontal bar under each assumption (crisper than the current
     nested boxes, and familiar from the textbook).
   - Subproof assumption lines with the **fresh-constant selector**
     (the boxed constant, as in the current dropdown) rendered as the
     textbook box next to the assumption.
   - Justification input: rule + cited lines/ranges in the current
     syntax (`∀E1`, `∃E2, 3-5`, `¬I2-6`), with an autocomplete dropdown
     of the rules so students don't need to memorize the syntax; clicking
     line numbers to cite them is a nice-to-have.
   - **Keyboard-first** (the actual student complaint): Enter = new
     line, Tab / Shift-Tab = open/close subproof, Ctrl+Enter = check,
     arrows move between lines, Backspace on empty line deletes it.
   - Live ASCII→symbol replacement while typing (reuse the mapping from
     `text_processing.py`): `&`→∧, `|`→∨, `~`/`!`→¬, `->`→→, `<->`→↔,
     `@`→∀, `€`→∃, `#`→⊥ — with the three palettes (rules, operators,
     Tarski's World predicates: Cube…Adjoins) kept as clickable backup.
2. **Feedback**
   - Per-line ✓/✗ as today, but with the validator's message shown
     inline/on hover — the messages already exist in
     `ValidationFeedback`, the current GUI just doesn't surface them.
   - Goal banner using the existing goal-check semantics.
3. **Persistence & distribution**
   - Autosave to localStorage; "recent proofs" (port of
     `recent_proofs.py` semantics).
   - Open/save `.proof` v2 files — full compatibility with the desktop
     app and all existing exercise files.
   - **Problem links**: premises + goal (+ optional locked lines)
     encoded in the URL → homework handed out as a link; students
     submit the downloaded `.proof` file.
   - Built-in exercise list fed by the repo's `.proof` files.
4. LaTeX export (nice-to-have).

## 5. Phase 3 — Deployment & course integration (3–5 days)

1. GitHub Actions: pytest (CPython) + bridge tests (Pyodide) + frontend
   build → deploy to GitHub Pages / THD server on push.
2. Service worker for instant cached loads and offline use.
3. Pilot with a small student group before the semester; iterate on
   editor ergonomics based on their feedback.

---

## 6. Effort estimate

| Phase | Content | Estimate |
|---|---|---|
| 0 | `fitch_core` package + JSON entry point + CI | 2–4 days |
| 1 | Pyodide worker bridge + parity smoke tests | 2–3 days |
| 2 | Web editor UI (parity + ergonomics) | 2–3 weeks |
| 3 | Deploy, exercises, pilot | 3–5 days |

Total ≈ 4–5 weeks of focused work, dominated by the UI.

## 7. Decisions to confirm

- Hosting: GitHub Pages vs. THD web space (both fine GDPR-wise —
  everything runs client-side).
- Keep the PyQt5 GUI maintained alongside the web app (cheap once both
  consume `fitch_core`), or freeze it after the web version is stable?
- Should homework links lock the premises/goal against editing?
- Repo hygiene: the project is not yet a git repository — initialize
  one before Phase 0 so the refactor is safe and CI/deploy works.
  (Also: an outdated copy of the project exists in the OneDrive folder
  `THD/00_Computational_Logic/FitchProofCheckerOnline` — archive or
  delete it to avoid editing the wrong tree.)
