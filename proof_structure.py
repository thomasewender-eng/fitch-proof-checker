"""Compatibility layer for old imports.

New modules:
- `proof_model.py` for Proof/line/subproof organization
- `proof_validation.py` for rule parsing and validation
"""

from proof_model import Proof, ProofLine, Subproof
from proof_validation import ProofValidator

__all__ = ["Proof", "ProofLine", "Subproof", "ProofValidator"]
"""
Proof Structure Classes for Fitch-Style Natural Deduction
========================================================

This module contains the core data structures for representing and manipulating
Fitch-style natural deduction proofs.

Classes:
    - ProofLine: Represents a single line in a proof
    - Subproof: Represents a subproof with nested structure
    - Proof: Main proof container with premises, lines, and subproofs

Author: [Your Name]
Date: [Current Date]
Version: 1.0
"""

import re

from predicate_parser import PredicateParser


class ProofLine:
    """Represents a single line in a Fitch proof"""
    def __init__(self, line_number, statement, justification, line_type="inferred"):
        self.line_number = line_number
        self.statement = statement
        self.justification = justification
        self.line_type = line_type  # "premise", "inferred", "subproof_start"
        self.parent_subproof = None  # Reference to containing subproof
        
    def __str__(self):
        return f"Line {self.line_number}: {self.statement} [{self.justification}]"
    
    def get_indentation_level(self):
        """Get the indentation level based on subproof nesting"""
        if self.line_type == "subproof_start":
            # For subproof start lines, the indentation is based on the current subproof level
            # when this line was created, not on parent_subproof
            if hasattr(self, 'subproof') and self.subproof:
                return self.subproof.get_depth() + 1
            else:
                return 1  # First level subproof
        else:
            # For regular lines, indentation is based on parent subproof
            level = 0
            current = self.parent_subproof
            while current:
                level += 1
                current = current.parent_subproof
            return level

class Subproof:
    """Represents a subproof in a Fitch proof"""
    def __init__(self, start_line, parent_subproof=None):
        self.start_line = start_line  # The line that starts this subproof
        self.lines = []  # Lines within this subproof
        self.parent_subproof = parent_subproof  # Parent subproof (for nesting)
        self.end_line = None  # The line that ends this subproof (if finished)
        
    def add_line(self, line):
        """Add a line to this subproof"""
        line.parent_subproof = self
        self.lines.append(line)
        
    def get_all_lines(self):
        """Get all lines in this subproof (including nested subproofs)"""
        all_lines = []
        for line in self.lines:
            all_lines.append(line)
            if hasattr(line, 'subproof') and line.subproof:
                all_lines.extend(line.subproof.get_all_lines())
        return all_lines
    
    def get_depth(self):
        """Get the nesting depth of this subproof"""
        depth = 0
        current = self.parent_subproof
        while current:
            depth += 1
            current = current.parent_subproof
        return depth
    
    def find_line_by_number(self, line_number):
        """Find a line by its number within this subproof"""
        for line in self.lines:
            if line.line_number == line_number:
                return line
            # Check nested subproofs
            if hasattr(line, 'subproof') and line.subproof:
                found = line.subproof.find_line_by_number(line_number)
                if found:
                    return found
        return None

