"""
Validation logic for Fitch-style natural deduction proofs.

This module keeps parsing and rule checking separate from proof line/subproof
organization in `proof_model.py`.
"""

import re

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

    def parse_justification(self, justification):
        justification = justification.strip()
        if not justification:
            return "", []

        disj_elim_refs = self._parse_disjunction_elimination_citations(justification)
        if disj_elim_refs is not None:
            return "∨E", disj_elim_refs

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
            "→I",
            "->I",
            "=E",
            "=I",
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
        if rule in ["→E", "->E"]:
            if len(referenced_lines) != 2:
                return False, "→E requires exactly two referenced lines"
            return self.validate_implication_elimination(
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
        return None, f"Rule '{line.justification}' is not yet implemented"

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
        return self._strip_outer_grouping(a) == self._strip_outer_grouping(b)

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

    def _statement_is_only_atomic_identity(self, statement: str) -> bool:
        s = self._strip_outer_grouping((statement or "").strip())
        left, right = self._split_top_level_equality(s)
        if left is None or right is None:
            return False
        lid = left.strip()
        rid = right.strip()
        if not self._IDENT_TERM_RE.match(lid) or not self._IDENT_TERM_RE.match(rid):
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
                    "When the first cited line is an identity, the conclusion must be "
                    "an atomic identity (e.g. a=c)",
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
                "Conclusion is not the first identity with one side of the second "
                "identity substituted uniformly on both terms",
            )

        try:
            parsed_form = self._predicate_parser.parse(formula_stmt.strip())
        except ValueError as e:
            return False, f"Cannot parse the first cited line as a formula: {e}"
        try:
            parsed_conc = self._predicate_parser.parse(conclusion_stmt.strip())
        except ValueError as e:
            return False, f"Cannot parse the conclusion: {e}"
        for old, new in ((t1, t2), (t2, t1)):
            cand = self._substitute_term_in_parsed(parsed_form, old, new)
            if self._parsed_expressions_equal(cand, parsed_conc):
                return True, "=E rule correctly applied"
        return (
            False,
            "Conclusion is not the first cited formula with one side of the identity "
            "substituted for the other (uniform substitution)",
        )

    def _check_equality_introduction(self, statement: str, *, subject: str = "Conclusion"):
        """=I: same term both sides of a single top-level equality."""
        left, right = self._split_top_level_equality(statement)
        if left is None or right is None:
            return False, f"{subject} is not an equality (use a single top-level '=')"
        if not self._statements_equivalent(left, right):
            return (
                False,
                f"=I requires the same term on both sides of '=' "
                f"(got '{left.strip()}' and '{right.strip()}')",
            )
        return True, "=I rule correctly applied"

    def _check_conjunction_introduction(
        self,
        conclusion_stmt: str,
        premise1_stmt: str,
        premise2_stmt: str,
        *,
        subject: str,
        mismatch_lead: str = "Premises",
        mismatch_negation: str = "don't",
    ):
        """∧I: conclusion is A∧B; premises match the two conjuncts (order-independent)."""
        stmt = conclusion_stmt or ""
        if "∧" not in stmt and "&" not in stmt and "^" not in stmt:
            return False, f"{subject} is not a conjunction"
        left_conjunct, right_conjunct = self._split_top_level_conjunction(stmt)
        if left_conjunct is None or right_conjunct is None:
            ctx = "goal" if subject == "Goal" else "conclusion"
            return False, f"Invalid conjunction format in {ctx}"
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
            f"{mismatch_lead} '{p1}' and '{p2}' {mismatch_negation} match conjuncts "
            f"'{left_conjunct}' and '{right_conjunct}'",
        )

    def _check_conjunction_elimination(
        self, conclusion_stmt: str, premise_stmt: str, *, subject: str
    ):
        """∧E: conclusion is one conjunct of cited conjunction."""
        left_conjunct, right_conjunct = self._split_top_level_conjunction(premise_stmt)
        if left_conjunct is None or right_conjunct is None:
            return False, "Referenced line is not a conjunction"
        c = (conclusion_stmt or "").strip()
        if self._statements_equivalent(c, left_conjunct) or self._statements_equivalent(
            c, right_conjunct
        ):
            return True, "∧E rule correctly applied"
        return (
            False,
            f"{subject} '{c}' is not one of the conjuncts "
            f"'{left_conjunct}' or '{right_conjunct}'",
        )

    def _check_disjunction_introduction(
        self,
        conclusion_stmt: str,
        premise_stmt: str,
        *,
        subject: str,
        bad_premise_lead: str = "Premise",
    ):
        """∨I: premise matches one disjunct of conclusion disjunction."""
        stmt = conclusion_stmt or ""
        if "∨" not in stmt and "|" not in stmt:
            return False, f"{subject} is not a disjunction"
        left_d, right_d = self._split_top_level_disjunction(stmt)
        if left_d is None or right_d is None:
            ctx = "goal" if subject == "Goal" else "conclusion"
            return False, f"Invalid disjunction format in {ctx}"
        prem = premise_stmt.strip()
        if self._statements_equivalent(prem, left_d) or self._statements_equivalent(
            prem, right_d
        ):
            return True, "∨I rule correctly applied"
        return (
            False,
            f"{bad_premise_lead} '{prem}' is not the left or right disjunct of '{stmt.strip()}'",
        )

    def _check_implication_elimination(
        self,
        conclusion_stmt: str,
        premise1_stmt: str,
        premise2_stmt: str,
        *,
        p1_label: str,
        p2_label: str,
        conclusion_label: str,
        invalid_impl_in: str = "premise 1",
        p2_quote_in_antecedent_error: bool = True,
    ):
        """→E: premise1 is A→B, premise2 is A, conclusion is B."""
        if not self._statement_contains_implication_arrow(premise1_stmt):
            return False, f"{p1_label} is not an implication"
        antecedent, consequent = self._split_top_level_implication(premise1_stmt)
        if antecedent is None or consequent is None:
            return False, f"Invalid implication format in {invalid_impl_in}"
        if not self._statements_equivalent(premise2_stmt, antecedent):
            if p2_quote_in_antecedent_error:
                msg = (
                    f"{p2_label} '{premise2_stmt.strip()}' is not the antecedent '{antecedent}'"
                )
            else:
                msg = f"{p2_label} is not the antecedent '{antecedent}'"
            return False, msg
        if not self._statements_equivalent(conclusion_stmt, consequent):
            if conclusion_label == "Goal":
                return False, f"Goal is not the consequent '{consequent}'"
            return (
                False,
                f"Conclusion '{(conclusion_stmt or '').strip()}' is not the consequent '{consequent}'",
            )
        return True, "→E rule correctly applied"

    def validate_equality_elimination(
        self, conclusion_line_number, formula_line_number, identity_line_number
    ):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        formula_line = self.get_line_by_number(formula_line_number)
        identity_line = self.get_line_by_number(identity_line_number)
        if not all([conclusion_line, formula_line, identity_line]):
            return False, "One or more lines not found"
        if formula_line.line_number >= conclusion_line.line_number:
            return False, "First cited line must come before the conclusion"
        if identity_line.line_number >= conclusion_line.line_number:
            return False, "Second cited line must come before the conclusion"
        if not self._line_is_available_here(formula_line, conclusion_line):
            return False, "First cited line is not available here (subproof scope)"
        if not self._line_is_available_here(identity_line, conclusion_line):
            return False, "Second cited line is not available here (subproof scope)"
        return self._check_equality_elimination_statements(
            formula_line.statement, identity_line.statement, conclusion_line.statement
        )

    def validate_implication_introduction(self, conclusion_line_number):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        if not conclusion_line:
            return False, "Conclusion line not found"
        if not conclusion_line.statement or not self._statement_contains_implication_arrow(
            conclusion_line.statement
        ):
            return False, "Conclusion is not an implication"

        all_lines = self.get_all_lines()
        conclusion_index = None
        for i, line in enumerate(all_lines):
            if line.line_number == conclusion_line_number:
                conclusion_index = i
                break
        if conclusion_index is None or conclusion_index == 0:
            return False, "No subproof found before conclusion"

        previous_line = all_lines[conclusion_index - 1]
        subproof = self.get_subproof_for_line(previous_line.line_number)
        if not subproof:
            return False, "No subproof found ending at previous line"

        subproof_lines = self.get_lines_in_subproof(subproof)
        if not subproof_lines:
            return False, "Subproof has no lines"

        antecedent, consequent = self._split_top_level_implication(conclusion_line.statement)
        if antecedent is None or consequent is None:
            return False, "Invalid implication format"
        first_line = subproof_lines[0]
        if not self._statements_equivalent(first_line.statement, antecedent):
            return False, f"Subproof doesn't start with antecedent '{antecedent}'"
        last_line = subproof_lines[-1]
        if not self._statements_equivalent(last_line.statement, consequent):
            return False, f"Subproof doesn't end with consequent '{consequent}'"
        return True, "→I rule correctly applied"

    def validate_implication_elimination(
        self, conclusion_line_number, premise1_line_number, premise2_line_number
    ):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([conclusion_line, premise1_line, premise2_line]):
            return False, "One or more lines not found"
        if premise1_line.line_number >= conclusion_line.line_number:
            return False, "Premise 1 must come before the conclusion"
        if premise2_line.line_number >= conclusion_line.line_number:
            return False, "Premise 2 must come before the conclusion"
        if not self._line_is_available_here(premise1_line, conclusion_line):
            return False, "Premise 1 is not available here (subproof scope)"
        if not self._line_is_available_here(premise2_line, conclusion_line):
            return False, "Premise 2 is not available here (subproof scope)"
        return self._check_implication_elimination(
            conclusion_line.statement,
            premise1_line.statement,
            premise2_line.statement,
            p1_label="Premise 1",
            p2_label="Premise 2",
            conclusion_label="Conclusion",
        )

    def validate_conjunction_introduction(
        self, conclusion_line_number, premise1_line_number, premise2_line_number
    ):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([conclusion_line, premise1_line, premise2_line]):
            return False, "One or more lines not found"
        return self._check_conjunction_introduction(
            conclusion_line.statement,
            premise1_line.statement,
            premise2_line.statement,
            subject="Conclusion",
        )

    def validate_conjunction_elimination(self, conclusion_line_number, premise_line_number):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise_line = self.get_line_by_number(premise_line_number)
        if not all([conclusion_line, premise_line]):
            return False, "One or more lines not found"
        if premise_line.line_number >= conclusion_line.line_number:
            return False, "Referenced line must come before the conclusion"
        if not self._line_is_available_here(premise_line, conclusion_line):
            return False, "Referenced line is not available here (subproof scope)"
        return self._check_conjunction_elimination(
            conclusion_line.statement, premise_line.statement, subject="Conclusion"
        )

    def validate_disjunction_introduction(self, conclusion_line_number, premise_line_number):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise_line = self.get_line_by_number(premise_line_number)
        if not all([conclusion_line, premise_line]):
            return False, "One or more lines not found"
        if premise_line.line_number >= conclusion_line.line_number:
            return False, "Referenced line must come before the conclusion"
        return self._check_disjunction_introduction(
            conclusion_line.statement, premise_line.statement, subject="Conclusion"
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

    def _validate_disjunction_elimination_core(
        self, conclusion_statement: str, disjunction_line, subproof_ranges, conclusion_line_number=None
    ):
        if not disjunction_line:
            return False, "Referenced disjunction line not found"
        disj_stmt = (disjunction_line.statement or "").strip()
        disjuncts = self._split_top_level_disjuncts(disj_stmt)
        if len(disjuncts) < 2:
            return False, "Referenced line is not a disjunction"
        if len(subproof_ranges) != len(disjuncts):
            return (
                False,
                f"∨E needs one subproof for each disjunct (got {len(subproof_ranges)} ranges, need {len(disjuncts)})",
            )
        conc = (conclusion_statement or "").strip()
        if not conc:
            return False, "Missing conclusion statement"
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
                return False, "Each cited subproof must end before the conclusion line"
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
            return False, "Disjunction line must come before the conclusion line"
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
            return False, "Referenced line must come before this line"
        if not self._statements_equivalent(
            conclusion_line.statement, source_line.statement
        ):
            return (
                False,
                f"Sentence does not match line {source_line_number} ('{source_line.statement.strip()}')",
            )
        if not self._line_is_available_here(source_line, conclusion_line):
            return False, "That line is not available here (subproof scope)"
        return True, "R rule correctly applied"

    def validate_equality_introduction(self, conclusion_line_number):
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        if not conclusion_line:
            return False, "Line not found"
        return self._check_equality_introduction(
            conclusion_line.statement, subject="Conclusion"
        )

    def validate_equality_introduction_for_goal(self, goal_statement: str):
        return self._check_equality_introduction(goal_statement, subject="Goal")

    def validate_equality_elimination_for_goal(
        self, goal_statement: str, formula_line_number: int, identity_line_number: int
    ):
        formula_line = self.get_line_by_number(formula_line_number)
        identity_line = self.get_line_by_number(identity_line_number)
        if not all([formula_line, identity_line]):
            return False, "One or more referenced lines not found"
        if not self._line_is_available_on_goal(formula_line):
            return False, "First cited line is not available on the goal row (subproof scope)"
        if not self._line_is_available_on_goal(identity_line):
            return False, "Second cited line is not available on the goal row (subproof scope)"
        return self._check_equality_elimination_statements(
            formula_line.statement, identity_line.statement, goal_statement
        )

    def validate_reiteration_for_goal(self, goal_statement, source_line_number):
        source_line = self.get_line_by_number(source_line_number)
        if not source_line:
            return False, "Referenced line not found"
        if not self._statements_equivalent(goal_statement, source_line.statement):
            return (
                False,
                f"Goal does not match line {source_line_number} ('{source_line.statement.strip()}')",
            )
        if not self._line_is_available_on_goal(source_line):
            return False, "Cannot reiterate from inside a subproof to the goal"
        return True, "R rule correctly applied"

    def validate_goal_derivation(self, goal_statement: str, goal_justification: str):
        goal_statement = (goal_statement or "").strip()
        goal_justification = (goal_justification or "").strip()
        if not goal_statement:
            return False, "Enter a goal sentence."
        if not goal_justification:
            return False, "Enter a rule for the goal (e.g. ∧E1)."
        rule, referenced_lines = self.parse_justification(goal_justification)
        if not rule:
            return False, f"Unrecognized rule: '{goal_justification}'"
        if rule in ["→I", "->I"]:
            return False, "→I is not validated on the goal row; close the subproof on an inferred line instead."
        if rule in ["→E", "->E"]:
            if len(referenced_lines) != 2:
                return False, "→E requires exactly two referenced lines (e.g. →E1,2)."
            return self.validate_implication_elimination_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∧I", "&I", "^I"]:
            if len(referenced_lines) != 2:
                return False, "∧I requires exactly two referenced lines (e.g. ∧I1,2)."
            return self.validate_conjunction_introduction_for_goal(
                goal_statement, referenced_lines[0], referenced_lines[1]
            )
        if rule in ["∨I", "|I"]:
            if len(referenced_lines) != 1:
                return False, "∨I requires exactly one referenced line (e.g. ∨I1)."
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
                return False, "∧E requires exactly one referenced line (e.g. ∧E1)."
            return self.validate_conjunction_elimination_for_goal(
                goal_statement, referenced_lines[0]
            )
        if rule in ["R", "Reit", "Reiter"]:
            if len(referenced_lines) != 1:
                return False, "R requires exactly one referenced line (e.g. R1)."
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
        return False, f"Rule '{goal_justification}' is not yet implemented"

    def validate_conjunction_elimination_for_goal(self, goal_statement, premise_line_number):
        premise_line = self.get_line_by_number(premise_line_number)
        if not premise_line:
            return False, "Referenced line not found"
        if not self._line_is_available_on_goal(premise_line):
            return False, "Referenced line is not available on the goal row (subproof scope)"
        return self._check_conjunction_elimination(
            goal_statement, premise_line.statement, subject="Goal"
        )

    def validate_conjunction_introduction_for_goal(
        self, goal_statement, premise1_line_number, premise2_line_number
    ):
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([premise1_line, premise2_line]):
            return False, "One or more referenced lines not found"
        if not self._line_is_available_on_goal(premise1_line):
            return False, "First referenced line is not available on the goal row (subproof scope)"
        if not self._line_is_available_on_goal(premise2_line):
            return False, "Second referenced line is not available on the goal row (subproof scope)"
        return self._check_conjunction_introduction(
            goal_statement,
            premise1_line.statement,
            premise2_line.statement,
            subject="Goal",
            mismatch_lead="Referenced lines",
            mismatch_negation="do not",
        )

    def validate_disjunction_introduction_for_goal(self, goal_statement, premise_line_number):
        premise_line = self.get_line_by_number(premise_line_number)
        if not premise_line:
            return False, "Referenced line not found"
        if not self._line_is_available_on_goal(premise_line):
            return False, "Referenced line is not available on the goal row (subproof scope)"
        return self._check_disjunction_introduction(
            goal_statement,
            premise_line.statement,
            subject="Goal",
            bad_premise_lead="Referenced line",
        )

    def validate_disjunction_elimination_for_goal(
        self, goal_statement, disjunction_line_number, subproof_ranges
    ):
        disjunction_line = self.get_line_by_number(disjunction_line_number)
        if not disjunction_line:
            return False, "Referenced disjunction line not found"
        return self._validate_disjunction_elimination_core(
            goal_statement, disjunction_line, subproof_ranges, conclusion_line_number=None
        )

    def validate_implication_elimination_for_goal(
        self, goal_statement, premise1_line_number, premise2_line_number
    ):
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([premise1_line, premise2_line]):
            return False, "One or more referenced lines not found"
        if not self._line_is_available_on_goal(premise1_line):
            return False, "First referenced line is not available on the goal row (subproof scope)"
        if not self._line_is_available_on_goal(premise2_line):
            return False, "Second referenced line is not available on the goal row (subproof scope)"
        return self._check_implication_elimination(
            goal_statement,
            premise1_line.statement,
            premise2_line.statement,
            p1_label="First referenced line",
            p2_label="Second reference",
            conclusion_label="Goal",
            invalid_impl_in="first reference",
            p2_quote_in_antecedent_error=False,
        )
