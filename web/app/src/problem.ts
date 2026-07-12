/*
 * Problem links: premises + goal (+ locked flag) encoded in the URL hash,
 * so homework can be handed out as a plain link (WEB_PLAN Phase 2.3).
 *
 * Format: #problem=<base64url of UTF-8 JSON {premises, goal, locked}>
 */

import { ProofDoc, newRow } from "./model";

export interface Problem {
  premises: string[];
  goal: string;
  locked: boolean;
}

export function encodeProblem(problem: Problem): string {
  const bytes = new TextEncoder().encode(JSON.stringify(problem));
  let binary = "";
  for (const b of bytes) binary += String.fromCharCode(b);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function decodeProblem(encoded: string): Problem | null {
  try {
    const b64 = encoded.replace(/-/g, "+").replace(/_/g, "/");
    const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
    const parsed = JSON.parse(new TextDecoder().decode(bytes));
    if (!Array.isArray(parsed.premises) || typeof parsed.goal !== "string") return null;
    return {
      premises: parsed.premises.map(String),
      goal: parsed.goal,
      locked: Boolean(parsed.locked),
    };
  } catch {
    return null;
  }
}

export interface ProblemEntry {
  problem: Problem;
  /** The encoded form — also used to key the per-problem autosave. */
  key: string;
}

export function problemFromHash(): ProblemEntry | null {
  const match = window.location.hash.match(/#problem=([A-Za-z0-9_-]+)/);
  if (!match) return null;
  const problem = decodeProblem(match[1]);
  return problem ? { problem, key: match[1] } : null;
}

export function docFromProblem(problem: Problem): ProofDoc {
  const premises = problem.premises.map((statement) => ({
    ...newRow("premise"),
    statement,
  }));
  return {
    premises: premises.length ? premises : [newRow("premise")],
    body: [newRow("inferred")],
    goal: problem.goal,
  };
}