class Proof:
    """Main proof structure containing premises, subproofs, and lines"""
    def __init__(self):
        self.premises = []  # List of ProofLine objects for premises
        self.lines = []  # List of ProofLine objects for inferred lines
        self.subproofs = []  # List of Subproof objects
        self.current_subproof = None  # Currently active subproof
        self.next_line_number = 1  # Next available line number
        self._predicate_parser = PredicateParser()
        
    def add_premise(self, statement):
        """Add a premise to the proof"""
        line = ProofLine(self.next_line_number, statement, "premise", "premise")
        self.premises.append(line)
        self.next_line_number += 1
        return line
    
    def add_line(self, statement, justification, insert_after=None):
        """Add an inferred line to the proof"""
        line = ProofLine(self.next_line_number, statement, justification, "inferred")
        
        # Determine insertion position
        if insert_after is None:
            # Add at the end
            self.lines.append(line)
        else:
            # Insert after specified line
            insert_index = self._find_line_index(insert_after)
            if insert_index is not None:
                self.lines.insert(insert_index + 1, line)
            else:
                self.lines.append(line)
        
        # Add to current subproof if we're in one
        if self.current_subproof:
            self.current_subproof.add_line(line)
        
        # Renumber lines to ensure correct sequential numbering
        self.renumber_lines()
        
        return line
    
    def start_subproof(self, statement, justification, insert_after=None):
        """Start a new subproof"""
        parent_start = (
            self.current_subproof.start_line.line_number
            if self.current_subproof and self.current_subproof.start_line
            else None
        )
        print(
            f"[Subproof] start_subproof called "
            f"(parent_start={parent_start}, insert_after={insert_after})"
        )
        # Create the subproof start line
        line = ProofLine(self.next_line_number, statement, justification, "subproof_start")
        
        # Create the subproof object
        subproof = Subproof(line, self.current_subproof)
        line.subproof = subproof
        
        # Set the parent subproof for the line (for indentation)
        line.parent_subproof = self.current_subproof
        
        # Determine insertion position
        if insert_after is None:
            self.lines.append(line)
        else:
            insert_index = self._find_line_index(insert_after)
            if insert_index is not None:
                self.lines.insert(insert_index + 1, line)
            else:
                self.lines.append(line)
        
        # Add to current subproof if we're in one
        if self.current_subproof:
            self.current_subproof.add_line(line)
        
        self.subproofs.append(subproof)
        self.current_subproof = subproof
        
        # Renumber lines to ensure correct sequential numbering
        self.renumber_lines()
        print(
            f"[Subproof] opened subproof at line {line.line_number} "
            f"(parent_start={parent_start})"
        )
        
        return line, subproof
    
    def end_current_subproof(self):
        """End the current subproof"""
        if self.current_subproof:
            closing_start = (
                self.current_subproof.start_line.line_number
                if self.current_subproof.start_line
                else None
            )
            self.current_subproof.end_line = self.lines[-1] if self.lines else None
            closing_end = (
                self.current_subproof.end_line.line_number
                if self.current_subproof.end_line
                else None
            )
            self.current_subproof = self.current_subproof.parent_subproof
            next_current = (
                self.current_subproof.start_line.line_number
                if self.current_subproof and self.current_subproof.start_line
                else None
            )
            print(
                f"[Subproof] closed subproof start={closing_start}, end={closing_end}, "
                f"next_current_start={next_current}"
            )
    
    def delete_subproof(self, subproof):
        """Delete a subproof and all its contents"""
        if not subproof:
            return
        start_ln = subproof.start_line.line_number if subproof.start_line else None
        print(f"[Subproof] delete_subproof start={start_ln}")
        
        # Get all lines in the subproof (including nested subproofs)
        subproof_lines = self.get_lines_in_subproof(subproof)
        
        # Add the subproof start line to the list of lines to delete
        if subproof.start_line:
            subproof_lines.append(subproof.start_line)
        
        # Remove all lines from the main proof structure
        for line in subproof_lines:
            if line in self.lines:
                self.lines.remove(line)
            if line in self.premises:
                self.premises.remove(line)
            # Keep subproof internals consistent after deletion.
            if getattr(line, "parent_subproof", None) and line in line.parent_subproof.lines:
                line.parent_subproof.lines.remove(line)
            if line.line_type == "subproof_start" and getattr(line, "subproof", None):
                child_sp = line.subproof
                if child_sp in self.subproofs:
                    self.subproofs.remove(child_sp)
        
        # Remove the subproof from the subproofs list
        if subproof in self.subproofs:
            self.subproofs.remove(subproof)
        
        # If this was the current subproof, move to parent
        if self.current_subproof == subproof:
            self.current_subproof = subproof.parent_subproof
        
        # Renumber lines
        self.renumber_lines()
        print(
            f"[Subproof] delete_subproof completed start={start_ln}, "
            f"deleted_lines={len(subproof_lines)}"
        )
        
        return subproof_lines
    
    def _find_line_index(self, line_number):
        """Find the index of a line by its number"""
        for i, line in enumerate(self.lines):
            if line.line_number == line_number:
                return i
        return None
    
    def get_line_by_number(self, line_number):
        """Get a line by its number"""
        # Check premises first
        for premise in self.premises:
            if premise.line_number == line_number:
                return premise
        
        # Check inferred lines
        for line in self.lines:
            if line.line_number == line_number:
                return line
            # Check nested subproofs
            if hasattr(line, 'subproof') and line.subproof:
                found = line.subproof.find_line_by_number(line_number)
                if found:
                    return found
        return None
    
    def get_subproof_containing_line(self, line_number):
        """Get the subproof that contains a given line"""
        for subproof in self.subproofs:
            if subproof.find_line_by_number(line_number):
                return subproof
        return None
    
    def get_all_lines(self):
        """Get all lines in the proof (premises + inferred)"""
        all_lines = []
        all_lines.extend(self.premises)
        all_lines.extend(self.lines)
        return all_lines
    
    def renumber_lines(self):
        """Renumber all lines in the proof"""
        line_number = 1
        
        # Renumber premises
        for premise in self.premises:
            premise.line_number = line_number
            line_number += 1
        
        # Renumber inferred lines
        for line in self.lines:
            line.line_number = line_number
            line_number += 1
        
        self.next_line_number = line_number
    
    def get_subproof_for_line(self, line_number):
        """Get the subproof that contains a given line number"""
        for subproof in self.subproofs:
            if subproof.find_line_by_number(line_number):
                return subproof
        return None
    
    def get_lines_in_subproof(self, subproof):
        """Get all lines within a subproof (including nested subproofs)"""
        if not subproof:
            return []
        return subproof.get_all_lines()
    
    def get_subproof_range(self, subproof):
        """Get the line number range of a subproof (start to end)"""
        if not subproof or not subproof.start_line:
            return None, None
        
        start_line = subproof.start_line.line_number
        end_line = None
        
        # Find the end line by looking for the next line at the same or higher level
        all_lines = self.get_all_lines()
        start_index = None
        
        # Find the index of the start line
        for i, line in enumerate(all_lines):
            if line.line_number == start_line:
                start_index = i
                break
        
        if start_index is not None:
            # Look for the end of the subproof
            for i in range(start_index + 1, len(all_lines)):
                line = all_lines[i]
                if line.get_indentation_level() <= subproof.start_line.get_indentation_level():
                    # We've found a line at the same or higher level
                    end_line = all_lines[i - 1].line_number
                    break
            
            # If we didn't find an end, the subproof goes to the last line
            if end_line is None and all_lines:
                end_line = all_lines[-1].line_number
        
        return start_line, end_line

    def _parse_disjunction_elimination_citations(self, justification: str):
        """
        Parse ∨E / OR Elim citations.

        Accepted forms (examples):
          - ∨E 1,2-3,4-5
          - |E 1, 2-3, 4-5
          - OR Elim, 1, 2-3, 4-5
          - ∨ Elim: 1, 2–3, 4–5

        Returns:
          - list[int] in shape [disjunction_line, s1, e1, s2, e2, ...]
          - None if the text is not a recognized ∨E justification.
        """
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

        # Split mainly on commas; if no commas were provided, fall back to whitespace.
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
            # Allow a single line token, interpreted as a one-line range.
            if normalized.isdigit():
                n = int(normalized)
                refs.extend([n, n])
                continue
            return []
        return refs

    def parse_justification(self, justification):
        """Parse a justification into a rule token and referenced line numbers."""
        justification = justification.strip()
        if not justification:
            return "", []

        # ∨E needs range-aware parsing, so parse it first.
        disj_elim_refs = self._parse_disjunction_elimination_citations(justification)
        if disj_elim_refs is not None:
            return "∨E", disj_elim_refs

        rules = [
            "Reiter", "Reit", "R",
            "∧E", "&E", "^E",
            "∧I", "&I", "^I",
            "∨I", "|I",
            "∨E", "|E",
            "→E", "->E", "→I", "->I",
            "=E",
            "=I",
        ]

        for rule in rules:
            if justification.startswith(rule):
                remaining_text = justification[len(rule):].strip()
                line_numbers = []

                if remaining_text:
                    for part in remaining_text.split(','):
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
        """Validate a single proof line based on its justification."""
        line = self.get_line_by_number(line_number)
        if not line:
            return False, "Line not found"

        if not line.statement:
            return False, "Missing statement"

        if line.line_type == "subproof_start":
            # Subproof assumptions are accepted without a rule citation.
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
                line_number,
                referenced_lines[0],
                referenced_lines[1]
            )

        if rule in ["∧I", "&I", "^I"]:
            if len(referenced_lines) != 2:
                return False, "∧I requires exactly two referenced lines"
            return self.validate_conjunction_introduction(
                line_number,
                referenced_lines[0],
                referenced_lines[1]
            )

        if rule in ["∨I", "|I"]:
            if len(referenced_lines) != 1:
                return False, "∨I requires exactly one referenced line (e.g. ∨I1)"
            return self.validate_disjunction_introduction(
                line_number,
                referenced_lines[0],
            )

        if rule in ["∨E", "|E"]:
            if len(referenced_lines) < 5 or len(referenced_lines) % 2 == 0:
                return False, (
                    "∨E requires a disjunction line and at least two subproof ranges "
                    "(e.g. ∨E 1,2-3,4-5)"
                )
            disjunction_line_number = referenced_lines[0]
            subproof_ranges = [
                (referenced_lines[i], referenced_lines[i + 1])
                for i in range(1, len(referenced_lines), 2)
            ]
            return self.validate_disjunction_elimination(
                line_number,
                disjunction_line_number,
                subproof_ranges,
            )

        if rule in ["∧E", "&E", "^E"]:
            if len(referenced_lines) != 1:
                return False, "∧E requires exactly one referenced line"
            return self.validate_conjunction_elimination(
                line_number,
                referenced_lines[0]
            )

        if rule in ["R", "Reit", "Reiter"]:
            if len(referenced_lines) != 1:
                return False, "R requires exactly one referenced line (e.g. R1)"
            return self.validate_reiteration(
                line_number,
                referenced_lines[0],
            )

        if rule == "=E":
            if len(referenced_lines) != 2:
                return False, "=E requires exactly two cited lines (formula, then identity), e.g. =E1,2"
            return self.validate_equality_elimination(
                line_number,
                referenced_lines[0],
                referenced_lines[1],
            )

        if rule == "=I":
            if len(referenced_lines) != 0:
                return False, "=I does not cite any lines (use '=I' alone)"
            return self.validate_equality_introduction(line_number)

        return None, f"Rule '{line.justification}' is not yet implemented"

    @staticmethod
    def _strip_outer_grouping(statement: str) -> str:
        """Remove redundant outer parentheses / brackets that wrap the whole formula."""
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
        """True if formulas match up to surrounding parentheses/brackets on the whole."""
        return self._strip_outer_grouping(a) == self._strip_outer_grouping(b)

    def _split_top_level_binary(self, statement, operators):
        """Split a binary statement on a top-level operator, ignoring nested parentheses."""
        depth = 0

        for index, char in enumerate(statement):
            if char in "([{":
                depth += 1
            elif char in ")]}":
                depth = max(0, depth - 1)
            elif depth == 0 and char in operators:
                left = statement[:index].strip()
                right = statement[index + 1:].strip()
                if left and right:
                    return left, right

        return None, None

    def _split_top_level_binary_tokens(self, statement, tokens):
        """Split at depth 0 on the first matching token (try longer tokens first)."""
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
        """Split on -> or → at the outermost level; peel redundant outer ( ) / [ ] / {{ }} first."""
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
        """Split on ∧, &, or ^ at the outermost level; peel redundant outer ( ) / [ ] / {{ }} first."""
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
        """All conjuncts of a top-level ∧-chain (any associativity), as strings."""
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
        """Split on ∨ or | at the outermost level; peel redundant outer grouping first."""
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
        """Split on = at the outermost level; peel redundant outer ( ) / [ ] / {{ }} first."""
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

    _IDENT_TERM_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

    def _statement_is_only_atomic_identity(self, statement: str) -> bool:
        """True iff the whole statement is a single equality between two simple names (e.g. a=b)."""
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
        """Replace every free occurrence of constant name `old` with `new` in a parsed formula."""
        if isinstance(expr, tuple) and len(expr) == 2:
            pred, args = expr
            return (pred, [new if a == old else a for a in args])
        if not isinstance(expr, list) or not expr:
            return expr
        head = expr[0]
        if head in ("!", "¬"):
            return [head, self._substitute_term_in_parsed(expr[1], old, new)]
        if len(expr) == 3 and head in (
            "&",
            "∧",
            "|",
            "∨",
            "->",
            "→",
            "<->",
            "↔",
        ):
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
        """Structural equality of parse trees from PredicateParser."""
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
        """If `statement` is an atomic identity, return 't=u' with no spaces; else None."""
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
        """
        =E: first cite is a formula (predicate, connectives, or atomic identity t=u);
        second cite is atomic identity. Conclusion follows by uniform substitution of
        one side of the second identity for the other throughout the first (e.g. a=b
        and b=c yield a=c).
        """
        if not self._statement_is_only_atomic_identity(identity_stmt):
            return (
                False,
                "=E requires the second cited line to be an identity (e.g. a=b)",
            )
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

    def validate_equality_elimination(
        self, conclusion_line_number, formula_line_number, identity_line_number
    ):
        """=E: cite first the formula line, then the identity line (e.g. =E1,2)."""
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
            formula_line.statement,
            identity_line.statement,
            conclusion_line.statement,
        )

    def validate_implication_introduction(self, conclusion_line_number):
        """Validate →I rule: check if the conclusion follows from a subproof"""
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        if not conclusion_line:
            return False, "Conclusion line not found"
        
        # Check if the conclusion is an implication
        if not conclusion_line.statement or not self._statement_contains_implication_arrow(
            conclusion_line.statement
        ):
            return False, "Conclusion is not an implication"
        
        # Find the subproof that ends just before this line
        all_lines = self.get_all_lines()
        conclusion_index = None
        
        for i, line in enumerate(all_lines):
            if line.line_number == conclusion_line_number:
                conclusion_index = i
                break
        
        if conclusion_index is None or conclusion_index == 0:
            return False, "No subproof found before conclusion"
        
        # Look for a subproof that ends at the previous line
        previous_line = all_lines[conclusion_index - 1]
        subproof = self.get_subproof_for_line(previous_line.line_number)
        
        if not subproof:
            return False, "No subproof found ending at previous line"
        
        # Check if the subproof starts with the antecedent and ends with the consequent
        subproof_lines = self.get_lines_in_subproof(subproof)
        if not subproof_lines:
            return False, "Subproof has no lines"
        
        antecedent, consequent = self._split_top_level_implication(conclusion_line.statement)
        if antecedent is None or consequent is None:
            return False, "Invalid implication format"

        # Check if subproof starts with antecedent
        first_line = subproof_lines[0]
        if not self._statements_equivalent(first_line.statement, antecedent):
            return False, f"Subproof doesn't start with antecedent '{antecedent}'"
        
        # Check if subproof ends with consequent
        last_line = subproof_lines[-1]
        if not self._statements_equivalent(last_line.statement, consequent):
            return False, f"Subproof doesn't end with consequent '{consequent}'"
        
        return True, "→I rule correctly applied"
    
    def validate_implication_elimination(self, conclusion_line_number, premise1_line_number, premise2_line_number):
        """Validate →E rule: check if the conclusion follows from two premises"""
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
        if premise1_line.line_number >= conclusion_line.line_number:
            return False, "Premise 1 must come before the conclusion"
        if premise2_line.line_number >= conclusion_line.line_number:
            return False, "Premise 2 must come before the conclusion"
        if not self._line_is_available_here(premise1_line, conclusion_line):
            return False, "Premise 1 is not available here (subproof scope)"
        if not self._line_is_available_here(premise2_line, conclusion_line):
            return False, "Premise 2 is not available here (subproof scope)"
        
        # Check if premise1 is an implication A → B (or A -> B)
        if not self._statement_contains_implication_arrow(premise1_line.statement):
            return False, "Premise 1 is not an implication"
        
        antecedent, consequent = self._split_top_level_implication(premise1_line.statement)
        if antecedent is None or consequent is None:
            return False, "Invalid implication format in premise 1"

        # Check if premise2 is the antecedent
        if not self._statements_equivalent(premise2_line.statement, antecedent):
            return False, f"Premise 2 '{premise2_line.statement}' is not the antecedent '{antecedent}'"
        
        # Check if conclusion is the consequent
        if not self._statements_equivalent(conclusion_line.statement, consequent):
            return False, f"Conclusion '{conclusion_line.statement}' is not the consequent '{consequent}'"
        
        return True, "→E rule correctly applied"
    
    def validate_conjunction_introduction(self, conclusion_line_number, premise1_line_number, premise2_line_number):
        """Validate ∧I rule: check if the conclusion follows from two premises"""
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        
        if not all([conclusion_line, premise1_line, premise2_line]):
            return False, "One or more lines not found"
        
        # Check if conclusion is a conjunction A ∧ B
        stmt = conclusion_line.statement
        if "∧" not in stmt and "&" not in stmt and "^" not in stmt:
            return False, "Conclusion is not a conjunction"
        
        left_conjunct, right_conjunct = self._split_top_level_conjunction(stmt)
        if left_conjunct is None or right_conjunct is None:
            return False, "Invalid conjunction format in conclusion"

        # Check if premises are the conjuncts (order doesn't matter)
        premise1_statement = premise1_line.statement.strip()
        premise2_statement = premise2_line.statement.strip()
        
        if (
            self._statements_equivalent(premise1_statement, left_conjunct)
            and self._statements_equivalent(premise2_statement, right_conjunct)
        ) or (
            self._statements_equivalent(premise1_statement, right_conjunct)
            and self._statements_equivalent(premise2_statement, left_conjunct)
        ):
            return True, "∧I rule correctly applied"
        else:
            return False, f"Premises '{premise1_statement}' and '{premise2_statement}' don't match conjuncts '{left_conjunct}' and '{right_conjunct}'"

    def validate_conjunction_elimination(self, conclusion_line_number, premise_line_number):
        """Validate ∧E rule: check if the conclusion is one conjunct of a conjunction."""
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise_line = self.get_line_by_number(premise_line_number)

        if not all([conclusion_line, premise_line]):
            return False, "One or more lines not found"

        if premise_line.line_number >= conclusion_line.line_number:
            return False, "Referenced line must come before the conclusion"
        if not self._line_is_available_here(premise_line, conclusion_line):
            return False, "Referenced line is not available here (subproof scope)"
        if not self._line_is_available_here(premise_line, conclusion_line):
            return False, "Referenced line is not available here (subproof scope)"

        conjuncts = self._flatten_top_level_conjuncts(premise_line.statement)
        if conjuncts is None:
            return False, "Referenced line is not a conjunction"

        conclusion_statement = conclusion_line.statement.strip()
        for part in conjuncts:
            if self._statements_equivalent(conclusion_statement, part):
                return True, "∧E rule correctly applied"

        shown = ", ".join(f"'{p}'" for p in conjuncts)
        return False, (
            f"Conclusion '{conclusion_statement}' is not one of the conjuncts {shown}"
        )

    def validate_disjunction_introduction(self, conclusion_line_number, premise_line_number):
        """Validate ∨I: from A infer A∨B (or B∨A); cited line must match one disjunct."""
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        premise_line = self.get_line_by_number(premise_line_number)

        if not all([conclusion_line, premise_line]):
            return False, "One or more lines not found"

        if premise_line.line_number >= conclusion_line.line_number:
            return False, "Referenced line must come before the conclusion"

        stmt = conclusion_line.statement
        if "∨" not in stmt and "|" not in stmt:
            return False, "Conclusion is not a disjunction"

        left_disjunct, right_disjunct = self._split_top_level_disjunction(stmt)
        if left_disjunct is None or right_disjunct is None:
            return False, "Invalid disjunction format in conclusion"

        prem = premise_line.statement.strip()
        if self._statements_equivalent(prem, left_disjunct) or self._statements_equivalent(
            prem, right_disjunct
        ):
            return True, "∨I rule correctly applied"

        return False, (
            f"Premise '{prem}' is not the left or right disjunct of "
            f"'{stmt.strip()}'"
        )

    def _split_top_level_disjuncts(self, statement: str):
        """Flatten a top-level disjunction chain into disjunct statements."""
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
        """Find subproof whose start line number matches exactly."""
        line = self.get_line_by_number(start_line_number)
        if not line:
            return None
        if line.line_type == "subproof_start" and getattr(line, "subproof", None):
            return line.subproof
        return None

    def _subproof_bounds(self, subproof):
        """
        Return (start, end) line numbers for a subproof.

        Unlike get_subproof_range(), this computes end as the last line belonging to
        the subproof tree (including nested lines), which matches user-entered ranges
        like 2-3 where 2 is the assumption and 3 is the derived S.
        """
        if not subproof or not subproof.start_line:
            return None, None
        start = subproof.start_line.line_number
        lines = self.get_lines_in_subproof(subproof)
        if not lines:
            return start, start
        end = max(line.line_number for line in lines)
        return start, end

    def _validate_disjunction_elimination_core(
        self,
        conclusion_statement: str,
        disjunction_line,
        subproof_ranges,
        conclusion_line_number=None,
    ):
        """
        Core ∨E check shared by line and goal validation.

        Rule shape:
          disjunction_line: P1 ∨ ... ∨ Pn
          subproof i: starts with Pi and ends with S
          therefore: S
        """
        if not disjunction_line:
            return False, "Referenced disjunction line not found"

        disj_stmt = (disjunction_line.statement or "").strip()
        disjuncts = self._split_top_level_disjuncts(disj_stmt)
        if len(disjuncts) < 2:
            return False, "Referenced line is not a disjunction"

        if len(subproof_ranges) != len(disjuncts):
            return False, (
                f"∨E needs one subproof for each disjunct "
                f"(got {len(subproof_ranges)} ranges, need {len(disjuncts)})"
            )

        conc = (conclusion_statement or "").strip()
        if not conc:
            return False, "Missing conclusion statement"

        used_disjunct_indices = set()
        for start_line_number, end_line_number in subproof_ranges:
            subproof = self._subproof_by_start_line(start_line_number)
            if subproof is None:
                return (
                    False,
                    f"Line {start_line_number} is not a subproof start line",
                )

            actual_start, actual_end = self._subproof_bounds(subproof)
            if actual_start != start_line_number or actual_end != end_line_number:
                return (
                    False,
                    f"Cited range {start_line_number}-{end_line_number} does not match "
                    f"the subproof range {actual_start}-{actual_end}",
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
                    f"Subproof assumption '{assumption_stmt}' is not a remaining disjunct of "
                    f"'{disj_stmt}'",
                )
            used_disjunct_indices.add(matched_idx)

        return True, "∨E rule correctly applied"

    def validate_disjunction_elimination(
        self, conclusion_line_number, disjunction_line_number, subproof_ranges
    ):
        """Validate ∨E from a disjunction and one subproof per disjunct."""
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
        """Subproof that most tightly contains this line (hypothesis row counts as inside that subproof)."""
        if line.line_type == "subproof_start" and getattr(line, "subproof", None):
            return line.subproof
        return getattr(line, "parent_subproof", None)

    def _subproof_is_nested_within(self, inner, outer):
        """True if inner is the same subproof as outer or nested inside it."""
        cur = inner
        while cur is not None:
            if cur is outer:
                return True
            cur = cur.parent_subproof
        return False

    def _reiteration_scope_ok(self, source_line, conclusion_line):
        """
        Source is citable at conclusion if: source is on the outer proof (no enclosing
        subproof) or conclusion lies inside the same subproof tree as source.
        """
        ds = self._innermost_subproof_housing_line(source_line)
        dt = self._innermost_subproof_housing_line(conclusion_line)
        if ds is None:
            return True
        if dt is None:
            return False
        return self._subproof_is_nested_within(dt, ds)

    def _line_is_available_here(self, source_line, conclusion_line):
        """General scope check for citing a line at another proof line."""
        return self._reiteration_scope_ok(source_line, conclusion_line)

    def _line_is_available_on_goal(self, source_line):
        """Only outer-proof lines are available at the goal row."""
        return self._innermost_subproof_housing_line(source_line) is None

    def validate_reiteration(self, conclusion_line_number, source_line_number):
        """R / Reit: conclusion repeats an earlier available line."""
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        source_line = self.get_line_by_number(source_line_number)

        if not all([conclusion_line, source_line]):
            return False, "One or more lines not found"

        if source_line.line_number >= conclusion_line.line_number:
            return False, "Referenced line must come before this line"

        if not self._statements_equivalent(
            conclusion_line.statement, source_line.statement
        ):
            return False, (
                f"Sentence does not match line {source_line_number} "
                f"('{source_line.statement.strip()}')"
            )

        if not self._line_is_available_here(source_line, conclusion_line):
            return False, "That line is not available here (subproof scope)"

        return True, "R rule correctly applied"

    def validate_equality_introduction(self, conclusion_line_number):
        """=I (reflexivity): ⊢ t = t; no premises."""
        conclusion_line = self.get_line_by_number(conclusion_line_number)
        if not conclusion_line:
            return False, "Line not found"

        left, right = self._split_top_level_equality(conclusion_line.statement)
        if left is None or right is None:
            return False, "Conclusion is not an equality (use a single top-level '=')"

        if not self._statements_equivalent(left, right):
            return False, (
                f"=I requires the same term on both sides of '=' "
                f"(got '{left.strip()}' and '{right.strip()}')"
            )

        return True, "=I rule correctly applied"

    def validate_equality_introduction_for_goal(self, goal_statement: str):
        """=I on the goal row."""
        left, right = self._split_top_level_equality(goal_statement)
        if left is None or right is None:
            return False, "Goal is not an equality (use a single top-level '=')"

        if not self._statements_equivalent(left, right):
            return False, (
                f"=I requires the same term on both sides of '=' "
                f"(got '{left.strip()}' and '{right.strip()}')"
            )

        return True, "=I rule correctly applied"

    def validate_equality_elimination_for_goal(
        self, goal_statement: str, formula_line_number: int, identity_line_number: int
    ):
        """=E on the goal row: first cite formula, second cite identity."""
        formula_line = self.get_line_by_number(formula_line_number)
        identity_line = self.get_line_by_number(identity_line_number)
        if not all([formula_line, identity_line]):
            return False, "One or more referenced lines not found"
        if not self._line_is_available_on_goal(formula_line):
            return False, "First cited line is not available on the goal row (subproof scope)"
        if not self._line_is_available_on_goal(identity_line):
            return False, "Second cited line is not available on the goal row (subproof scope)"

        return self._check_equality_elimination_statements(
            formula_line.statement,
            identity_line.statement,
            goal_statement,
        )

    def validate_reiteration_for_goal(self, goal_statement, source_line_number):
        """Reiteration for the goal row (only from lines not confined to a subproof)."""
        source_line = self.get_line_by_number(source_line_number)
        if not source_line:
            return False, "Referenced line not found"

        if not self._statements_equivalent(goal_statement, source_line.statement):
            return False, (
                f"Goal does not match line {source_line_number} "
                f"('{source_line.statement.strip()}')"
            )

        if not self._line_is_available_on_goal(source_line):
            return False, "Cannot reiterate from inside a subproof to the goal"

        return True, "R rule correctly applied"

    def validate_goal_derivation(self, goal_statement: str, goal_justification: str):
        """Validate the goal row using the same rules as inferred lines (no line number ordering vs goal)."""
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
                return False, (
                    "∨E requires a disjunction line and at least two subproof ranges "
                    "(e.g. ∨E 1,2-3,4-5)."
                )
            disjunction_line_number = referenced_lines[0]
            subproof_ranges = [
                (referenced_lines[i], referenced_lines[i + 1])
                for i in range(1, len(referenced_lines), 2)
            ]
            return self.validate_disjunction_elimination_for_goal(
                goal_statement,
                disjunction_line_number,
                subproof_ranges,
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
            return self.validate_reiteration_for_goal(
                goal_statement, referenced_lines[0]
            )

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
        """∧E where the conclusion is the goal text (not a proof line)."""
        premise_line = self.get_line_by_number(premise_line_number)
        if not premise_line:
            return False, "Referenced line not found"
        if not self._line_is_available_on_goal(premise_line):
            return False, "Referenced line is not available on the goal row (subproof scope)"

        conjuncts = self._flatten_top_level_conjuncts(premise_line.statement)
        if conjuncts is None:
            return False, "Referenced line is not a conjunction"

        g = goal_statement.strip()
        for part in conjuncts:
            if self._statements_equivalent(g, part):
                return True, "∧E rule correctly applied"

        shown = ", ".join(f"'{p}'" for p in conjuncts)
        return False, (
            f"Goal '{g}' is not one of the conjuncts {shown}"
        )

    def validate_conjunction_introduction_for_goal(self, goal_statement, premise1_line_number, premise2_line_number):
        """∧I where the conclusion is the goal text."""
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([premise1_line, premise2_line]):
            return False, "One or more referenced lines not found"
        if not self._line_is_available_on_goal(premise1_line):
            return False, "First referenced line is not available on the goal row (subproof scope)"
        if not self._line_is_available_on_goal(premise2_line):
            return False, "Second referenced line is not available on the goal row (subproof scope)"

        g = goal_statement.strip()
        if "∧" not in g and "&" not in g and "^" not in g:
            return False, "Goal is not a conjunction"

        left_conjunct, right_conjunct = self._split_top_level_conjunction(g)
        if left_conjunct is None or right_conjunct is None:
            return False, "Invalid conjunction format in goal"

        p1 = premise1_line.statement.strip()
        p2 = premise2_line.statement.strip()
        if (
            self._statements_equivalent(p1, left_conjunct)
            and self._statements_equivalent(p2, right_conjunct)
        ) or (
            self._statements_equivalent(p1, right_conjunct)
            and self._statements_equivalent(p2, left_conjunct)
        ):
            return True, "∧I rule correctly applied"
        return False, (
            f"Referenced lines '{p1}' and '{p2}' do not match conjuncts "
            f"'{left_conjunct}' and '{right_conjunct}'"
        )

    def validate_disjunction_introduction_for_goal(self, goal_statement, premise_line_number):
        """∨I where the conclusion is the goal text."""
        premise_line = self.get_line_by_number(premise_line_number)
        if not premise_line:
            return False, "Referenced line not found"
        if not self._line_is_available_on_goal(premise_line):
            return False, "Referenced line is not available on the goal row (subproof scope)"

        g = (goal_statement or "").strip()
        if "∨" not in g and "|" not in g:
            return False, "Goal is not a disjunction"

        left_d, right_d = self._split_top_level_disjunction(g)
        if left_d is None or right_d is None:
            return False, "Invalid disjunction format in goal"

        prem = premise_line.statement.strip()
        if self._statements_equivalent(prem, left_d) or self._statements_equivalent(
            prem, right_d
        ):
            return True, "∨I rule correctly applied"

        return False, (
            f"Referenced line '{prem}' is not the left or right disjunct of '{g}'"
        )

    def validate_disjunction_elimination_for_goal(
        self, goal_statement, disjunction_line_number, subproof_ranges
    ):
        """∨E where the conclusion is the goal text."""
        disjunction_line = self.get_line_by_number(disjunction_line_number)
        if not disjunction_line:
            return False, "Referenced disjunction line not found"
        return self._validate_disjunction_elimination_core(
            goal_statement,
            disjunction_line,
            subproof_ranges,
            conclusion_line_number=None,
        )

    def validate_implication_elimination_for_goal(self, goal_statement, premise1_line_number, premise2_line_number):
        """→E where the conclusion is the goal text."""
        premise1_line = self.get_line_by_number(premise1_line_number)
        premise2_line = self.get_line_by_number(premise2_line_number)
        if not all([premise1_line, premise2_line]):
            return False, "One or more referenced lines not found"
        if not self._line_is_available_on_goal(premise1_line):
            return False, "First referenced line is not available on the goal row (subproof scope)"
        if not self._line_is_available_on_goal(premise2_line):
            return False, "Second referenced line is not available on the goal row (subproof scope)"

        p1_stmt = premise1_line.statement
        if not self._statement_contains_implication_arrow(p1_stmt):
            return False, "First referenced line is not an implication"
        antecedent, consequent = self._split_top_level_implication(p1_stmt)
        if antecedent is None or consequent is None:
            return False, "Invalid implication format in first reference"
        if not self._statements_equivalent(premise2_line.statement, antecedent):
            return False, f"Second reference is not the antecedent '{antecedent}'"
        if not self._statements_equivalent(goal_statement, consequent):
            return False, f"Goal is not the consequent '{consequent}'"
        return True, "→E rule correctly applied"

    def export_to_json(self):
        """Export the proof structure to JSON format"""
        proof_data = {
            "premises": [],
            "lines": [],
            "subproofs": []
        }
        
        # Export premises
        for premise in self.premises:
            proof_data["premises"].append({
                "line_number": premise.line_number,
                "statement": premise.statement,
                "justification": premise.justification,
                "line_type": premise.line_type
            })
        
        # Export inferred lines
        for line in self.lines:
            line_data = {
                "line_number": line.line_number,
                "statement": line.statement,
                "justification": line.justification,
                "line_type": line.line_type
            }
            
            # Add subproof info if this line starts a subproof
            if hasattr(line, 'subproof') and line.subproof:
                line_data["subproof"] = {
                    "depth": line.subproof.get_depth(),
                    "parent_subproof": line.subproof.parent_subproof.start_line.line_number if line.subproof.parent_subproof else None
                }
            
            proof_data["lines"].append(line_data)
        
        return proof_data
    
    def import_from_json(self, proof_data):
        """Import proof structure from JSON format"""
        # Clear existing data
        self.premises.clear()
        self.lines.clear()
        self.subproofs.clear()
        self.current_subproof = None
        self.next_line_number = 1
        
        # Import premises
        for premise_data in proof_data.get("premises", []):
            premise = ProofLine(
                premise_data["line_number"],
                premise_data["statement"],
                premise_data["justification"],
                premise_data["line_type"]
            )
            self.premises.append(premise)
            self.next_line_number = max(self.next_line_number, premise_data["line_number"] + 1)
        
        # Import inferred lines
        for line_data in proof_data.get("lines", []):
            line = ProofLine(
                line_data["line_number"],
                line_data["statement"],
                line_data["justification"],
                line_data["line_type"]
            )
            
            # Handle subproofs
            if "subproof" in line_data:
                subproof = Subproof(line)
                line.subproof = subproof
                self.subproofs.append(subproof)
            
            self.lines.append(line)
            self.next_line_number = max(self.next_line_number, line_data["line_number"] + 1) 