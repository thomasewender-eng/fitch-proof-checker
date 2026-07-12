/*
 * Live ASCII → logic-symbol replacement, ported from
 * fitch_core/text_processing.py (TextProcessor._CONVERSION_PATTERNS),
 * extended with the `~` and `#` aliases from WEB_PLAN.md.
 *
 * Order matters: longer patterns before their prefixes (<-> before ->).
 */
const CONVERSION_PATTERNS: ReadonlyArray<readonly [string, string]> = [
  ["<->", "↔"],
  ["->", "→"],
  ["|", "∨"],
  ["&", "∧"],
  ["!", "¬"],
  ["~", "¬"],
  ["@", "∀"],
  ["€", "∃"],
  ["#", "⊥"],
];

function replaceWithCursor(
  text: string,
  cursor: number,
  oldPat: string,
  newPat: string,
): [string, number] {
  if (!text.includes(oldPat)) return [text, cursor];
  let out = "";
  let newCursor = cursor;
  let i = 0;
  while (i < text.length) {
    if (text.startsWith(oldPat, i)) {
      if (i < cursor) {
        if (i + oldPat.length <= cursor) newCursor -= oldPat.length - newPat.length;
        else newCursor = out.length + newPat.length;
      }
      out += newPat;
      i += oldPat.length;
    } else {
      out += text[i];
      i += 1;
    }
  }
  return [out, newCursor];
}

/** Convert ASCII shortcuts to logic symbols, keeping the cursor in place. */
export function convertSymbols(text: string, cursor: number): [string, number] {
  let result = text;
  let pos = Math.max(0, Math.min(cursor, text.length));
  for (const [oldPat, newPat] of CONVERSION_PATTERNS) {
    [result, pos] = replaceWithCursor(result, pos, oldPat, newPat);
  }
  return [result, pos];
}

/** Operator palette (clickable backup for the ASCII shortcuts). */
export const PALETTE_SYMBOLS: ReadonlyArray<readonly [string, string]> = [
  ["∧", "and (&)"],
  ["∨", "or (|)"],
  ["¬", "not (! or ~)"],
  ["→", "implies (->)"],
  ["↔", "iff (<->)"],
  ["∀", "for all (@)"],
  ["∃", "exists (€)"],
  ["⊥", "contradiction (#)"],
  ["=", "equals"],
];

/** Inference rules, for the justification autocomplete and rules palette. */
export const RULE_NAMES: ReadonlyArray<string> = [
  "∧I", "∧E", "∨I", "∨E", "¬I", "¬E", "→I", "→E", "↔I", "↔E",
  "⊥I", "⊥E", "∀I", "∀E", "∃I", "∃E", "=I", "=E", "R",
];

/** Tarski's World predicates (name, arity), from fitch_core's evaluator. */
export const TARSKI_PREDICATES: ReadonlyArray<readonly [string, number]> = [
  ["Cube", 1], ["Tet", 1], ["Dodec", 1],
  ["Small", 1], ["Medium", 1], ["Large", 1],
  ["Smaller", 2], ["Larger", 2], ["SameSize", 2],
  ["SameCol", 2], ["SameRow", 2],
  ["LeftOf", 2], ["RightOf", 2], ["FrontOf", 2], ["BackOf", 2],
  ["Adjoins", 2], ["Between", 3],
];
