/*
 * Editable proof document and (de)serialization to the `.proof` JSON format
 * (format_version 2) understood by fitch_core.
 *
 * The editor works on flat row lists with an explicit nesting `depth`:
 *   - premises: always depth 0
 *   - body rows: depth 0 = top proof level; an "assumption" row at depth d
 *     (d >= 1) opens a subproof whose body rows also have depth d
 *
 * Line numbers are never stored — they are recomputed from row order
 * (premises first, then body), matching how fitch_core numbers lines.
 */

export type RowKind = "premise" | "assumption" | "inferred";

export interface Row {
  id: number;
  kind: RowKind;
  statement: string;
  justification: string;
  freshConstant: string;
  depth: number;
}

export interface ProofDoc {
  premises: Row[];
  body: Row[];
  goal: string;
}

let nextRowId = 1;

export function newRow(kind: RowKind, depth = 0): Row {
  return { id: nextRowId++, kind, statement: "", justification: "", freshConstant: "", depth };
}

export function emptyDoc(): ProofDoc {
  return { premises: [newRow("premise")], body: [newRow("inferred")], goal: "" };
}

/**
 * Clamp depths so the rows always describe a well-formed subproof tree:
 * an assumption opens exactly one level below the row before it, and any
 * other row may only stay at or step out of the enclosing level.
 */
export function normalizeDepths(body: Row[]): Row[] {
  let prevDepth = 0;
  return body.map((row) => {
    let depth;
    if (row.kind === "assumption") {
      depth = Math.min(Math.max(row.depth, 1), prevDepth + 1);
    } else {
      depth = Math.min(Math.max(row.depth, 0), prevDepth);
    }
    prevDepth = depth;
    return depth === row.depth ? row : { ...row, depth };
  });
}

/** Line number of a body row index (premises occupy 1..premises.length). */
export function bodyLineNumber(doc: ProofDoc, bodyIndex: number): number {
  return doc.premises.length + bodyIndex + 1;
}

/**
 * Rewrite every line-number citation in a justification. Rule names never
 * contain digits, so every digit run is a line reference (also inside
 * ranges like "4-10"). `mapNum` returns the new number, or null for
 * references to a line that no longer exists — those become "?" so the
 * validator flags them and the student sees what to fix.
 */
export function mapCitations(
  justification: string,
  mapNum: (n: number) => number | null,
): string {
  return justification.replace(/\d+/g, (numStr) => {
    const mapped = mapNum(parseInt(numStr, 10));
    return mapped === null ? "?" : String(mapped);
  });
}

function renumberCitations(rows: Row[], mapNum: (n: number) => number | null): Row[] {
  return rows.map((row) => {
    if (!/\d/.test(row.justification)) return row;
    const updated = mapCitations(row.justification, mapNum);
    return updated === row.justification ? row : { ...row, justification: updated };
  });
}

/** Citation shift for inserting a new line numbered `insertedAt`. */
export function citationsAfterInsert(body: Row[], insertedAt: number): Row[] {
  return renumberCitations(body, (n) => (n >= insertedAt ? n + 1 : n));
}

/** Citation shift for deleting the line numbered `deletedAt`. */
export function citationsAfterDelete(body: Row[], deletedAt: number): Row[] {
  return renumberCitations(body, (n) =>
    n === deletedAt ? null : n > deletedAt ? n - 1 : n,
  );
}

export function toProofJson(doc: ProofDoc): Record<string, unknown> {
  const premises = doc.premises.map((row, i) => ({
    line_number: i + 1,
    statement: row.statement,
    justification: "premise",
    line_type: "premise",
  }));

  // Stack of line numbers of the assumption rows whose subproofs are open.
  const stack: number[] = [];
  const lines = doc.body.map((row, i) => {
    const lineNumber = bodyLineNumber(doc, i);
    if (row.kind === "assumption") {
      while (stack.length >= row.depth) stack.pop();
      const parent = stack.length ? stack[stack.length - 1] : null;
      stack.push(lineNumber);
      return {
        line_number: lineNumber,
        statement: row.statement,
        justification: "",
        line_type: "subproof_start",
        parent_subproof_start_line: parent,
        ...(row.freshConstant ? { fresh_constant: row.freshConstant } : {}),
        // import_from_json only creates a Subproof when this key is present.
        subproof: { depth: row.depth - 1, parent_subproof: parent },
      };
    }
    while (stack.length > row.depth) stack.pop();
    const parent = stack.length ? stack[stack.length - 1] : null;
    return {
      line_number: lineNumber,
      statement: row.statement,
      justification: row.justification,
      line_type: "inferred",
      parent_subproof_start_line: parent,
    };
  });

  return {
    format_version: 2,
    premises,
    lines,
    goal: { statement: doc.goal },
  };
}

interface ProofFileLine {
  line_number?: number;
  statement?: string;
  justification?: string;
  line_type?: string;
  parent_subproof_start_line?: number | null;
  fresh_constant?: string;
}

export function fromProofJson(data: Record<string, unknown>): ProofDoc {
  const premisesIn = (data.premises as ProofFileLine[] | undefined) ?? [];
  const linesIn = (data.lines as ProofFileLine[] | undefined) ?? [];
  const goal = ((data.goal as { statement?: string } | undefined)?.statement ?? "").toString();

  const premises = premisesIn.map((p) => ({
    ...newRow("premise"),
    statement: p.statement ?? "",
  }));

  // depth of each subproof (keyed by its assumption's line number)
  const assumptionDepth = new Map<number, number>();
  const body = linesIn.map((l) => {
    const parent = l.parent_subproof_start_line ?? null;
    const parentDepth = parent !== null ? (assumptionDepth.get(parent) ?? 0) : 0;
    if (l.line_type === "subproof_start") {
      const depth = parentDepth + 1;
      if (l.line_number !== undefined) assumptionDepth.set(l.line_number, depth);
      return {
        ...newRow("assumption", depth),
        statement: l.statement ?? "",
        freshConstant: l.fresh_constant ?? "",
      };
    }
    return {
      ...newRow("inferred", parentDepth),
      statement: l.statement ?? "",
      justification: l.justification ?? "",
    };
  });

  return {
    premises: premises.length ? premises : [newRow("premise")],
    body: normalizeDepths(body.length ? body : [newRow("inferred")]),
    goal,
  };
}
