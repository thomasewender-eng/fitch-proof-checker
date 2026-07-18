import { useCallback, useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  ProofDoc,
  Row,
  bodyLineNumber,
  citationsAfterDelete,
  citationsAfterInsert,
  emptyDoc,
  fromProofJson,
  newRow,
  normalizeDepths,
  toProofJson,
} from "./model";
import { ProblemEntry, docFromProblem, encodeProblem, problemFromHash } from "./problem";
import { PALETTE_SYMBOLS, RULE_NAMES, TARSKI_PREDICATES, convertSymbols } from "./symbols";
import { BootState, CheckResult, FitchChecker, stageLabel } from "./worker-client";

const AUTOSAVE_KEY = "fitch-proof-autosave";

type Block = "premises" | "body";
type PaletteTab = "symbols" | "rules" | "predicates";

function loadStoredDoc(key: string): ProofDoc | null {
  try {
    const raw = localStorage.getItem(key);
    if (raw) return fromProofJson(JSON.parse(raw));
  } catch {
    /* corrupted autosave — start fresh */
  }
  return null;
}

/** Work on a problem link autosaves under its own key, so a student's
 *  progress survives reloading the link. */
function autosaveKeyFor(problem: ProblemEntry | null): string {
  return problem ? `${AUTOSAVE_KEY}:${problem.key}` : AUTOSAVE_KEY;
}

