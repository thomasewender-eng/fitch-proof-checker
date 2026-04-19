"""
Validation logic for Fitch-style natural deduction proofs.

This module keeps parsing and rule checking separate from proof line/subproof
organization in `proof_model.py`.
"""

import re

from fol_dialect import is_fol_atomic_term, is_fol_name, iter_dialect_names
from predicate_parser import PredicateParser


class ProofValidator:
    """Rule validator operating on a `Proof` model instance."""

    _IDENT_TERM_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

    def __init__(self, proof):
        self.proof = proof
        self._predicate_parser = PredicateParser()

    def __getattr__(self, name):
        return getattr(self.proof, name)

    def _parse_disjunction_elimination_citations(self, justification: str):
        text = (justification or "").strip()
        if not text:
            return None

        lowered = text.lower()
        prefixes = [
            "or elimination",
            "or elim",
            "∨ elimination",
            "∨ elim",
            "∨e",
            "|e",
        ]
        matched_prefix = None
        for prefix in prefixes:
            if lowered.startswith(prefix):
                matched_prefix = text[: len(prefix)]
                break
        if matched_prefix is None:
            return None

        tail = text[len(matched_prefix) :].strip()
        if tail.startswith(":") or tail.startswith(","):
            tail = tail[1:].strip()
        if not tail:
            return []

        parts = [p.strip() for p in re.split(r"\s*,\s*", tail) if p.strip()]
        if len(parts) <= 1:
            parts = [p.strip() for p in re.split(r"\s+", tail) if p.strip()]
        if not parts:
            return []

        try:
            disjunction_line = int(parts[0])
        except ValueError:
            return []

        refs = [disjunction_line]
        for token in parts[1:]:
            normalized = token.replace("–", "-").replace("—", "-")
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", normalized)
            if m:
                refs.extend([int(m.group(1)), int(m.group(2))])
                continue
            if normalized.isdigit():
                n = int(normalized)
                refs.extend([n, n])
                continue
            return []
        return refs

    def _parse_negation_introduction_citations(self, justification: str):
        """Parse ¬I 2-9 or ¬I 2,9 (subproof from assumption line to last line)."""
        text = (justification or "").strip()
        if not text:
            return None

        def _range_from_tail(tail: str):
            if not tail:
                return None
            if tail.startswith(":") or tail.startswith(","):
                tail = tail[1:].strip()
            if not tail:
                return None
            normalized = tail.replace("–", "-").replace("—", "-")
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", normalized)
            if not m:
                m = re.match(r"^(\d+)\s*,\s*(\d+)$", normalized)
            if m:
                return "¬I", [int(m.group(1)), int(m.group(2))]
            return None

        for pat in (
            r"^¬\s*Intro\s*:?\s*(.+)$",
            r"^~\s*Intro\s*:?\s*(.+)$",
            r"^Neg\s*Intro\s*:?\s*(.+)$",
        ):
            m = re.match(pat, text, re.IGNORECASE)
            if m:
                return _range_from_tail(m.group(1).strip())

        for prefix, rule_name in (("¬I", "¬I"), ("~I", "~I"), ("!I", "!I")):
            if text.startswith(prefix):
                got = _range_from_tail(text[len(prefix) :].strip())
                if got:
                    return rule_name, got[1]
                return None
        return None

    def _parse_biconditional_introduction_citations(self, justification: str):
        """Parse ↔I 1-4,5-6 (two cited subproof ranges)."""
        text = (justification or "").strip()
        if not text:
            return None

        def _pair_from_tail(tail: str):
            if not tail:
                return None
            if tail.startswith(":") or tail.startswith(","):
                tail = tail[1:].strip()
            if not tail:
                return None
            parts = [p.strip() for p in re.split(r"\s*,\s*", tail) if p.strip()]
            if len(parts) != 2:
                return None
            refs = []
            for token in parts:
                normalized = token.replace("–", "-").replace("—", "-")
                m = re.match(r"^(\d+)\s*-\s*(\d+)$", normalized)
                if not m:
                    return None
                refs.extend([int(m.group(1)), int(m.group(2))])
            return refs

        for pat in (
            r"^↔\s*Intro\s*:?\s*(.+)$",
            r"^<->\s*Intro\s*:?\s*(.+)$",
            r"^Bicond(?:itional)?\s*Intro\s*:?\s*(.+)$",
            r"^Iff\s*Intro\s*:?\s*(.+)$",
        ):
            m = re.match(pat, text, re.IGNORECASE)
            if m:
                refs = _pair_from_tail(m.group(1).strip())
                if refs:
                    return "↔I", refs
                return None

        for prefix, rule_name in (("↔I", "↔I"), ("<->I", "<->I")):
            if text.startswith(prefix):
                refs = _pair_from_tail(text[len(prefix) :].strip())
                if refs:
                    return rule_name, refs
                return None
        return None

    def _parse_universal_introduction_citations(self, justification: str):
        """Parse ∀I 3-9, @I 3-9, or '∀ Intro : 3-9' (subproof range; same rule for general conditional ∀I)."""
        text = (justification or "").strip()
        if not text:
            return None

        def _range_from_tail(tail: str):
            if not tail:
                return None
            if tail.startswith(":") or tail.startswith(","):
                tail = tail[1:].strip()
            if not tail:
                return None
            normalized = tail.replace("–", "-").replace("—", "-")
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", normalized)
            if not m:
                m = re.match(r"^(\d+)\s*,\s*(\d+)$", normalized)
            if m:
                return [int(m.group(1)), int(m.group(2))]
            return None

        for pat in (
            r"^∀\s*Intro\s*:?\s*(.+)$",
            r"^@\s*Intro\s*:?\s*(.+)$",
            r"^Uni(?:versal)?\s*Intro\s*:?\s*(.+)$",
        ):
            m = re.match(pat, text, re.IGNORECASE)
            if m:
                rng = _range_from_tail(m.group(1).strip())
                if rng:
                    return "∀I", rng
                return None

        for prefix in ("∀I", "@I"):
            if text.startswith(prefix):
                rng = _range_from_tail(text[len(prefix) :].strip())
                if rng:
                    return "∀I", rng
                return None
        return None

    def _parse_existential_elimination_citations(self, justification: str):
        """Parse ∃E 3,4-10 (existential line + subproof range)."""
        text = (justification or "").strip()
        if not text:
            return None

        def _refs_from_tail(tail: str):
            if not tail:
                return None
            if tail.startswith(":") or tail.startswith(","):
                tail = tail[1:].strip()
            if not tail:
                return None
            parts = [p.strip() for p in re.split(r"\s*,\s*", tail) if p.strip()]
            if len(parts) != 2:
                return None
            if not parts[0].isdigit():
                return None
            ex_line = int(parts[0])
            rng = parts[1].replace("–", "-").replace("—", "-")
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", rng)
            if not m:
                return None
            return [ex_line, int(m.group(1)), int(m.group(2))]

        for pat in (
            r"^∃\s*Elim(?:ination)?\s*:?\s*(.+)$",
            r"^€\s*Elim(?:ination)?\s*:?\s*(.+)$",
            r"^Existential\s*Elim(?:ination)?\s*:?\s*(.+)$",
        ):
            m = re.match(pat, text, re.IGNORECASE)
            if m:
                refs = _refs_from_tail(m.group(1).strip())
                if refs:
                    return "∃E", refs
                return None

        for prefix in ("∃E", "€E"):
            if text.startswith(prefix):
                refs = _refs_from_tail(text[len(prefix) :].strip())
                if refs:
                    return "∃E", refs
                return None
        return None

    def parse_justification(self, justification):
        justification = justification.strip()
        if not justification:
            return "", []

        disj_elim_refs = self._parse_disjunction_elimination_citations(justification)
        if disj_elim_refs is not None:
            return "∨E", disj_elim_refs

        neg_intro_refs = self._parse_negation_introduction_citations(justification)
        if neg_intro_refs is not None:
            return neg_intro_refs

        bicond_intro_refs = self._parse_biconditional_introduction_citations(justification)
        if bicond_intro_refs is not None:
            return bicond_intro_refs

        uni_intro_refs = self._parse_universal_introduction_citations(justification)
        if uni_intro_refs is not None:
            return uni_intro_refs

        ex_elim_refs = self._parse_existential_elimination_citations(justification)
        if ex_elim_refs is not None:
            return ex_elim_refs

        rules = [
            "Reiter",
            "Reit",
            "R",
            "∧E",
            "&E",
            "^E",
            "∧I",
            "&I",
            "^I",
            "∨I",
            "|I",
            "∨E",
            "|E",
            "→E",
            "->E",
            "↔E",
            "<->E",
            "→I",
            "->I",
            "↔I",
            "<->I",
            "¬I",
            "~I",
            "!I",
            "¬E",
            "~E",
            "⊥I",
            "⊥E",
            "=E",
            "=I",
            "∀E",
            "@E",
            "∃I",
            "€I",
        ]

        for rule in rules:
            if justification.startswith(rule):
                remaining_text = justification[len(rule) :].strip()
                line_numbers = []
                if remaining_text:
                    for part in remaining_text.split(","):
                        part = part.strip()
                        if not part:
                            continue
                        try:
                            line_numbers.append(int(part))
                        except ValueError:
                            pass
                return rule, line_numbers
        return "", []

    def validate_line(self, line_number):
        line = self.get_line_by_number(line_number)
        if not line:
            return False, "Line not found"
        if not line.statement:
            return False, "Missing statement"
        if line.line_type == "subproof_start":
            return True, "Assumption line"
        if not line.justification:
            return False, "Missing justification"

        rule, referenced_lines = self.parse_justification(line.justification)

        if rule in ["→I", "->I"]:
            return self.validate_implication_introduction(line_number)
        if rule in ["↔I", "<->I"]:
            if len(referenced_lines) != 4:
                return False, "↔I requires two subproof ranges (e.g. ↔I 1-4,5-6)"
            return self.validate_biconditional_introduction(
                line_number,
                (referenced_lines[0], referenced_lines[1]),
                (referenced_lines[2], referenced_lines[3]),
            )
        if rule in ["¬I", "~I", "!I"]:
            if len(referenced_lines) != 2:
                return False, "¬I requires a subproof range (e.g. ¬I 2-9 or ¬I 2,9)"
            return self.validate_negation_introduction(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["→E", "->E"]:
            if len(referenced_lines) != 2:
                return False, "→E requires exactly two referenced lines"
            return self.validate_implication_elimination(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["↔E", "<->E"]:
            if len(referenced_lines) != 2:
                return False, "↔E requires exactly two cited lines (e.g. ↔E1,2)"
            return self.validate_biconditional_elimination(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∧I", "&I", "^I"]:
            if len(referenced_lines) != 2:
                return False, "∧I requires exactly two referenced lines"
            return self.validate_conjunction_introduction(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∨I", "|I"]:
            if len(referenced_lines) != 1:
                return False, "∨I requires exactly one referenced line (e.g. ∨I1)"
            return self.validate_disjunction_introduction(
                line_number, referenced_lines[0]
            )
        if rule in ["∨E", "|E"]:
            if len(referenced_lines) < 5 or len(referenced_lines) % 2 == 0:
                return (
                    False,
                    "∨E requires a disjunction line and at least two subproof ranges "
                    "(e.g. ∨E 1,2-3,4-5)",
                )
            disjunction_line_number = referenced_lines[0]
            subproof_ranges = [
                (referenced_lines[i], referenced_lines[i + 1])
                for i in range(1, len(referenced_lines), 2)
            ]
            return self.validate_disjunction_elimination(
                line_number, disjunction_line_number, subproof_ranges
            )
        if rule in ["∧E", "&E", "^E"]:
            if len(referenced_lines) != 1:
                return False, "∧E requires exactly one referenced line"
            return self.validate_conjunction_elimination(
                line_number, referenced_lines[0]
            )
        if rule in ["¬E", "~E"]:
            if len(referenced_lines) != 1:
                return False, "¬E requires exactly one cited line (e.g. ¬E1)"
            return self.validate_negation_elimination(
                line_number, referenced_lines[0]
            )
        if rule == "⊥I":
            if len(referenced_lines) != 2:
                return False, "⊥I requires exactly two cited lines (e.g. ⊥I1,2)"
            return self.validate_contradiction_introduction(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule == "⊥E":
            if len(referenced_lines) != 1:
                return False, "⊥E requires exactly one cited line (e.g. ⊥E1)"
            return self.validate_contradiction_elimination(
                line_number, referenced_lines[0]
            )
        if rule in ["R", "Reit", "Reiter"]:
            if len(referenced_lines) != 1:
                return False, "R requires exactly one referenced line (e.g. R1)"
            return self.validate_reiteration(line_number, referenced_lines[0])
        if rule == "=E":
            if len(referenced_lines) != 2:
                return (
                    False,
                    "=E requires exactly two cited lines (formula, then identity), e.g. =E1,2",
                )
            return self.validate_equality_elimination(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule == "=I":
            if len(referenced_lines) != 0:
                return False, "=I does not cite any lines (use '=I' alone)"
            return self.validate_equality_introduction(line_number)
        if rule in ["∀E", "@E"]:
            if len(referenced_lines) != 1:
                return False, "∀E requires exactly one cited line (e.g. ∀E1)"
            return self.validate_universal_elimination(
                line_number, referenced_lines[0]
            )
        if rule == "∀I":
            if len(referenced_lines) != 2:
                return False, "∀I requires a subproof range (e.g. ∀I 3-9 or ∀ Intro 3-9)"
            return self.validate_universal_introduction(
                line_number, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∃I", "€I"]:
            if len(referenced_lines) != 1:
                return False, "∃I requires exactly one cited line (e.g. ∃I1)"
            return self.validate_existential_introduction(
                line_number, referenced_lines[0]
            )
        if rule == "∃E":
            if len(referenced_lines) != 3:
                return False, "∃E requires an existential line and subproof range (e.g. ∃E 3,4-10)"
            return self.validate_existential_elimination(
                line_number,
                referenced_lines[0],
                referenced_lines[1],
                referenced_lines[2],
            )
        return None, f"Rule '{line.justification}' is not yet implemented"

    @staticmethod
    def _label_cited_line(index: int, total: int) -> str:
        if total == 1:
            return "Cited line"
        names = ("First cited line", "Second cited line", "Third cited line")
        return names[index] if index < len(names) else f"Cited line {index + 1}"

    def _cited_before_inferred(self, cited_lines, inferred_line):
        n = len(cited_lines)
        for i, cl in enumerate(cited_lines):
            if cl.line_number >= inferred_line.line_number:
                return (
                    False,
                    f"{self._label_cited_line(i, n)} must come before the inferred sentence",
                )
        return True, ""

    def _cited_available_here(self, cited_lines, inferred_line):
        n = len(cited_lines)
        for i, cl in enumerate(cited_lines):
            if not self._line_is_available_here(cl, inferred_line):
                return (
                    False,
                    f"{self._label_cited_line(i, n)} is not available here (subproof scope)",
                )
        return True, ""

    def _cited_available_global(self, cited_lines):
        n = len(cited_lines)
        for i, cl in enumerate(cited_lines):
            if not self._line_is_available_on_goal(cl):
                return (
                    False,
                    f"{self._label_cited_line(i, n)} is not available here (subproof scope)",
                )
        return True, ""

    def _cited_lines_ready(
        self, line_numbers, anchor_line=None, *, require_scope_here: bool = True
    ):
        """Resolve citation line objects; enforce order/scope vs anchor_line, or global-only if anchor_line is None."""
        lines = [self.get_line_by_number(n) for n in line_numbers]
        if not all(lines):
            return None, "One or more lines not found"
        if anchor_line is None:
            ok, msg = self._cited_available_global(lines)
            return (lines, "") if ok else (None, msg)
        ok, msg = self._cited_before_inferred(lines, anchor_line)
        if not ok:
            return None, msg
        if require_scope_here:
            ok, msg = self._cited_available_here(lines, anchor_line)
            if not ok:
                return None, msg
        return lines, ""

    @staticmethod
    def _strip_outer_grouping(statement: str) -> str:
        s = (statement or "").strip()
        while s:
            if s[0] not in "([{" or s[-1] not in ")]}":
                break
            if not (
                (s[0] == "(" and s[-1] == ")")
                or (s[0] == "[" and s[-1] == "]")
                or (s[0] == "{" and s[-1] == "}")
            ):
                break
            depth = 0
            closes_at_end = False
            for i, c in enumerate(s):
                if c in "([{":
                    depth += 1
                elif c in ")]}":
                    depth -= 1
                    if depth == 0:
                        closes_at_end = i == len(s) - 1
                        break
            if not closes_at_end or depth != 0:
                break
            s = s[1:-1].strip()
        return s

    def _statements_equivalent(self, a: str, b: str) -> bool:
        sa = self._strip_outer_grouping((a or "").strip())
        sb = self._strip_outer_grouping((b or "").strip())

        # Prefer structural equality when both sides parse as formulas.
        try:
            pa = self._predicate_parser.parse(sa)
            pb = self._predicate_parser.parse(sb)
            return self._parsed_expressions_equal(pa, pb)
        except Exception:
            # Fallback for non-parseable fragments: ignore spacing differences.
            na = re.sub(r"\s+", "", sa)
            nb = re.sub(r"\s+", "", sb)
            return na == nb

    def _split_top_level_binary(self, statement, operators):
        depth = 0
        for index, char in enumerate(statement):
            if char in "([{":
                depth += 1
            elif char in ")]}":
                depth = max(0, depth - 1)
            elif depth == 0 and char in operators:
                left = statement[:index].strip()
                right = statement[index + 1 :].strip()
                if left and right:
                    return left, right
        return None, None

    def _split_top_level_binary_tokens(self, statement, tokens):
        if not statement:
            return None, None
        ordered = tuple(sorted(tokens, key=len, reverse=True))
        depth = 0
        for index, c in enumerate(statement):
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth = max(0, depth - 1)
            elif depth == 0:
                for tok in ordered:
                    if statement.startswith(tok, index):
                        left = statement[:index].strip()
                        right = statement[index + len(tok) :].strip()
                        if left and right:
                            return left, right
        return None, None

    def _split_top_level_implication(self, statement):
        implication_tokens = ("->", "→")
        s = (statement or "").strip()
        while s:
            left, right = self._split_top_level_binary_tokens(s, implication_tokens)
            if left is not None and right is not None:
                return left, right
            stripped = self._strip_outer_grouping(s)
            if stripped == s:
                break
            s = stripped
        return None, None

    def _split_top_level_biconditional(self, statement):
        bicond_tokens = ("<->", "↔")
        s = (statement or "").strip()
        while s:
            left, right = self._split_top_level_binary_tokens(s, bicond_tokens)
            if left is not None and right is not None:
                return left, right
            stripped = self._strip_outer_grouping(s)
            if stripped == s:
                break
            s = stripped
        return None, None

    @staticmethod
    def _statement_contains_implication_arrow(statement: str) -> bool:
        s = statement or ""
        return "→" in s or "->" in s

    def _split_top_level_conjunction(self, statement):
        conj_ops = {"∧", "&", "^"}
        s = (statement or "").strip()
        while s:
            left, right = self._split_top_level_binary(s, conj_ops)
            if left is not None and right is not None:
                return left, right
            stripped = self._strip_outer_grouping(s)
            if stripped == s:
                break
            s = stripped
        return None, None

    def _flatten_top_level_conjuncts(self, statement: str):
        """All conjuncts of a top-level ∧-chain (any associativity), as strings.

        ``A ∧ B ∧ C`` yields ``a``, ``b``, ``c`` up to whitespace. Returns ``None``
        if ``statement`` has no conjunction at the outermost level.
        """
        s = (statement or "").strip()
        root_left, root_right = self._split_top_level_conjunction(s)
        if root_left is None or root_right is None:
            return None

        def maximal_conjuncts(sub: str):
            left, right = self._split_top_level_conjunction(sub)
            if left is None or right is None:
                return [sub.strip()]
            return maximal_conjuncts(left) + maximal_conjuncts(right)

        return maximal_conjuncts(root_left) + maximal_conjuncts(root_right)

    def _split_top_level_disjunction(self, statement):
        disj_ops = {"∨", "|"}
        s = (statement or "").strip()
        while s:
            left, right = self._split_top_level_binary(s, disj_ops)
            if left is not None and right is not None:
                return left, right
            stripped = self._strip_outer_grouping(s)
            if stripped == s:
                break
            s = stripped
        return None, None

    def _split_top_level_equality(self, statement):
        eq_ops = {"="}
        s = (statement or "").strip()
        while s:
            left, right = self._split_top_level_binary(s, eq_ops)
            if left is not None and right is not None:
                return left, right
            stripped = self._strip_outer_grouping(s)
            if stripped == s:
                break
            s = stripped
        return None, None

    def _strip_one_leading_negation(self, statement: str):
        """If the outermost connective is negation, return the operand; else None."""
        s = self._strip_outer_grouping((statement or "").strip())
        if not s:
            return None
        for op in ("¬", "~", "!"):
            if s.startswith(op):
                return self._strip_outer_grouping(s[len(op) :].strip())
        return None

    def _inner_after_double_negation(self, statement: str):
        """If the formula is ¬¬φ (possibly grouped), return φ; else None."""
        inner = self._strip_one_leading_negation(statement)
        if inner is None:
            return None
        inner2 = self._strip_one_leading_negation(inner)
        if inner2 is None:
            return None
        return inner2

    def _statement_is_contradiction_symbol(self, statement: str) -> bool:
        s = self._strip_outer_grouping((statement or "").strip())
        t = s.strip()
        return t == "⊥" or t == "X"

    def _one_is_negation_of_other(self, stmt_a: str, stmt_b: str) -> bool:
        """True iff one formula is a single leading negation of the other (after grouping)."""
        na = self._strip_one_leading_negation(stmt_a)
        if na is not None and self._statements_equivalent(na, stmt_b):
            return True
        nb = self._strip_one_leading_negation(stmt_b)
        if nb is not None and self._statements_equivalent(nb, stmt_a):
            return True
        return False

    def _statement_is_only_atomic_identity(self, statement: str) -> bool:
        s = self._strip_outer_grouping((statement or "").strip())
        left, right = self._split_top_level_equality(s)
        if left is None or right is None:
            return False
        lid = left.strip()
        rid = right.strip()
        if not is_fol_atomic_term(lid) or not is_fol_atomic_term(rid):
            return False
        compact = re.sub(r"\s+", "", s)
        return compact == f"{lid}={rid}"

    def _substitute_term_in_parsed(self, expr, old: str, new: str):
        if isinstance(expr, tuple) and len(expr) == 2:
            pred, args = expr
            return (pred, [new if a == old else a for a in args])
        if not isinstance(expr, list) or not expr:
            return expr
        head = expr[0]
        if head in ("!", "¬"):
            return [head, self._substitute_term_in_parsed(expr[1], old, new)]
        if len(expr) == 3 and head in ("&", "∧", "|", "∨", "->", "→", "<->", "↔"):
            return [
                head,
                self._substitute_term_in_parsed(expr[1], old, new),
                self._substitute_term_in_parsed(expr[2], old, new),
            ]
        if len(expr) == 3 and head in ("∀", "@", "∃", "€"):
            var = expr[1]
            body = expr[2]
            if var == old:
                return expr
            return [head, var, self._substitute_term_in_parsed(body, old, new)]
        return expr

    def _var_free_in_parsed(self, expr, var: str) -> bool:
        if isinstance(expr, tuple) and len(expr) == 2:
            return any(a == var for a in expr[1])
        if not isinstance(expr, list) or not expr:
            return False
        head = expr[0]
        if head in ("!", "¬"):
            return self._var_free_in_parsed(expr[1], var)
        if len(expr) == 3 and head in ("&", "∧", "|", "∨", "->", "→", "<->", "↔"):
            return self._var_free_in_parsed(expr[1], var) or self._var_free_in_parsed(
                expr[2], var
            )
        if len(expr) == 3 and head in ("∀", "@", "∃", "€"):
            bound = expr[1]
            body = expr[2]
            if bound == var:
                return False
            return self._var_free_in_parsed(body, var)
        return False

    def _atom_free_for_var_in_parsed(self, expr, target_var: str, atom: str) -> bool:
        """
        True iff an atomic term `atom` may replace free `target_var` without capture
        (∀atom / ∃atom must not bind a position where target_var is free).
        """
        if isinstance(expr, tuple):
            return True
        if not isinstance(expr, list) or not expr:
            return True
        head = expr[0]
        if head in ("!", "¬"):
            return self._atom_free_for_var_in_parsed(expr[1], target_var, atom)
        if len(expr) == 3 and head in ("&", "∧", "|", "∨", "->", "→", "<->", "↔"):
            return self._atom_free_for_var_in_parsed(
                expr[1], target_var, atom
            ) and self._atom_free_for_var_in_parsed(expr[2], target_var, atom)
        if len(expr) == 3 and head in ("∀", "@", "∃", "€"):
            bound = expr[1]
            body = expr[2]
            if bound == target_var:
                return True
            if bound == atom and self._var_free_in_parsed(body, target_var):
                return False
            return self._atom_free_for_var_in_parsed(body, target_var, atom)
        return True

    def _outer_universal(self, parsed):
        """If `parsed` is ∀v(φ) (or @), return (v, φ); else None."""
        if (
            isinstance(parsed, list)
            and len(parsed) == 3
            and parsed[0] in ("∀", "@")
        ):
            return parsed[1], parsed[2]
        return None

    def _parsed_top_level_implication_ast(self, expr):
        """If `expr` is (φ→ψ) at the AST root, return (φ, ψ); else (None, None)."""
        if (
            isinstance(expr, list)
            and len(expr) == 3
            and expr[0] in ("->", "→")
        ):
            return expr[1], expr[2]
        return None, None

    def _outer_existential(self, parsed):
        """If `parsed` is ∃v(φ) (or € in AST), return (v, φ); else None."""
        if (
            isinstance(parsed, list)
            and len(parsed) == 3
            and parsed[0] in ("∃", "€")
        ):
            return parsed[1], parsed[2]
        return None

    def _collect_arg_identifiers_in_parsed(self, expr):
        """Names appearing as predicate arguments anywhere under `expr`."""
        found = set()
        if isinstance(expr, tuple) and len(expr) == 2:
            for a in expr[1]:
                if isinstance(a, str) and is_fol_atomic_term(a):
                    found.add(a)
            return found
        if not isinstance(expr, list) or not expr:
            return found
        head = expr[0]
        if head in ("!", "¬"):
            found.update(self._collect_arg_identifiers_in_parsed(expr[1]))
            return found
        if len(expr) == 3 and head in ("&", "∧", "|", "∨", "->", "→", "<->", "↔"):
            found.update(self._collect_arg_identifiers_in_parsed(expr[1]))
            found.update(self._collect_arg_identifiers_in_parsed(expr[2]))
            return found
        if len(expr) == 3 and head in ("∀", "@", "∃", "€"):
            found.update(self._collect_arg_identifiers_in_parsed(expr[2]))
            return found
        return found

    def _check_universal_elimination(self, premise_stmt: str, conclusion_stmt: str):
        """∀E: from ∀x φ infer φ[t/x] for some term t (here: single identifier) free for x."""
        ps = self._strip_outer_grouping((premise_stmt or "").strip())
        cs = self._strip_outer_grouping((conclusion_stmt or "").strip())
        if not ps:
            return False, "Cited line is empty"
        try:
            parsed_prem = self._predicate_parser.parse(ps)
        except ValueError as e:
            return False, f"Cannot parse the cited line as a formula: {e}"
        try:
            parsed_conc = self._predicate_parser.parse(cs)
        except ValueError as e:
            return False, f"Cannot parse the inferred sentence: {e}"

        uni = self._outer_universal(parsed_prem)
        if uni is None:
            return (
                False,
                "∀E requires the cited line to be universally quantified at the outermost level "
                "(e.g. ∀x Cube(x))",
            )
        bound_var, body = uni
        candidates = self._collect_arg_identifiers_in_parsed(
            body
        ) | self._collect_arg_identifiers_in_parsed(parsed_conc)
        # ∀E may only instantiate with individual constants (names), not variables.
        name_atoms = {a for a in candidates if is_fol_name(a)}
        name_atoms.update(iter_dialect_names())
        for atom in sorted(name_atoms):
            if not self._atom_free_for_var_in_parsed(body, bound_var, atom):
                continue
            inst = self._substitute_term_in_parsed(body, bound_var, atom)
            if self._parsed_expressions_equal(inst, parsed_conc):
                return True, "∀E rule correctly applied"
        return (
            False,
            "The inferred sentence is not an instance of the cited universal formula by ∀E, "
            "or the replacing term is not an allowed name (constants a-f or n1, n2, ...; "
            "variables t-z may not be used as instances here)",
        )

    def _check_existential_introduction(self, premise_stmt: str, conclusion_stmt: str):
        """∃I: from φ(c) infer ∃v φ(v); v dialect variable, c a dialect name (generalized constant)."""
        ps = self._strip_outer_grouping((premise_stmt or "").strip())
        cs = self._strip_outer_grouping((conclusion_stmt or "").strip())
        if not ps:
            return False, "Cited line is empty"
        try:
            parsed_prem = self._predicate_parser.parse(ps)
        except ValueError as e:
            return False, f"Cannot parse the cited line as a formula: {e}"
        try:
            parsed_conc = self._predicate_parser.parse(cs)
        except ValueError as e:
            return False, f"Cannot parse the inferred sentence: {e}"

        exi = self._outer_existential(parsed_conc)
        if exi is None:
            return (
                False,
                "∃I requires the inferred sentence to be existentially quantified at the outermost level "
                "(e.g. ∃x Cube(x) or €x Cube(x))",
            )
        bound_var, body = exi
        candidates = self._collect_arg_identifiers_in_parsed(
            body
        ) | self._collect_arg_identifiers_in_parsed(parsed_prem)
        name_atoms = {a for a in candidates if is_fol_name(a)}
        name_atoms.update(iter_dialect_names())
        for atom in sorted(name_atoms):
            if not self._atom_free_for_var_in_parsed(body, bound_var, atom):
                continue
            inst = self._substitute_term_in_parsed(body, bound_var, atom)
            if self._parsed_expressions_equal(inst, parsed_prem):
                return True, "∃I rule correctly applied"
        return (
            False,
            "The cited line is not an instance of the inferred existential formula "
            "(replace the ∃-bound variable uniformly with one name a-f or n1, n2, ...)",
        )

    def _parsed_expressions_equal(self, a, b) -> bool:
        if type(a) is not type(b):
            return False
        if isinstance(a, tuple):
            if len(a) != 2 or len(b) != 2:
                return False
            return a[0] == b[0] and list(a[1]) == list(b[1])
        if isinstance(a, list):
            if len(a) != len(b):
                return False
            return all(self._parsed_expressions_equal(x, y) for x, y in zip(a, b))
        return a == b

    def _identity_compact(self, statement: str):
        if not self._statement_is_only_atomic_identity(statement):
            return None
        s = self._strip_outer_grouping(statement.strip())
        left, right = self._split_top_level_equality(s)
        if left is None:
            return None
        return f"{left.strip()}={right.strip()}".replace(" ", "")

    def _check_equality_elimination_statements(
        self, formula_stmt: str, identity_stmt: str, conclusion_stmt: str
    ):
        if not self._statement_is_only_atomic_identity(identity_stmt):
            return False, "=E requires the second cited line to be an identity (e.g. a=b)"
        s_id = self._strip_outer_grouping(identity_stmt.strip())
        t1, t2 = self._split_top_level_equality(s_id)
        t1, t2 = t1.strip(), t2.strip()

        if self._statement_is_only_atomic_identity(formula_stmt):
            conc_c = self._identity_compact(conclusion_stmt)
            if conc_c is None:
                return (
                    False,
                    "When the first cited line is an identity, the inferred sentence "
                    "must be an atomic identity (e.g. a=c)",
                )
            s_form = self._strip_outer_grouping(formula_stmt.strip())
            l1, r1 = self._split_top_level_equality(s_form)
            l1, r1 = l1.strip(), r1.strip()
            for old, new in ((t1, t2), (t2, t1)):
                nl = new if l1 == old else l1
                nr = new if r1 == old else r1
                if f"{nl}={nr}" == conc_c:
                    return True, "=E rule correctly applied"
            return (
                False,
                "The inferred sentence is not the first identity with one side of the second "
                "identity substituted uniformly on both terms",
            )

        try:
            parsed_form = self._predicate_parser.parse(formula_stmt.strip())
        except ValueError as e:
            return False, f"Cannot parse the first cited line as a formula: {e}"
        try:
            parsed_conc = self._predicate_parser.parse(conclusion_stmt.strip())
        except ValueError as e:
            return False, f"Cannot parse the inferred sentence: {e}"
        for old, new in ((t1, t2), (t2, t1)):
            cand = self._substitute_term_in_parsed(parsed_form, old, new)
            if self._parsed_expressions_equal(cand, parsed_conc):
                return True, "=E rule correctly applied"
        return (
            False,
            "The inferred sentence is not the first cited formula with one side of the identity "
            "substituted for the other (uniform substitution)",
        )

    def _check_equality_introduction(self, statement: str):
        """=I: same term both sides of a single top-level equality."""
        left, right = self._split_top_level_equality(statement)
        if left is None or right is None:
            return False, "Inferred sentence is not an equality (use a single top-level '=')"
        lt, rt = left.strip(), right.strip()
        if not is_fol_atomic_term(lt) or not is_fol_atomic_term(rt):
            return (
                False,
                "=I requires each side to be a single variable (t-z, optional digits) or "
                "name (a-f, or n+digits)",
            )
        if not self._statements_equivalent(left, right):
            return (
                False,
                f"=I requires the same term on both sides of '=' "
                f"(got '{left.strip()}' and '{right.strip()}')",
            )
        return True, "=I rule correctly applied"

    def _check_conjunction_introduction(
        self, inferred_stmt: str, premise1_stmt: str, premise2_stmt: str
    ):
        """∧I: inferred formula is A∧B; cited lines match the two conjuncts (order-independent)."""
        stmt = inferred_stmt or ""
        if "∧" not in stmt and "&" not in stmt and "^" not in stmt:
            return False, "Inferred sentence is not a conjunction"
        left_conjunct, right_conjunct = self._split_top_level_conjunction(stmt)
        if left_conjunct is None or right_conjunct is None:
            return False, "Invalid conjunction format in inferred sentence"
        p1 = premise1_stmt.strip()
        p2 = premise2_stmt.strip()
        if (
            self._statements_equivalent(p1, left_conjunct)
            and self._statements_equivalent(p2, right_conjunct)
        ) or (
            self._statements_equivalent(p1, right_conjunct)
            and self._statements_equivalent(p2, left_conjunct)
        ):
            return True, "∧I rule correctly applied"
        return (
            False,
            f"Cited lines '{p1}' and '{p2}' do not match conjuncts "
            f"'{left_conjunct}' and '{right_conjunct}'",
        )

    def _check_conjunction_elimination(self, inferred_stmt: str, premise_stmt: str):
        """∧E: inferred formula is one conjunct of the cited conjunction (∧-chain)."""
        conjuncts = self._flatten_top_level_conjuncts(premise_stmt)
        if conjuncts is None:
            return False, "Cited line is not a conjunction"
        c = (inferred_stmt or "").strip()
        for part in conjuncts:
            if self._statements_equivalent(c, part):
                return True, "∧E rule correctly applied"
        shown = ", ".join(f"'{p}'" for p in conjuncts)
        return (
            False,
            f"Inferred sentence '{c}' is not one of the conjuncts {shown}",
        )

    def _check_disjunction_introduction(self, inferred_stmt: str, premise_stmt: str):
        """∨I: cited line matches one disjunct of the inferred disjunction."""
        stmt = inferred_stmt or ""
        if "∨" not in stmt and "|" not in stmt:
            return False, "Inferred sentence is not a disjunction"
        left_d, right_d = self._split_top_level_disjunction(stmt)
        if left_d is None or right_d is None:
            return False, "Invalid disjunction format in inferred sentence"
        prem = premise_stmt.strip()
        if self._statements_equivalent(prem, left_d) or self._statements_equivalent(
            prem, right_d
        ):
            return True, "∨I rule correctly applied"
        return (
            False,
            f"Cited line '{prem}' is not the left or right disjunct of '{stmt.strip()}'",
        )

    def _check_implication_elimination(
        self, inferred_stmt: str, premise1_stmt: str, premise2_stmt: str
    ):
        """→E: from A→B and A infer B; citation order does not matter."""
        for impl_stmt, other_stmt in (
            (premise1_stmt, premise2_stmt),
            (premise2_stmt, premise1_stmt),
        ):
            if not self._statement_contains_implication_arrow(impl_stmt):
                continue
            antecedent, consequent = self._split_top_level_implication(impl_stmt)
            if antecedent is None or consequent is None:
                continue
            if not self._statements_equivalent(other_stmt, antecedent):
                continue
            if not self._statements_equivalent(inferred_stmt, consequent):
                inf = (inferred_stmt or "").strip()
                return (
                    False,
                    f"Inferred sentence '{inf}' is not the consequent '{consequent}'",
                )
            return True, "→E rule correctly applied"
        return (
            False,
            "Cited lines must be an implication and its antecedent (e.g. A→B and A)",
        )

    def _check_biconditional_elimination(
        self, inferred_stmt: str, premise1_stmt: str, premise2_stmt: str
    ):
        """↔E: from A↔B and one side (A or B), infer the other side."""
        for bicond_stmt, side_stmt in (
            (premise1_stmt, premise2_stmt),
            (premise2_stmt, premise1_stmt),
        ):
            left, right = self._split_top_level_biconditional(bicond_stmt)
            if left is None or right is None:
                continue
            if self._statements_equivalent(side_stmt, left):
                if self._statements_equivalent(inferred_stmt, right):
                    return True, "↔E rule correctly applied"
                inf = (inferred_stmt or "").strip()
                return (
                    False,
                    f"Inferred sentence '{inf}' is not the opposite side '{right}' of the biconditional",
                )
            if self._statements_equivalent(side_stmt, right):
                if self._statements_equivalent(inferred_stmt, left):
                    return True, "↔E rule correctly applied"
                inf = (inferred_stmt or "").strip()
                return (
                    False,
                    f"Inferred sentence '{inf}' is not the opposite side '{left}' of the biconditional",
                )
        return (
            False,
            "Cited lines must include one biconditional and one line matching either side "
            "(e.g. P↔Q with P, or P↔Q with Q)",
        )

    def _check_negation_elimination(self, inferred_stmt: str, premise_stmt: str):
        """¬E: from ¬¬φ infer φ (double negation elimination)."""
        inner = self._inner_after_double_negation(premise_stmt)
        if inner is None:
            return False, "Cited line is not a double negation (e.g. ¬¬P)"
        if not self._statements_equivalent(inferred_stmt, inner):
            return (
                False,
                f"Inferred sentence must be '{inner.strip()}' (inner formula after ¬¬ on cited line)",
            )
        return True, "¬E rule correctly applied"

    def _check_negation_introduction(
        self, inferred_stmt: str, assumption_stmt: str, last_subproof_stmt: str
    ):
        """¬I: subproof assumes φ, ends with ⊥; infer ¬φ, or if φ is ¬A infer A (or ¬¬A)."""
        if not self._statement_is_contradiction_symbol(last_subproof_stmt):
            return False, "Subproof must end with ⊥ (contradiction)"
        neg_of_conclusion = self._strip_one_leading_negation(inferred_stmt)
        if neg_of_conclusion is not None and self._statements_equivalent(
            neg_of_conclusion, assumption_stmt
        ):
            return True, "¬I rule correctly applied"
        inner_of_assumption = self._strip_one_leading_negation(assumption_stmt)
        if inner_of_assumption is not None and self._statements_equivalent(
            inferred_stmt, inner_of_assumption
        ):
            return True, "¬I rule correctly applied"
        return (
            False,
            "Conclusion must negate the assumption (e.g. assume P and ⊥ gives ¬P; "
            "assume ¬A and ⊥ may give A)",
        )

    def _check_contradiction_introduction(
        self, inferred_stmt: str, premise1_stmt: str, premise2_stmt: str
    ):
        """⊥I: from P and ¬P infer ⊥ (order of cites does not matter)."""
        if not self._statement_is_contradiction_symbol(inferred_stmt):
            return False, "Inferred sentence must be ⊥ (contradiction)"
        if not self._one_is_negation_of_other(premise1_stmt, premise2_stmt):
            return (
                False,
                "Cited lines must be a sentence and its negation (e.g. P and ¬P)",
            )
        return True, "⊥I rule correctly applied"

    def _check_contradiction_elimination(self, inferred_stmt: str, premise_stmt: str):
        """⊥E: from ⊥ infer any sentence (ex falso quodlibet)."""
        if not self._statement_is_contradiction_symbol(premise_stmt):
            return False, "Cited line must be ⊥ (contradiction)"
        if not (inferred_stmt or "").strip():
            return False, "Missing inferred sentence"
        return True, "⊥E rule correctly applied"

    def validate_contradiction_introduction(
        self, conclusion_line_number, premise1_line_number, premise2_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], inferred_line
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_contradiction_introduction(
            inferred_line.statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_contradiction_elimination(
        self, conclusion_line_number, premise_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready([premise_line_number], inferred_line)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_contradiction_elimination(
            inferred_line.statement, premise_line.statement
        )

    def validate_negation_elimination(
        self, conclusion_line_number, premise_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready([premise_line_number], inferred_line)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_negation_elimination(
            inferred_line.statement, premise_line.statement
        )

    def validate_negation_introduction(
        self, conclusion_line_number, cited_start: int, cited_end: int
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "Inferred line not found"
        if cited_end >= conclusion_line_number:
            return False, "Cited subproof must end before this line"
        if cited_start >= cited_end:
            return False, "Invalid subproof range (start must be before end)"

        subproof = self._subproof_by_start_line(cited_start)
        if not subproof:
            return False, f"Line {cited_start} is not a subproof assumption line"

        actual_start, actual_end = self._subproof_bounds(subproof)
        if actual_start is None:
            return False, "Could not determine subproof bounds"
        if actual_start != cited_start or actual_end != cited_end:
            return (
                False,
                f"Cited range {cited_start}-{cited_end} does not match the subproof "
                f"range {actual_start}-{actual_end}",
            )

        all_lines = self.get_all_lines()
        conclusion_index = None
        for i, line in enumerate(all_lines):
            if line.line_number == conclusion_line_number:
                conclusion_index = i
                break
        if conclusion_index is None or conclusion_index == 0:
            return False, "No line before the inferred sentence"

        previous_line = all_lines[conclusion_index - 1]
        if previous_line.line_number != cited_end:
            return (
                False,
                f"The line before this one must be the end of the cited subproof "
                f"(expected line {cited_end})",
            )

        end_line = self.get_line_by_number(cited_end)
        if not end_line:
            return False, "Subproof end line not found"

        assumption_stmt = subproof.start_line.statement
        return self._check_negation_introduction(
            inferred_line.statement,
            assumption_stmt,
            end_line.statement,
        )

    def _name_occurs_as_identifier_in_statement(self, name: str, stmt: str) -> bool:
        """True if `name` occurs as a whole identifier in `stmt` (avoids matching n1 inside n12)."""
        if not name or not (stmt or "").strip():
            return False
        text = stmt or ""
        if re.match(r"^n\d+$", name):
            pat = r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?!\d)"
        else:
            pat = r"(?<![A-Za-z0-9])" + re.escape(name) + r"(?![A-Za-z0-9])"
        return re.search(pat, text) is not None

    def _fresh_constant_used_outside_subproof(
        self,
        name: str,
        sub_start: int,
        sub_end: int,
        conclusion_line_number: int,
    ) -> bool:
        """Fresh name must not appear outside [sub_start, sub_end] on lines before the conclusion."""
        for pl in self.proof.premises:
            if self._name_occurs_as_identifier_in_statement(name, pl.statement or ""):
                return True
        for line in self.proof.lines:
            ln = line.line_number
            if ln >= conclusion_line_number:
                continue
            if sub_start <= ln <= sub_end:
                continue
            if self._name_occurs_as_identifier_in_statement(name, line.statement or ""):
                return True
        return False

    def _subproof_range_for_univ_intro(self, cited_start: int, cited_end: int):
        """Resolve and validate cited subproof for ∀I. Returns (subproof, None) or (None, error)."""
        if cited_start >= cited_end:
            return None, "Invalid subproof range (start must be before end)"
        subproof = self._subproof_by_start_line(cited_start)
        if not subproof:
            return None, f"Line {cited_start} is not a subproof start line"
        actual_start, actual_end = self._subproof_bounds(subproof)
        if actual_start is None:
            return None, "Could not determine subproof bounds"
        if actual_start != cited_start or actual_end != cited_end:
            return (
                None,
                f"Cited range {cited_start}-{cited_end} does not match the subproof "
                f"range {actual_start}-{actual_end}",
            )
        return subproof, None

    def _validate_univ_intro_fresh_and_matrix(
        self,
        conclusion_statement: str,
        subproof,
        cited_start: int,
        cited_end: int,
        conclusion_line_number: int,
        *,
        before_scope_phrase: str,
    ):
        """Fresh-name check, end-line parse, and ∀ matrix match (shared by line and goal ∀I)."""
        start_line = subproof.start_line
        fresh_raw = getattr(start_line, "fresh_constant", None)
        fresh = (fresh_raw or "").strip() if fresh_raw else ""
        if not fresh:
            return (
                False,
                "∀I requires a fresh name on the subproof start line: pick a-f in the dropdown "
                "(leave the first slot blank only for subproofs not used with ∀I)",
            )
        if not is_fol_name(fresh):
            return (
                False,
                "Fresh name must be an individual constant (a-f or n+digits) from the dropdown",
            )

        if self._fresh_constant_used_outside_subproof(
            fresh, cited_start, cited_end, conclusion_line_number
        ):
            return (
                False,
                f"The name '{fresh}' must not occur outside the cited subproof "
                f"(lines {cited_start}-{cited_end}) {before_scope_phrase}",
            )

        end_line = self.get_line_by_number(cited_end)
        if not end_line or not (end_line.statement or "").strip():
            return False, "The cited subproof must end with a formula on its last line"

        cs = self._strip_outer_grouping((conclusion_statement or "").strip())
        es = self._strip_outer_grouping((end_line.statement or "").strip())
        try:
            conc_parsed = self._predicate_parser.parse(cs)
        except ValueError as e:
            return False, f"Cannot parse conclusion: {e}"
        try:
            end_parsed = self._predicate_parser.parse(es)
        except ValueError as e:
            return False, f"Cannot parse the last line of the cited subproof: {e}"

        uni = self._outer_universal(conc_parsed)
        if uni is None:
            return (
                False,
                "∀I requires the conclusion to be universally quantified at the outermost level "
                "(e.g. ∀x P(x))",
            )
        bound_var, matrix = uni
        if not self._atom_free_for_var_in_parsed(matrix, bound_var, fresh):
            return (
                False,
                "Generalizing would capture the fresh name; use a different bound variable in the conclusion",
            )
        start_header = self._strip_outer_grouping((start_line.statement or "").strip())
        if start_header:
            lhs_p, rhs_p = self._parsed_top_level_implication_ast(matrix)
            if lhs_p is None:
                return (
                    False,
                    "∀I (general conditional): the subproof header has an assumption, so the conclusion "
                    "must be a universal implication ∀v(φ→ψ) whose outer matrix is an implication; "
                    "or clear the header and use a nested →I subproof with ordinary ∀I",
                )
            try:
                start_parsed = self._predicate_parser.parse(start_header)
            except ValueError as e:
                return False, f"Cannot parse the subproof header assumption: {e}"
            inst_lhs = self._substitute_term_in_parsed(lhs_p, bound_var, fresh)
            inst_rhs = self._substitute_term_in_parsed(rhs_p, bound_var, fresh)
            if not self._parsed_expressions_equal(inst_lhs, start_parsed):
                return (
                    False,
                    "General conditional ∀I: the subproof header must be the antecedent of the conclusion "
                    f"with '{bound_var}' replaced by the fresh name '{fresh}'",
                )
            if not self._parsed_expressions_equal(inst_rhs, end_parsed):
                return (
                    False,
                    "General conditional ∀I: the last line of the subproof must be the consequent of the "
                    f"conclusion with '{bound_var}' replaced by the fresh name '{fresh}'",
                )
            return True, "∀I rule correctly applied (general conditional)"

        inst = self._substitute_term_in_parsed(matrix, bound_var, fresh)
        if not self._parsed_expressions_equal(inst, end_parsed):
            return (
                False,
                "The last line of the subproof must match the conclusion with the universal "
                f"variable replaced by the fresh name '{fresh}' throughout the matrix",
            )
        return True, "∀I rule correctly applied"

    def validate_universal_introduction(
        self, conclusion_line_number, cited_start: int, cited_end: int
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "Inferred line not found"
        if cited_end >= conclusion_line_number:
            return False, "Cited subproof must end before this line"

        subproof, err = self._subproof_range_for_univ_intro(cited_start, cited_end)
        if err:
            return False, err

        all_lines = self.get_all_lines()
        conclusion_index = None
        for i, line in enumerate(all_lines):
            if line.line_number == conclusion_line_number:
                conclusion_index = i
                break
        if conclusion_index is None or conclusion_index == 0:
            return False, "No line before the inferred sentence"

        previous_line = all_lines[conclusion_index - 1]
        if previous_line.line_number != cited_end:
            return (
                False,
                f"The line before this one must be the end of the cited subproof "
                f"(expected line {cited_end})",
            )

        return self._validate_univ_intro_fresh_and_matrix(
            inferred_line.statement or "",
            subproof,
            cited_start,
            cited_end,
            conclusion_line_number,
            before_scope_phrase="before this conclusion",
        )

    def validate_universal_introduction_for_goal(
        self, goal_statement: str, cited_start: int, cited_end: int
    ):
        """∀I when the conclusion is the goal row: subproof must end on the last proof line."""
        subproof, err = self._subproof_range_for_univ_intro(cited_start, cited_end)
        if err:
            return False, err

        all_lines = self.get_all_lines()
        if not all_lines:
            return False, "Proof has no lines to cite for ∀I"

        last_line = all_lines[-1]
        if last_line.line_number != cited_end:
            return (
                False,
                "∀I on the goal requires the cited subproof to end on the last line of the proof "
                f"(expected end line {cited_end}, last line is {last_line.line_number})",
            )

        virtual_conclusion_line = last_line.line_number + 1
        return self._validate_univ_intro_fresh_and_matrix(
            goal_statement,
            subproof,
            cited_start,
            cited_end,
            virtual_conclusion_line,
            before_scope_phrase="before the goal",
        )

    def validate_equality_elimination(
        self, conclusion_line_number, formula_line_number, identity_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready(
            [formula_line_number, identity_line_number], inferred_line
        )
        if cites is None:
            return False, err
        formula_line, identity_line = cites
        return self._check_equality_elimination_statements(
            formula_line.statement, identity_line.statement, inferred_line.statement
        )

    def validate_biconditional_introduction(
        self, conclusion_line_number, first_range, second_range
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "Inferred line not found"

        left, right = self._split_top_level_biconditional(inferred_line.statement)
        if left is None or right is None:
            return False, "Inferred sentence is not a biconditional"

        start1, end1 = first_range
        start2, end2 = second_range
        if start1 > end1 or start2 > end2:
            return False, "Invalid subproof range (start must be <= end)"
        if end1 >= conclusion_line_number or end2 >= conclusion_line_number:
            return False, "Each cited subproof must end before this line"
        if start1 == start2:
            return False, "↔I requires two different subproofs"

        sp1 = self._subproof_by_start_line(start1)
        sp2 = self._subproof_by_start_line(start2)
        if not sp1:
            return False, f"Line {start1} is not a subproof assumption line"
        if not sp2:
            return False, f"Line {start2} is not a subproof assumption line"

        actual_start1, actual_end1 = self._subproof_bounds(sp1)
        actual_start2, actual_end2 = self._subproof_bounds(sp2)
        print(
            "[BicondDbg] validate_biconditional_introduction:",
            {
                "conclusion_line": conclusion_line_number,
                "conclusion_statement": inferred_line.statement,
                "left": left,
                "right": right,
                "first_range": (start1, end1),
                "first_actual": (actual_start1, actual_end1),
                "second_range": (start2, end2),
                "second_actual": (actual_start2, actual_end2),
                "sp1_start_stmt": (sp1.start_line.statement if sp1 and sp1.start_line else None),
                "sp2_start_stmt": (sp2.start_line.statement if sp2 and sp2.start_line else None),
            },
        )
        if actual_start1 != start1 or actual_end1 != end1:
            return (
                False,
                f"Cited range {start1}-{end1} does not match the subproof range "
                f"{actual_start1}-{actual_end1}",
            )
        if actual_start2 != start2 or actual_end2 != end2:
            return (
                False,
                f"Cited range {start2}-{end2} does not match the subproof range "
                f"{actual_start2}-{actual_end2}",
            )

        forward = self._subproof_supports_implication(
            sp1, left, right, cutoff_line_number=conclusion_line_number
        ) and self._subproof_supports_implication(
            sp2, right, left, cutoff_line_number=conclusion_line_number
        )
        backward = self._subproof_supports_implication(
            sp1, right, left, cutoff_line_number=conclusion_line_number
        ) and self._subproof_supports_implication(
            sp2, left, right, cutoff_line_number=conclusion_line_number
        )
        print(
            "[BicondDbg] direction results:",
            {
                "forward": forward,
                "backward": backward,
                "forward_requires": ((left, right), (right, left)),
                "backward_requires": ((right, left), (left, right)),
            },
        )
        if not (forward or backward):
            return (
                False,
                f"↔I needs one cited subproof for '{left}→{right}' and the other for "
                f"'{right}→{left}' (assumption line matches antecedent; consequent must appear in the "
                f"cited subproof or at its parent scope before this line)",
            )
        return True, "↔I rule correctly applied"

    def validate_implication_introduction(self, conclusion_line_number):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "Inferred line not found"
        if not inferred_line.statement or not self._statement_contains_implication_arrow(
            inferred_line.statement
        ):
            return False, "Inferred sentence is not an implication"

        all_lines = self.get_all_lines()
        conclusion_index = None
        for i, line in enumerate(all_lines):
            if line.line_number == conclusion_line_number:
                conclusion_index = i
                break
        if conclusion_index is None or conclusion_index == 0:
            return False, "No subproof found before the inferred sentence"

        previous_line = all_lines[conclusion_index - 1]
        subproof = self.get_subproof_for_line(previous_line.line_number)
        if not subproof:
            return False, "No subproof found ending at previous line"
        if not subproof.start_line:
            return False, "Subproof has no assumption line"

        antecedent, consequent = self._split_top_level_implication(inferred_line.statement)
        if antecedent is None or consequent is None:
            return False, "Invalid implication format"
        if not self._statements_equivalent(subproof.start_line.statement, antecedent):
            return False, f"Subproof doesn't start with antecedent '{antecedent}'"
        if not self._subproof_contains_statement(subproof, consequent):
            return (
                False,
                f"Subproof must contain the consequent '{consequent}' "
                "(anywhere under the assumption)",
            )
        return True, "→I rule correctly applied"

    def validate_implication_introduction_for_goal(self, goal_statement: str):
        """Validate →I when the conclusion is the goal row (no inferred line below it)."""
        gs = (goal_statement or "").strip()
        if not gs or not self._statement_contains_implication_arrow(gs):
            return False, "Goal sentence is not an implication"

        all_lines = self.get_all_lines()
        if not all_lines:
            return False, "No subproof found before the goal"

        previous_line = all_lines[-1]
        subproof = self.get_subproof_for_line(previous_line.line_number)
        if not subproof:
            return False, "No subproof found ending at previous line"
        if not subproof.start_line:
            return False, "Subproof has no assumption line"

        antecedent, consequent = self._split_top_level_implication(gs)
        if antecedent is None or consequent is None:
            return False, "Invalid implication format"
        if not self._statements_equivalent(subproof.start_line.statement, antecedent):
            return False, f"Subproof doesn't start with antecedent '{antecedent}'"
        if not self._subproof_contains_statement(subproof, consequent):
            return (
                False,
                f"Subproof must contain the consequent '{consequent}' "
                "(anywhere under the assumption)",
            )
        return True, "→I rule correctly applied"

    def validate_implication_elimination(
        self, conclusion_line_number, premise1_line_number, premise2_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], inferred_line
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_implication_elimination(
            inferred_line.statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_biconditional_elimination(
        self, conclusion_line_number, premise1_line_number, premise2_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], inferred_line
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_biconditional_elimination(
            inferred_line.statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_conjunction_introduction(
        self, conclusion_line_number, premise1_line_number, premise2_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([inferred_line, premise1_line, premise2_line]):
            return False, "One or more lines not found"
        return self._check_conjunction_introduction(
            inferred_line.statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_conjunction_elimination(self, conclusion_line_number, premise_line_number):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready([premise_line_number], inferred_line)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_conjunction_elimination(
            inferred_line.statement, premise_line.statement
        )

    def validate_universal_elimination(
        self, conclusion_line_number, universal_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready([universal_line_number], inferred_line)
        if cites is None:
            return False, err
        (univ_line,) = cites
        return self._check_universal_elimination(
            univ_line.statement, inferred_line.statement
        )

    def validate_existential_introduction(
        self, conclusion_line_number, instance_line_number
    ):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready([instance_line_number], inferred_line)
        if cites is None:
            return False, err
        (instance_line,) = cites
        return self._check_existential_introduction(
            instance_line.statement, inferred_line.statement
        )

    def validate_existential_elimination(
        self,
        conclusion_line_number: int,
        existential_line_number: int,
        cited_start: int,
        cited_end: int,
    ):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        existential_line = self.get_line_by_number(existential_line_number)
        if not conclusion_line or not existential_line:
            return False, "One or more lines not found"
        if existential_line.line_number >= conclusion_line.line_number:
            return False, "Existential line must come before the inferred sentence"
        if not self._line_is_available_here(existential_line, conclusion_line):
            return False, "Existential line is not available here (subproof scope)"
        if cited_end >= conclusion_line_number:
            return False, "Cited subproof must end before this line"
        if cited_start >= cited_end:
            return False, "Invalid subproof range (start must be before end)"

        subproof = self._subproof_by_start_line(cited_start)
        if not subproof:
            return False, f"Line {cited_start} is not a subproof start line"
        actual_start, actual_end = self._subproof_bounds(subproof)
        if actual_start is None:
            return False, "Could not determine subproof bounds"
        if actual_start != cited_start or actual_end != cited_end:
            return (
                False,
                f"Cited range {cited_start}-{cited_end} does not match the subproof "
                f"range {actual_start}-{actual_end}",
            )

        all_lines = self.get_all_lines()
        conclusion_index = None
        for i, line in enumerate(all_lines):
            if line.line_number == conclusion_line_number:
                conclusion_index = i
                break
        if conclusion_index is None or conclusion_index == 0:
            return False, "No line before the inferred sentence"
        previous_line = all_lines[conclusion_index - 1]
        if previous_line.line_number != cited_end:
            return (
                False,
                f"The line before this one must be the end of the cited subproof "
                f"(expected line {cited_end})",
            )

        ex_stmt = self._strip_outer_grouping((existential_line.statement or "").strip())
        try:
            ex_parsed = self._predicate_parser.parse(ex_stmt)
        except ValueError as e:
            return False, f"Cannot parse the cited existential line: {e}"
        outer_ex = self._outer_existential(ex_parsed)
        if outer_ex is None:
            return (
                False,
                "∃E requires the first cited line to be existentially quantified at the "
                "outermost level (e.g. ∃x S(x))",
            )
        bound_var, ex_matrix = outer_ex

        start_line = subproof.start_line
        fresh_raw = getattr(start_line, "fresh_constant", None)
        fresh = (fresh_raw or "").strip() if fresh_raw else ""
        if not fresh:
            return (
                False,
                "∃E requires a fresh name on the subproof start line (pick a-f in the dropdown)",
            )
        if not is_fol_name(fresh):
            return (
                False,
                "Fresh name must be an individual constant (a-f or n+digits) from the dropdown",
            )
        if self._fresh_constant_used_outside_subproof(
            fresh, cited_start, cited_end, conclusion_line_number
        ):
            return (
                False,
                f"The name '{fresh}' must not occur outside the cited subproof "
                f"(lines {cited_start}-{cited_end}) before this conclusion",
            )

        start_stmt = self._strip_outer_grouping((start_line.statement or "").strip())
        if not start_stmt:
            return (
                False,
                "∃E requires the cited subproof to start with an assumption formula "
                "matching an instance of the existential matrix",
            )
        try:
            start_parsed = self._predicate_parser.parse(start_stmt)
        except ValueError as e:
            return False, f"Cannot parse the cited subproof assumption: {e}"
        if not self._atom_free_for_var_in_parsed(ex_matrix, bound_var, fresh):
            return (
                False,
                "The chosen fresh name is not free for the existential variable in the cited matrix",
            )
        matrix_inst = self._substitute_term_in_parsed(ex_matrix, bound_var, fresh)
        if not self._parsed_expressions_equal(matrix_inst, start_parsed):
            return (
                False,
                "The cited subproof assumption must be the existential matrix with its bound "
                f"variable replaced uniformly by the fresh name '{fresh}'",
            )

        end_line = self.get_line_by_number(cited_end)
        if not end_line or not (end_line.statement or "").strip():
            return False, "The cited subproof must end with a formula on its last line"
        if not self._statements_equivalent(end_line.statement, conclusion_line.statement):
            return (
                False,
                "The last line of the cited subproof must match the inferred sentence in ∃E",
            )
        if self._name_occurs_as_identifier_in_statement(fresh, conclusion_line.statement or ""):
            return (
                False,
                f"The inferred sentence must not contain the fresh name '{fresh}' in ∃E",
            )
        return True, "∃E rule correctly applied"

    def validate_disjunction_introduction(self, conclusion_line_number, premise_line_number):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "One or more lines not found"
        cites, err = self._cited_lines_ready(
            [premise_line_number], inferred_line, require_scope_here=False
        )
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_disjunction_introduction(
            inferred_line.statement, premise_line.statement
        )

    def _split_top_level_disjuncts(self, statement: str):
        s = self._strip_outer_grouping((statement or "").strip())
        if not s:
            return []
        left, right = self._split_top_level_disjunction(s)
        if left is None or right is None:
            return [s]
        return self._split_top_level_disjuncts(left) + self._split_top_level_disjuncts(
            right
        )

    def _subproof_by_start_line(self, start_line_number: int):
        line = self.get_line_by_number(start_line_number)
        if not line:
            return None
        if line.line_type == "subproof_start" and getattr(line, "subproof", None):
            return line.subproof
        return None

    def _subproof_bounds(self, subproof):
        if not subproof or not subproof.start_line:
            return None, None
        start = subproof.start_line.line_number
        lines = self.get_lines_in_subproof(subproof)
        if not lines:
            return start, start
        end = max(line.line_number for line in lines)
        return start, end

    def _subproof_contains_statement(self, subproof, target_stmt: str) -> bool:
        """True if the assumption or any line inside the subproof matches target_stmt."""
        if not subproof or not subproof.start_line:
            return False
        if self._statements_equivalent(subproof.start_line.statement, target_stmt):
            return True
        for line in self.get_lines_in_subproof(subproof):
            if self._statements_equivalent(line.statement, target_stmt):
                return True
        return False

    def _subproof_supports_implication(
        self,
        subproof,
        antecedent: str,
        consequent: str,
        *,
        cutoff_line_number: int | None = None,
    ) -> bool:
        if not subproof or not subproof.start_line:
            print(
                "[BicondDbg] _subproof_supports_implication: missing subproof/start",
                {"antecedent": antecedent, "consequent": consequent},
            )
            return False
        print(
            "[BicondDbg] _subproof_supports_implication: begin",
            {
                "subproof_start_line": subproof.start_line.line_number,
                "subproof_start_stmt": subproof.start_line.statement,
                "antecedent": antecedent,
                "consequent": consequent,
                "cutoff": cutoff_line_number,
            },
        )
        if not self._statements_equivalent(subproof.start_line.statement, antecedent):
            print(
                "[BicondDbg] _subproof_supports_implication: antecedent mismatch",
                {
                    "start_stmt": subproof.start_line.statement,
                    "antecedent": antecedent,
                },
            )
            return False
        if self._subproof_contains_statement(subproof, consequent):
            print(
                "[BicondDbg] _subproof_supports_implication: consequent found in subproof",
                {"consequent": consequent},
            )
            return True

        # Also accept patterns where the cited subproof is closed and the
        # implication consequent is written later at the parent scope.
        _, end_ln = self._subproof_bounds(subproof)
        if end_ln is None:
            print("[BicondDbg] _subproof_supports_implication: no subproof end")
            return False
        all_lines = self.get_all_lines()
        for i, line in enumerate(all_lines):
            if line.line_number != end_ln:
                continue
            expected_parent = subproof.parent_subproof
            print(
                "[BicondDbg] _subproof_supports_implication: scanning parent-scope lines",
                {
                    "end_line": end_ln,
                    "expected_parent_start": (
                        expected_parent.start_line.line_number
                        if expected_parent and expected_parent.start_line
                        else None
                    ),
                    "cutoff": cutoff_line_number,
                },
            )
            for j in range(i + 1, len(all_lines)):
                candidate = all_lines[j]
                if (
                    cutoff_line_number is not None
                    and candidate.line_number >= cutoff_line_number
                ):
                    print(
                        "[BicondDbg] _subproof_supports_implication: hit cutoff",
                        {"candidate_line": candidate.line_number},
                    )
                    break
                if not self._statements_equivalent(candidate.statement, consequent):
                    continue
                actual_parent = self._innermost_subproof_housing_line(candidate)
                print(
                    "[BicondDbg] _subproof_supports_implication: consequent candidate",
                    {
                        "candidate_line": candidate.line_number,
                        "candidate_stmt": candidate.statement,
                        "actual_parent_start": (
                            actual_parent.start_line.line_number
                            if actual_parent and actual_parent.start_line
                            else None
                        ),
                        "parent_match": actual_parent is expected_parent,
                    },
                )
                if actual_parent is expected_parent:
                    return True
            print("[BicondDbg] _subproof_supports_implication: no matching consequent at parent scope")
            return False
        print(
            "[BicondDbg] _subproof_supports_implication: end line not found in all_lines",
            {"end_line": end_ln},
        )
        return False

    def _validate_disjunction_elimination_core(
        self, conclusion_statement: str, disjunction_line, subproof_ranges, conclusion_line_number=None
    ):
        if not disjunction_line:
            return False, "Cited disjunction line not found"
        disj_stmt = (disjunction_line.statement or "").strip()
        disjuncts = self._split_top_level_disjuncts(disj_stmt)
        if len(disjuncts) < 2:
            return False, "Cited line is not a disjunction"
        if len(subproof_ranges) != len(disjuncts):
            return (
                False,
                f"∨E needs one subproof for each disjunct (got {len(subproof_ranges)} ranges, need {len(disjuncts)})",
            )
        conc = (conclusion_statement or "").strip()
        if not conc:
            return False, "Missing inferred sentence"
        used_disjunct_indices = set()
        for start_line_number, end_line_number in subproof_ranges:
            subproof = self._subproof_by_start_line(start_line_number)
            if subproof is None:
                return False, f"Line {start_line_number} is not a subproof start line"
            actual_start, actual_end = self._subproof_bounds(subproof)
            if actual_start != start_line_number or actual_end != end_line_number:
                return (
                    False,
                    f"Cited range {start_line_number}-{end_line_number} does not match the subproof range {actual_start}-{actual_end}",
                )
            if conclusion_line_number is not None and end_line_number >= conclusion_line_number:
                return False, "Each cited subproof must end before this line"
            assumption_stmt = (subproof.start_line.statement or "").strip()
            if not assumption_stmt:
                return (
                    False,
                    f"Subproof {start_line_number}-{end_line_number} has no assumption statement",
                )
            subproof_end_line = self.get_line_by_number(end_line_number)
            if not subproof_end_line:
                return False, f"Subproof end line {end_line_number} not found"
            if not self._statements_equivalent(subproof_end_line.statement, conc):
                return (
                    False,
                    f"Subproof {start_line_number}-{end_line_number} does not end with '{conc}'",
                )
            matched_idx = None
            for idx, disjunct in enumerate(disjuncts):
                if idx in used_disjunct_indices:
                    continue
                if self._statements_equivalent(assumption_stmt, disjunct):
                    matched_idx = idx
                    break
            if matched_idx is None:
                return (
                    False,
                    f"Subproof assumption '{assumption_stmt}' is not a remaining disjunct of '{disj_stmt}'",
                )
            used_disjunct_indices.add(matched_idx)
        return True, "∨E rule correctly applied"

    def validate_disjunction_elimination(
        self, conclusion_line_number, disjunction_line_number, subproof_ranges
    ):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        disjunction_line = self.get_line_by_number(disjunction_line_number)
        if not all([conclusion_line, disjunction_line]):
            return False, "One or more lines not found"
        if disjunction_line.line_number >= conclusion_line.line_number:
            return (
                False,
                "Disjunction line must come before the inferred sentence",
            )
        if not self._reiteration_scope_ok(disjunction_line, conclusion_line):
            return False, "That disjunction line is not available here (subproof scope)"
        return self._validate_disjunction_elimination_core(
            conclusion_line.statement,
            disjunction_line,
            subproof_ranges,
            conclusion_line_number=conclusion_line_number,
        )

    def _innermost_subproof_housing_line(self, line):
        if line.line_type == "subproof_start" and getattr(line, "subproof", None):
            return line.subproof
        return getattr(line, "parent_subproof", None)

    def _subproof_is_nested_within(self, inner, outer):
        cur = inner
        while cur is not None:
            if cur is outer:
                return True
            cur = cur.parent_subproof
        return False

    def _reiteration_scope_ok(self, source_line, conclusion_line):
        ds = self._innermost_subproof_housing_line(source_line)
        dt = self._innermost_subproof_housing_line(conclusion_line)
        if ds is None:
            return True
        if dt is None:
            return False
        return self._subproof_is_nested_within(dt, ds)

    def _line_is_available_here(self, source_line, conclusion_line):
        return self._reiteration_scope_ok(source_line, conclusion_line)

    def _line_is_available_on_goal(self, source_line):
        return self._innermost_subproof_housing_line(source_line) is None

    def validate_reiteration(self, conclusion_line_number, source_line_number):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        source_line = self.get_line_by_number(source_line_number)
        if not all([conclusion_line, source_line]):
            return False, "One or more lines not found"
        if source_line.line_number >= conclusion_line.line_number:
            return (
                False,
                "Cited line must come before the inferred sentence",
            )
        if not self._statements_equivalent(
            conclusion_line.statement, source_line.statement
        ):
            return (
                False,
                f"Inferred sentence does not match line {source_line_number} "
                f"('{source_line.statement.strip()}')",
            )
        if not self._line_is_available_here(source_line, conclusion_line):
            return False, "Cited line is not available here (subproof scope)"
        return True, "R rule correctly applied"

    def validate_equality_introduction(self, conclusion_line_number):
        inferred_line = self.get_line_by_number(conclusion_line_number)
        if not inferred_line:
            return False, "Line not found"
        return self._check_equality_introduction(inferred_line.statement)

    def validate_equality_introduction_for_goal(self, goal_statement: str):
        return self._check_equality_introduction(goal_statement)

    def validate_equality_elimination_for_goal(
        self, goal_statement: str, formula_line_number: int, identity_line_number: int
    ):
        formula_line = self.get_line_by_number(formula_line_number)
        identity_line = self.get_line_by_number(identity_line_number)
        cites, err = self._cited_lines_ready(
            [formula_line_number, identity_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        formula_line, identity_line = cites
        return self._check_equality_elimination_statements(
            formula_line.statement, identity_line.statement, goal_statement
        )

    def validate_universal_elimination_for_goal(
        self, goal_statement: str, universal_line_number: int
    ):
        cites, err = self._cited_lines_ready(
            [universal_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        (univ_line,) = cites
        return self._check_universal_elimination(
            univ_line.statement, goal_statement
        )

    def validate_existential_introduction_for_goal(
        self, goal_statement: str, instance_line_number: int
    ):
        cites, err = self._cited_lines_ready(
            [instance_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        (instance_line,) = cites
        return self._check_existential_introduction(
            instance_line.statement, goal_statement
        )

    def validate_existential_elimination_for_goal(
        self,
        goal_statement: str,
        existential_line_number: int,
        cited_start: int,
        cited_end: int,
    ):
        existential_line = self.get_line_by_number(existential_line_number)
        if not existential_line:
            return False, "Cited existential line not found"
        if not self._line_is_available_on_goal(existential_line):
            return False, "Existential line is not available here (subproof scope)"
        if cited_start >= cited_end:
            return False, "Invalid subproof range (start must be before end)"

        subproof = self._subproof_by_start_line(cited_start)
        if not subproof:
            return False, f"Line {cited_start} is not a subproof start line"
        actual_start, actual_end = self._subproof_bounds(subproof)
        if actual_start is None:
            return False, "Could not determine subproof bounds"
        if actual_start != cited_start or actual_end != cited_end:
            return (
                False,
                f"Cited range {cited_start}-{cited_end} does not match the subproof "
                f"range {actual_start}-{actual_end}",
            )

        all_lines = self.get_all_lines()
        if not all_lines:
            return False, "Proof has no lines to cite for ∃E"
        last_line = all_lines[-1]
        if last_line.line_number != cited_end:
            return (
                False,
                "∃E on the goal requires the cited subproof to end on the last line of the proof "
                f"(expected end line {cited_end}, last line is {last_line.line_number})",
            )

        ex_stmt = self._strip_outer_grouping((existential_line.statement or "").strip())
        try:
            ex_parsed = self._predicate_parser.parse(ex_stmt)
        except ValueError as e:
            return False, f"Cannot parse the cited existential line: {e}"
        outer_ex = self._outer_existential(ex_parsed)
        if outer_ex is None:
            return (
                False,
                "∃E requires the first cited line to be existentially quantified at the "
                "outermost level (e.g. ∃x S(x))",
            )
        bound_var, ex_matrix = outer_ex

        start_line = subproof.start_line
        fresh_raw = getattr(start_line, "fresh_constant", None)
        fresh = (fresh_raw or "").strip() if fresh_raw else ""
        if not fresh:
            return (
                False,
                "∃E requires a fresh name on the subproof start line (pick a-f in the dropdown)",
            )
        if not is_fol_name(fresh):
            return (
                False,
                "Fresh name must be an individual constant (a-f or n+digits) from the dropdown",
            )

        virtual_conclusion_line = last_line.line_number + 1
        if self._fresh_constant_used_outside_subproof(
            fresh, cited_start, cited_end, virtual_conclusion_line
        ):
            return (
                False,
                f"The name '{fresh}' must not occur outside the cited subproof "
                f"(lines {cited_start}-{cited_end}) before the goal",
            )

        start_stmt = self._strip_outer_grouping((start_line.statement or "").strip())
        if not start_stmt:
            return (
                False,
                "∃E requires the cited subproof to start with an assumption formula "
                "matching an instance of the existential matrix",
            )
        try:
            start_parsed = self._predicate_parser.parse(start_stmt)
        except ValueError as e:
            return False, f"Cannot parse the cited subproof assumption: {e}"
        if not self._atom_free_for_var_in_parsed(ex_matrix, bound_var, fresh):
            return (
                False,
                "The chosen fresh name is not free for the existential variable in the cited matrix",
            )
        matrix_inst = self._substitute_term_in_parsed(ex_matrix, bound_var, fresh)
        if not self._parsed_expressions_equal(matrix_inst, start_parsed):
            return (
                False,
                "The cited subproof assumption must be the existential matrix with its bound "
                f"variable replaced uniformly by the fresh name '{fresh}'",
            )

        end_line = self.get_line_by_number(cited_end)
        if not end_line or not (end_line.statement or "").strip():
            return False, "The cited subproof must end with a formula on its last line"
        if not self._statements_equivalent(end_line.statement, goal_statement):
            return (
                False,
                "The last line of the cited subproof must match the goal sentence in ∃E",
            )
        if self._name_occurs_as_identifier_in_statement(fresh, goal_statement or ""):
            return (
                False,
                f"The goal sentence must not contain the fresh name '{fresh}' in ∃E",
            )
        return True, "∃E rule correctly applied"

    def validate_reiteration_for_goal(self, goal_statement, source_line_number):
        source_line = self.get_line_by_number(source_line_number)
        if not source_line:
            return False, "Cited line not found"
        if not self._statements_equivalent(goal_statement, source_line.statement):
            return (
                False,
                f"Inferred sentence does not match line {source_line_number} "
                f"('{source_line.statement.strip()}')",
            )
        if not self._line_is_available_on_goal(source_line):
            return False, "Cited line is not available here (subproof scope)"
        return True, "R rule correctly applied"

    def validate_goal_derivation(self, goal_statement: str, goal_justification: str):
        goal_statement = (goal_statement or "").strip()
        goal_justification = (goal_justification or "").strip()
        if not goal_statement:
            return False, "Enter an inferred sentence."
        if not goal_justification:
            return False, "Enter a justification (e.g. ∧E1)."
        rule, referenced_lines = self.parse_justification(goal_justification)
        if not rule:
            return False, f"Unrecognized rule: '{goal_justification}'"
        if rule in ["→I", "->I"]:
            return self.validate_implication_introduction_for_goal(goal_statement)
        if rule in ["↔I", "<->I"]:
            return (
                False,
                "↔I is not used on the last row; close the cited subproofs on inferred lines instead.",
            )
        if rule in ["¬I", "~I", "!I"]:
            return (
                False,
                "¬I is not used on the last row; close the subproof on an inferred line instead.",
            )
        if rule == "∀I":
            if len(referenced_lines) != 2:
                return False, "∀I requires a subproof range (e.g. ∀I 3-9)."
            return self.validate_universal_introduction_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["→E", "->E"]:
            if len(referenced_lines) != 2:
                return False, "→E requires exactly two cited lines (e.g. →E1,2)."
            return self.validate_implication_elimination_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["↔E", "<->E"]:
            if len(referenced_lines) != 2:
                return False, "↔E requires exactly two cited lines (e.g. ↔E1,2)."
            return self.validate_biconditional_elimination_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∧I", "&I", "^I"]:
            if len(referenced_lines) != 2:
                return False, "∧I requires exactly two cited lines (e.g. ∧I1,2)."
            return self.validate_conjunction_introduction_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∨I", "|I"]:
            if len(referenced_lines) != 1:
                return False, "∨I requires exactly one cited line (e.g. ∨I1)."
            return self.validate_disjunction_introduction_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule in ["∨E", "|E"]:
            if len(referenced_lines) < 5 or len(referenced_lines) % 2 == 0:
                return (
                    False,
                    "∨E requires a disjunction line and at least two subproof ranges (e.g. ∨E 1,2-3,4-5).",
                )
            disjunction_line_number = referenced_lines[0]
            subproof_ranges = [
                (referenced_lines[i], referenced_lines[i + 1])
                for i in range(1, len(referenced_lines), 2)
            ]
            return self.validate_disjunction_elimination_for_goal(
                goal_statement, disjunction_line_number, subproof_ranges
            )
        if rule in ["∧E", "&E", "^E"]:
            if len(referenced_lines) != 1:
                return False, "∧E requires exactly one cited line (e.g. ∧E1)."
            return self.validate_conjunction_elimination_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule in ["¬E", "~E"]:
            if len(referenced_lines) != 1:
                return False, "¬E requires exactly one cited line (e.g. ¬E1)."
            return self.validate_negation_elimination_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule == "⊥I":
            if len(referenced_lines) != 2:
                return False, "⊥I requires exactly two cited lines (e.g. ⊥I1,2)."
            return self.validate_contradiction_introduction_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule == "⊥E":
            if len(referenced_lines) != 1:
                return False, "⊥E requires exactly one cited line (e.g. ⊥E1)."
            return self.validate_contradiction_elimination_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule in ["R", "Reit", "Reiter"]:
            if len(referenced_lines) != 1:
                return False, "R requires exactly one cited line (e.g. R1)."
            return self.validate_reiteration_for_goal(goal_statement, referenced_lines[0])
        if rule == "=E":
            if len(referenced_lines) != 2:
                return False, "=E requires exactly two cited lines (formula, then identity), e.g. =E1,2."
            return self.validate_equality_elimination_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule == "=I":
            if len(referenced_lines) != 0:
                return False, "=I does not cite any lines (use '=I' alone)."
            return self.validate_equality_introduction_for_goal(goal_statement)
        if rule in ["∀E", "@E"]:
            if len(referenced_lines) != 1:
                return False, "∀E requires exactly one cited line (e.g. ∀E1)."
            return self.validate_universal_elimination_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule in ["∃I", "€I"]:
            if len(referenced_lines) != 1:
                return False, "∃I requires exactly one cited line (e.g. ∃I1)."
            return self.validate_existential_introduction_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule == "∃E":
            if len(referenced_lines) != 3:
                return False, "∃E requires an existential line and subproof range (e.g. ∃E 3,4-10)."
            return self.validate_existential_elimination_for_goal(
                goal_statement,
                referenced_lines[0],
                referenced_lines[1],
                referenced_lines[2],
            )
        return False, f"Rule '{goal_justification}' is not yet implemented"

    def validate_conjunction_elimination_for_goal(self, goal_statement, premise_line_number):
        cites, err = self._cited_lines_ready([premise_line_number], anchor_line=None)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_conjunction_elimination(goal_statement, premise_line.statement)

    def validate_conjunction_introduction_for_goal(
        self, goal_statement, premise1_line_number, premise2_line_number
    ):
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_conjunction_introduction(
            goal_statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_disjunction_introduction_for_goal(self, goal_statement, premise_line_number):
        cites, err = self._cited_lines_ready([premise_line_number], anchor_line=None)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_disjunction_introduction(
            goal_statement,
            premise_line.statement,
        )

    def validate_disjunction_elimination_for_goal(
        self, goal_statement, disjunction_line_number, subproof_ranges
    ):
        disjunction_line = self.get_line_by_number(disjunction_line_number)
        if not disjunction_line:
            return False, "Cited disjunction line not found"
        return self._validate_disjunction_elimination_core(
            goal_statement, disjunction_line, subproof_ranges, conclusion_line_number=None
        )

    def validate_implication_elimination_for_goal(
        self, goal_statement, premise1_line_number, premise2_line_number
    ):
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_implication_elimination(
            goal_statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_biconditional_elimination_for_goal(
        self, goal_statement, premise1_line_number, premise2_line_number
    ):
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_biconditional_elimination(
            goal_statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_negation_elimination_for_goal(self, goal_statement, premise_line_number):
        cites, err = self._cited_lines_ready([premise_line_number], anchor_line=None)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_negation_elimination(
            goal_statement, premise_line.statement
        )

    def validate_contradiction_introduction_for_goal(
        self, goal_statement, premise1_line_number, premise2_line_number
    ):
        cites, err = self._cited_lines_ready(
            [premise1_line_number, premise2_line_number], anchor_line=None
        )
        if cites is None:
            return False, err
        premise1_line, premise2_line = cites
        return self._check_contradiction_introduction(
            goal_statement,
            premise1_line.statement,
            premise2_line.statement,
        )

    def validate_contradiction_elimination_for_goal(
        self, goal_statement, premise_line_number
    ):
        cites, err = self._cited_lines_ready([premise_line_number], anchor_line=None)
        if cites is None:
            return False, err
        (premise_line,) = cites
        return self._check_contradiction_elimination(
            goal_statement, premise_line.statement
        )