export default function App() {
  const [problem, setProblem] = useState<ProblemEntry | null>(problemFromHash);
  const [doc, setDoc] = useState<ProofDoc>(() => {
    const entry = problemFromHash();
    if (entry) return loadStoredDoc(autosaveKeyFor(entry)) ?? docFromProblem(entry.problem);
    return loadStoredDoc(AUTOSAVE_KEY) ?? emptyDoc();
  });
  const [boot, setBoot] = useState<BootState>({ phase: "loading", stage: "loading-pyodide" });
  const [results, setResults] = useState<CheckResult | null>(null);
  const [checking, setChecking] = useState(false);
  const [paletteTab, setPaletteTab] = useState<PaletteTab>("symbols");
  const locked = problem?.problem.locked ?? false;

  const checkerRef = useRef<FitchChecker | null>(null);
  if (checkerRef.current === null) checkerRef.current = new FitchChecker(setBoot);

  const docRef = useRef(doc);
  docRef.current = doc;
  const seqRef = useRef(0);
  const inputRefs = useRef(new Map<string, HTMLInputElement>());
  const pendingFocus = useRef<string | null>(null);
  const pendingCursor = useRef<{ key: string; pos: number } | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const registerInput = (key: string) => (el: HTMLInputElement | null) => {
    if (el) inputRefs.current.set(key, el);
    else inputRefs.current.delete(key);
  };

  useLayoutEffect(() => {
    if (pendingFocus.current) {
      inputRefs.current.get(pendingFocus.current)?.focus();
      pendingFocus.current = null;
    }
    if (pendingCursor.current) {
      const { key, pos } = pendingCursor.current;
      const el = inputRefs.current.get(key);
      if (el && document.activeElement === el) el.setSelectionRange(pos, pos);
      pendingCursor.current = null;
    }
  });

  /* ---------- checking ---------- */

  const runCheck = useCallback(() => {
    const seq = ++seqRef.current;
    setChecking(true);
    checkerRef.current!.check(JSON.stringify(toProofJson(docRef.current))).then(
      (res) => {
        if (seq === seqRef.current) {
          setResults(res);
          setChecking(false);
        }
      },
      () => {
        if (seq === seqRef.current) setChecking(false);
      },
    );
  }, []);

  // Debounced auto-check + autosave after every edit.
  useEffect(() => {
    const timer = setTimeout(() => {
      localStorage.setItem(autosaveKeyFor(problem), JSON.stringify(toProofJson(doc)));
      runCheck();
    }, 700);
    return () => clearTimeout(timer);
  }, [doc, problem, runCheck]);

  /* ---------- edits ---------- */

  const updateRow = (block: Block, id: number, patch: Partial<Row>) => {
    setDoc((d) => {
      const rows = d[block].map((r) => (r.id === id ? { ...r, ...patch } : r));
      return { ...d, [block]: block === "body" ? normalizeDepths(rows) : rows };
    });
  };

  const setValueByKey = (key: string, value: string, cursor: number) => {
    const [converted, pos] = convertSymbols(value, cursor);
    if (converted !== value) pendingCursor.current = { key, pos };
    if (key === "goal") {
      setDoc((d) => ({ ...d, goal: converted }));
      return;
    }
    const [field, idStr] = key.split("-");
    const id = Number(idStr);
    const block: Block = docRef.current.premises.some((r) => r.id === id) ? "premises" : "body";
    if (field === "stmt") updateRow(block, id, { statement: converted });
    else if (field === "just") updateRow(block, id, { justification: converted });
    else if (field === "fresh") updateRow(block, id, { freshConstant: converted });
  };

  const onInput = (key: string) => (e: React.ChangeEvent<HTMLInputElement>) => {
    setValueByKey(key, e.target.value, e.target.selectionStart ?? e.target.value.length);
  };

  const insertRowAfter = (block: Block, row: Row) => {
    const fresh = block === "premises" ? newRow("premise") : newRow("inferred", row.depth);
    pendingFocus.current = `stmt-${fresh.id}`;
    setDoc((d) => {
      const rows = [...d[block]];
      const at = rows.findIndex((r) => r.id === row.id) + 1;
      rows.splice(at, 0, fresh);
      // Line number the new row takes; citations of later lines shift +1.
      const insertedAt = block === "premises" ? at + 1 : d.premises.length + at + 1;
      const body = citationsAfterInsert(block === "body" ? rows : d.body, insertedAt);
      return {
        premises: block === "premises" ? rows : d.premises,
        body: normalizeDepths(body),
        goal: d.goal,
      };
    });
  };

  const deleteRow = (block: Block, row: Row) => {
    const nav = navKeys();
    const navIdx = nav.indexOf(`stmt-${row.id}`);
    pendingFocus.current = nav[Math.max(navIdx - 1, 0)] ?? null;
    setDoc((d) => {
      const idx = d[block].findIndex((r) => r.id === row.id);
      const deletedAt = block === "premises" ? idx + 1 : d.premises.length + idx + 1;
      const rows = d[block].filter((r) => r.id !== row.id);
      const body = citationsAfterDelete(block === "body" ? rows : d.body, deletedAt);
      return {
        premises: block === "premises" ? rows : d.premises,
        body: normalizeDepths(body),
        goal: d.goal,
      };
    });
  };

  const indent = (row: Row) => {
    if (row.kind === "assumption") updateRow("body", row.id, { depth: row.depth + 1 });
    else updateRow("body", row.id, { kind: "assumption", depth: row.depth + 1 });
  };

  const dedent = (row: Row) => {
    if (row.kind === "assumption")
      updateRow("body", row.id, { kind: "inferred", depth: row.depth - 1 });
    else if (row.depth > 0) updateRow("body", row.id, { depth: row.depth - 1 });
  };

  /* ---------- keyboard ---------- */

  const navKeys = () => [
    ...docRef.current.premises.map((r) => `stmt-${r.id}`),
    ...docRef.current.body.map((r) => `stmt-${r.id}`),
    "goal",
  ];

  const moveFocus = (fromKey: string, delta: number) => {
    const nav = navKeys();
    const idx = nav.indexOf(fromKey);
    if (idx === -1) return;
    const target = nav[Math.min(Math.max(idx + delta, 0), nav.length - 1)];
    inputRefs.current.get(target)?.focus();
  };

  const onStatementKeyDown =
    (block: Block, row: Row) => (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Enter") {
        e.preventDefault();
        if (e.ctrlKey) runCheck();
        else if (!(locked && block === "premises")) insertRowAfter(block, row);
      } else if (e.key === "ArrowRight" && e.ctrlKey && block === "body") {
        e.preventDefault();
        indent(row);
      } else if (e.key === "ArrowLeft" && e.ctrlKey && block === "body") {
        e.preventDefault();
        dedent(row);
      } else if (
        // An empty sentence is enough to delete the line — a leftover
        // justification or fresh constant shouldn't keep it alive.
        e.key === "Backspace" &&
        row.statement === "" &&
        !(locked && block === "premises")
      ) {
        e.preventDefault();
        deleteRow(block, row);
      } else if (e.key === "ArrowUp" && !e.ctrlKey) {
        e.preventDefault();
        moveFocus(`stmt-${row.id}`, -1);
      } else if (e.key === "ArrowDown" && !e.ctrlKey) {
        e.preventDefault();
        moveFocus(`stmt-${row.id}`, 1);
      }
    };

  const onAuxKeyDown =
    (block: Block, row: Row) => (e: React.KeyboardEvent<HTMLInputElement>) => {
      if (e.key === "Enter") {
        e.preventDefault();
        if (e.ctrlKey) runCheck();
        else insertRowAfter(block, row);
      } else if (e.key === "ArrowRight" && e.ctrlKey && block === "body") {
        e.preventDefault();
        indent(row);
      } else if (e.key === "ArrowLeft" && e.ctrlKey && block === "body") {
        e.preventDefault();
        dedent(row);
      }
    };

  const onGoalKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      e.preventDefault();
      runCheck();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      moveFocus("goal", -1);
    }
  };

  /* ---------- toolbar ---------- */

  const newProof = () => {
    if (!window.confirm("Clear the current proof?")) return;
    if (problem) {
      window.history.replaceState(null, "", window.location.pathname);
      setProblem(null);
    }
    setResults(null);
    setDoc(emptyDoc());
  };

  const shareProblemLink = async () => {
    const encoded = encodeProblem({
      premises: docRef.current.premises.map((r) => r.statement),
      goal: docRef.current.goal,
      locked: true,
    });
    const url = `${window.location.origin}${window.location.pathname}#problem=${encoded}`;
    try {
      await navigator.clipboard.writeText(url);
      window.alert(`Problem link copied to clipboard:\n\n${url}`);
    } catch {
      window.prompt("Copy the problem link:", url);
    }
  };

  const openFile = async (file: File) => {
    try {
      const parsed = JSON.parse(await file.text());
      setResults(null);
      setDoc(fromProofJson(parsed));
    } catch (err) {
      window.alert(`Could not open ${file.name}: ${err}`);
    }
  };

  const saveFile = () => {
    const blob = new Blob([JSON.stringify(toProofJson(doc), null, 2) + "\n"], {
      type: "application/json",
    });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "proof.proof";
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const insertSymbol = (text: string, cursorBack = 0) => {
    const el = document.activeElement as HTMLInputElement | null;
    const key = el?.dataset?.key;
    if (!el || !key || el.readOnly) return;
    const start = el.selectionStart ?? el.value.length;
    const end = el.selectionEnd ?? start;
    const value = el.value.slice(0, start) + text + el.value.slice(end);
    const pos = start + text.length - cursorBack;
    pendingCursor.current = { key, pos };
    setValueByKey(key, value, pos);
  };

  /* ---------- rendering ---------- */

  const lineResult = (bodyIndex: number) =>
    results?.lines?.[String(bodyLineNumber(doc, bodyIndex))];

  const stateIcon = { valid: "✓", invalid: "✗", error: "!", pending: "…" } as const;

  const renderStatus = (bodyIndex: number) => {
    const res = lineResult(bodyIndex);
    if (!res) return <span className="status" />;
    return (
      <span className={`status state-${res.state}`} title={res.message}>
        {stateIcon[res.state] ?? "?"}
        {res.state !== "valid" && res.message ? <em className="msg">{res.message}</em> : null}
      </span>
    );
  };

  const bars = (count: number) =>
    Array.from({ length: count }, (_, i) => <span className="bar" key={i} />);

  const goalRes = results?.goal;

  return (
    <div className="app">
      <header>
        <h1>Fitch Proof Checker</h1>
        <div className="toolbar">
          <button onClick={newProof}>New</button>
          <button onClick={() => fileInputRef.current?.click()}>Open…</button>
          <input
            ref={fileInputRef}
            type="file"
            accept=".proof,.json"
            hidden
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) openFile(f);
              e.target.value = "";
            }}
          />
          <button onClick={saveFile}>Save…</button>
          <button
            onClick={shareProblemLink}
            title="Copy a link that opens the current premises and goal as a locked exercise"
          >
            Link…
          </button>
          <button className="primary" onClick={runCheck} title="Ctrl+Enter">
            Check {checking ? "…" : ""}
          </button>
        </div>
        <div className={`boot boot-${boot.phase}`}>
          {boot.phase === "loading" && <span>{stageLabel(boot.stage)}</span>}
          {boot.phase === "ready" && <span>Python {boot.pythonVersion} ready</span>}
          {boot.phase === "failed" && <span>Checker failed to load: {boot.error}</span>}
        </div>
        {locked && (
          <div className="lock-chip" title="Opened from a problem link">
            🔒 exercise — premises and goal are locked
          </div>
        )}
      </header>

      <div className="palette-bar" onMouseDown={(e) => e.preventDefault()}>
        <div className="palette-tabs">
          {(["symbols", "rules", "predicates"] as const).map((tab) => (
            <button
              key={tab}
              tabIndex={-1}
              className={paletteTab === tab ? "active" : ""}
              onClick={() => setPaletteTab(tab)}
            >
              {tab}
            </button>
          ))}
        </div>
        <div className="palette">
          {paletteTab === "symbols" &&
            PALETTE_SYMBOLS.map(([sym, hint]) => (
              <button key={sym} tabIndex={-1} title={hint} onClick={() => insertSymbol(sym)}>
                {sym}
              </button>
            ))}
          {paletteTab === "rules" &&
            RULE_NAMES.map((rule) => (
              <button
                key={rule}
                tabIndex={-1}
                title="Inserts into the focused justification field"
                onClick={() => insertSymbol(rule)}
              >
                {rule}
              </button>
            ))}
          {paletteTab === "predicates" &&
            TARSKI_PREDICATES.map(([name, arity]) => (
              <button
                key={name}
                tabIndex={-1}
                title={`${name} takes ${arity} argument${arity > 1 ? "s" : ""}`}
                onClick={() => insertSymbol(`${name}(${",".repeat(arity - 1)})`, arity)}
              >
                {name}
              </button>
            ))}
        </div>
      </div>

      <main className="proof">
        {doc.premises.map((row, i) => (
          <div className="prow" key={row.id}>
            <span className="ln">{i + 1}</span>
            {bars(1)}
            <div className="content">
              <input
                className="stmt"
                data-key={`stmt-${row.id}`}
                ref={registerInput(`stmt-${row.id}`)}
                value={row.statement}
                placeholder="premise"
                spellCheck={false}
                readOnly={locked}
                onChange={onInput(`stmt-${row.id}`)}
                onKeyDown={onStatementKeyDown("premises", row)}
              />
            </div>
            <span className="just-label">premise</span>
            <span className="status" />
          </div>
        ))}

        <div className="fitch-bar" />

        {doc.body.map((row, i) => (
          <div className="prow" key={row.id}>
            <span className="ln">{bodyLineNumber(doc, i)}</span>
            {bars(row.depth + 1)}
            <div className={`content${row.kind === "assumption" ? " assumption" : ""}`}>
              {row.kind === "assumption" && (
                <input
                  className="fresh"
                  data-key={`fresh-${row.id}`}
                  ref={registerInput(`fresh-${row.id}`)}
                  value={row.freshConstant}
                  placeholder="c"
                  maxLength={3}
                  title="Boxed fresh constant (for ∀I / ∃E subproofs)"
                  spellCheck={false}
                  onChange={onInput(`fresh-${row.id}`)}
                  onKeyDown={onAuxKeyDown("body", row)}
                />
              )}
              <input
                className="stmt"
                data-key={`stmt-${row.id}`}
                ref={registerInput(`stmt-${row.id}`)}
                value={row.statement}
                placeholder={row.kind === "assumption" ? "assumption" : "sentence"}
                spellCheck={false}
                onChange={onInput(`stmt-${row.id}`)}
                onKeyDown={onStatementKeyDown("body", row)}
              />
            </div>
            {row.kind === "assumption" ? (
              <span className="just-label">assumption</span>
            ) : (
              <input
                className="just"
                data-key={`just-${row.id}`}
                ref={registerInput(`just-${row.id}`)}
                value={row.justification}
                placeholder="rule, e.g. →E 1,2"
                list="rule-names"
                spellCheck={false}
                onChange={onInput(`just-${row.id}`)}
                onKeyDown={onAuxKeyDown("body", row)}
              />
            )}
            <span className="row-tools" onMouseDown={(e) => e.preventDefault()}>
              <button
                tabIndex={-1}
                title="Out of the subproof (Ctrl+←)"
                disabled={row.kind === "inferred" && row.depth === 0}
                onClick={() => dedent(row)}
              >
                ⇤
              </button>
              <button
                tabIndex={-1}
                title="Into a subproof (Ctrl+→)"
                onClick={() => indent(row)}
              >
                ⇥
              </button>
            </span>
            {renderStatus(i)}
          </div>
        ))}
      </main>

      <datalist id="rule-names">
        {RULE_NAMES.map((r) => (
          <option value={r} key={r} />
        ))}
      </datalist>

      <section className="goal-area">
        <label>
          Goal
          <input
            data-key="goal"
            ref={registerInput("goal")}
            value={doc.goal}
            placeholder="goal sentence"
            spellCheck={false}
            readOnly={locked}
            onChange={onInput("goal")}
            onKeyDown={onGoalKeyDown}
          />
        </label>
        {goalRes && (
          <div className={`goal-banner state-${goalRes.state}`}>
            {stateIcon[goalRes.state] ?? "?"} {goalRes.message}
          </div>
        )}
      </section>

      <footer>
        <p>
          Enter: new line · Tab / Shift+Tab: next / previous field · Ctrl+→ / Ctrl+←:
          into / out of a subproof · ↑ / ↓: move between lines · Backspace on an empty
          line: delete it · Ctrl+Enter: check · type{" "}
          <code>&amp; | ! -&gt; &lt;-&gt; @ € #</code> for <code>∧ ∨ ¬ → ↔ ∀ ∃ ⊥</code>
        </p>
      </footer>
    </div>
  );
}
