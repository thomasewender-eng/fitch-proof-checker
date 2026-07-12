"""
Proof model classes for Fitch-style natural deduction.

This module owns line/subproof organization and proof mutation.
Validation logic is delegated to `proof_validation.ProofValidator`.
"""


class ProofLine:
    """Represents a single line in a Fitch proof."""

    def __init__(
        self,
        line_number,
        statement,
        justification,
        line_type="inferred",
        fresh_constant=None,
    ):
        self.line_number = line_number
        self.statement = statement
        self.justification = justification
        self.line_type = line_type  # "premise", "inferred", "subproof_start"
        self.fresh_constant = fresh_constant  # subproof_start: optional arbitrary name (a-f, …) for ∀I
        self.parent_subproof = None  # Reference to containing subproof

    def __str__(self):
        return f"Line {self.line_number}: {self.statement} [{self.justification}]"

    def get_indentation_level(self):
        """Get the indentation level based on subproof nesting."""
        if self.line_type == "subproof_start":
            if hasattr(self, "subproof") and self.subproof:
                return self.subproof.get_depth() + 1
            return 1

        level = 0
        current = self.parent_subproof
        while current:
            level += 1
            current = current.parent_subproof
        return level


class Subproof:
    """Represents a subproof in a Fitch proof."""

    def __init__(self, start_line, parent_subproof=None):
        self.start_line = start_line
        self.lines = []
        self.parent_subproof = parent_subproof
        self.end_line = None

    def add_line(self, line):
        line.parent_subproof = self
        self.lines.append(line)

    def get_all_lines(self):
        all_lines = []
        for line in self.lines:
            all_lines.append(line)
            if hasattr(line, "subproof") and line.subproof:
                all_lines.extend(line.subproof.get_all_lines())
        return all_lines

    def get_depth(self):
        depth = 0
        current = self.parent_subproof
        while current:
            depth += 1
            current = current.parent_subproof
        return depth

    def find_line_by_number(self, line_number):
        if self.start_line and self.start_line.line_number == line_number:
            return self.start_line
        for line in self.lines:
            if line.line_number == line_number:
                return line
            if hasattr(line, "subproof") and line.subproof:
                found = line.subproof.find_line_by_number(line_number)
                if found:
                    return found
        return None


class Proof:
    """Main proof structure containing premises, subproofs, and lines."""

    def __init__(self):
        self.premises = []
        self.lines = []
        self.subproofs = []
        self.current_subproof = None
        self.next_line_number = 1

    def __getattr__(self, name):
        """
        Delegate validation API to ProofValidator so call sites can keep using
        proof.validate_* and proof.parse_justification during migration.
        """
        if name == "parse_justification" or name.startswith("validate_"):
            from .proof_validation import ProofValidator

            validator = ProofValidator(self)
            attr = getattr(validator, name, None)
            if attr is not None:
                return attr
        raise AttributeError(f"{type(self).__name__!s} has no attribute {name!r}")

    def add_premise(self, statement):
        line = ProofLine(self.next_line_number, statement, "premise", "premise")
        self.premises.append(line)
        self.next_line_number += 1
        return line

    def _attach_inferred_in_subproof(self, subproof, line, prev_line):
        """Place `line` in `subproof.lines` right after `prev_line` (subproof start or a line in the subproof)."""
        line.parent_subproof = subproof
        if prev_line is subproof.start_line:
            subproof.lines.insert(0, line)
        elif prev_line in subproof.lines:
            idx = subproof.lines.index(prev_line)
            subproof.lines.insert(idx + 1, line)
        else:
            subproof.lines.append(line)

    def add_line(
        self,
        statement,
        justification,
        insert_after=None,
        target_subproof="auto",
    ):
        line = ProofLine(self.next_line_number, statement, justification, "inferred")
        if insert_after is None:
            self.lines.append(line)
        else:
            insert_index = self._find_line_index(insert_after)
            if insert_index is not None:
                self.lines.insert(insert_index + 1, line)
            else:
                self.lines.append(line)

        prev = self.get_line_by_number(insert_after) if insert_after is not None else None
        resolved_subproof = None
        if target_subproof == "auto":
            if prev is not None:
                if prev.line_type == "subproof_start" and getattr(prev, "subproof", None):
                    resolved_subproof = prev.subproof
                elif prev.parent_subproof is not None:
                    resolved_subproof = prev.parent_subproof
        else:
            resolved_subproof = target_subproof

        if resolved_subproof is None:
            line.parent_subproof = None
        elif insert_after is None:
            line.parent_subproof = resolved_subproof
            resolved_subproof.lines.append(line)
        elif prev is None:
            line.parent_subproof = resolved_subproof
            resolved_subproof.lines.append(line)
        elif prev is resolved_subproof.start_line or prev in resolved_subproof.lines:
            self._attach_inferred_in_subproof(resolved_subproof, line, prev)
        else:
            line.parent_subproof = resolved_subproof
            resolved_subproof.lines.append(line)

        self.renumber_lines()
        return line

    def insert_inferred_after_flat_index(
        self,
        after_index: int,
        statement: str = "",
        justification: str = "",
        target_subproof=None,
    ):
        """Insert an inferred line at proof.lines[after_index + 1] using flat list position.

        Unlike add_line(insert_after=line_number), this uses the index in the flat
        proof.lines list so UI gap indices stay authoritative after renumbering.
        """
        if after_index < -1 or after_index > len(self.lines):
            raise IndexError(f"after_index {after_index} out of range for {len(self.lines)} lines")

        line = ProofLine(self.next_line_number, statement, justification, "inferred")
        insert_at = after_index + 1
        self.lines.insert(insert_at, line)

        above = self.lines[after_index] if after_index >= 0 else None
        if target_subproof == "auto":
            resolved_subproof = None
            if above is not None:
                if above.line_type == "subproof_start" and getattr(above, "subproof", None):
                    resolved_subproof = above.subproof
                elif above.parent_subproof is not None:
                    resolved_subproof = above.parent_subproof
        else:
            resolved_subproof = target_subproof

        if resolved_subproof is None:
            line.parent_subproof = None
        elif above is None:
            line.parent_subproof = resolved_subproof
            resolved_subproof.lines.append(line)
        elif above is resolved_subproof.start_line or above in resolved_subproof.lines:
            self._attach_inferred_in_subproof(resolved_subproof, line, above)
        else:
            line.parent_subproof = resolved_subproof
            resolved_subproof.lines.append(line)

        self.renumber_lines()
        return line

    def start_subproof(
        self,
        statement,
        justification,
        insert_after=None,
        fresh_constant=None,
        parent_subproof="auto",
    ):
        prev = self.get_line_by_number(insert_after) if insert_after is not None else None
        if parent_subproof == "auto":
            resolved_parent = None
            if prev is not None:
                if prev.line_type == "subproof_start" and getattr(prev, "subproof", None):
                    resolved_parent = prev.subproof
                elif prev.parent_subproof is not None:
                    resolved_parent = prev.parent_subproof
        else:
            resolved_parent = parent_subproof
        parent_start = (
            resolved_parent.start_line.line_number
            if resolved_parent and resolved_parent.start_line
            else None
        )
        print(
            f"[Subproof] start_subproof called "
            f"(parent_start={parent_start}, insert_after={insert_after})"
        )
        line = ProofLine(
            self.next_line_number,
            statement,
            justification,
            "subproof_start",
            fresh_constant=fresh_constant,
        )
        subproof = Subproof(line, resolved_parent)
        line.subproof = subproof
        line.parent_subproof = resolved_parent

        if insert_after is None:
            self.lines.append(line)
        else:
            insert_index = self._find_line_index(insert_after)
            if insert_index is not None:
                self.lines.insert(insert_index + 1, line)
            else:
                self.lines.append(line)

        if resolved_parent:
            resolved_parent.add_line(line)

        self.subproofs.append(subproof)
        self.current_subproof = None
        self.renumber_lines()
        print(
            f"[Subproof] opened subproof at line {line.line_number} "
            f"(parent_start={parent_start})"
        )
        return line, subproof

    def end_current_subproof(self):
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
        if not subproof:
            return
        start_ln = subproof.start_line.line_number if subproof.start_line else None
        print(f"[Subproof] delete_subproof start={start_ln}")

        subproof_lines = self.get_lines_in_subproof(subproof)
        if subproof.start_line:
            subproof_lines.append(subproof.start_line)

        for line in subproof_lines:
            if line in self.lines:
                self.lines.remove(line)
            if line in self.premises:
                self.premises.remove(line)
            if getattr(line, "parent_subproof", None) and line in line.parent_subproof.lines:
                line.parent_subproof.lines.remove(line)
            if line.line_type == "subproof_start" and getattr(line, "subproof", None):
                child_sp = line.subproof
                if child_sp in self.subproofs:
                    self.subproofs.remove(child_sp)

        if subproof in self.subproofs:
            self.subproofs.remove(subproof)

        if self.current_subproof == subproof:
            self.current_subproof = subproof.parent_subproof

        self.renumber_lines()
        print(
            f"[Subproof] delete_subproof completed start={start_ln}, "
            f"deleted_lines={len(subproof_lines)}"
        )
        return subproof_lines

    def _find_line_index(self, line_number):
        for i, line in enumerate(self.lines):
            if line.line_number == line_number:
                return i
        return None

    def get_line_by_number(self, line_number):
        for premise in self.premises:
            if premise.line_number == line_number:
                return premise

        for line in self.lines:
            if line.line_number == line_number:
                return line
            if hasattr(line, "subproof") and line.subproof:
                found = line.subproof.find_line_by_number(line_number)
                if found:
                    return found
        return None

    def get_subproof_containing_line(self, line_number):
        for subproof in self.subproofs:
            if subproof.find_line_by_number(line_number):
                return subproof
        return None

    def get_all_lines(self):
        all_lines = []
        all_lines.extend(self.premises)
        all_lines.extend(self.lines)
        return all_lines

    def renumber_lines(self):
        line_number = 1
        for premise in self.premises:
            premise.line_number = line_number
            line_number += 1
        for line in self.lines:
            line.line_number = line_number
            line_number += 1
        self.next_line_number = line_number

    def get_subproof_for_line(self, line_number):
        """Innermost subproof that contains the line (deepest nesting).

        Needed when a line sits inside nested subproofs: the first match in
        `subproofs` may be an outer ∀I shell whose `start_line` has no formula,
        while rules like →I must use the inner subproof whose assumption is the
        real antecedent.
        """
        matches = [
            sp
            for sp in self.subproofs
            if sp.find_line_by_number(line_number)
        ]
        if not matches:
            return None
        return max(matches, key=lambda sp: sp.get_depth())

    def get_lines_in_subproof(self, subproof):
        if not subproof:
            return []
        return subproof.get_all_lines()

    def get_subproof_range(self, subproof):
        if not subproof or not subproof.start_line:
            return None, None

        start_line = subproof.start_line.line_number
        end_line = None
        all_lines = self.get_all_lines()
        start_index = None

        for i, line in enumerate(all_lines):
            if line.line_number == start_line:
                start_index = i
                break

        if start_index is not None:
            for i in range(start_index + 1, len(all_lines)):
                line = all_lines[i]
                if (
                    line.get_indentation_level()
                    <= subproof.start_line.get_indentation_level()
                ):
                    end_line = all_lines[i - 1].line_number
                    break

            if end_line is None and all_lines:
                end_line = all_lines[-1].line_number

        return start_line, end_line

    def _parent_subproof_start_line_number(self, line):
        """Line number of the innermost subproof header that owns this line in `parent_subproof`."""
        ps = getattr(line, "parent_subproof", None)
        if not ps or not ps.start_line:
            return None
        return ps.start_line.line_number

    def _rebuild_subproof_child_lists(self):
        """Fill each `Subproof.lines` from `ProofLine.parent_subproof` (flat `self.lines` order)."""
        for sp in self.subproofs:
            sp.lines = []
        for line in self.lines:
            p = line.parent_subproof
            if p is None or p.start_line is line:
                continue
            p.lines.append(line)

    def _sync_next_line_number_after_import(self):
        m = 0
        for p in self.premises:
            m = max(m, p.line_number)
        for line in self.lines:
            m = max(m, line.line_number)
        self.next_line_number = m + 1 if m else 1

    def export_to_json(self):
        proof_data = {
            "format_version": 2,
            "premises": [],
            "lines": [],
        }

        for premise in self.premises:
            pd = {
                "line_number": premise.line_number,
                "statement": premise.statement or "",
                "justification": premise.justification or "",
                "line_type": premise.line_type,
            }
            if getattr(premise, "fresh_constant", None):
                pd["fresh_constant"] = premise.fresh_constant
            proof_data["premises"].append(pd)

        for line in self.lines:
            line_data = {
                "line_number": line.line_number,
                "statement": line.statement or "",
                "justification": line.justification or "",
                "line_type": line.line_type,
                "parent_subproof_start_line": self._parent_subproof_start_line_number(line),
            }
            if getattr(line, "fresh_constant", None):
                line_data["fresh_constant"] = line.fresh_constant
            if hasattr(line, "subproof") and line.subproof:
                line_data["subproof"] = {
                    "depth": line.subproof.get_depth(),
                    "parent_subproof": (
                        line.subproof.parent_subproof.start_line.line_number
                        if line.subproof.parent_subproof
                        and line.subproof.parent_subproof.start_line
                        else None
                    ),
                }
            proof_data["lines"].append(line_data)

        return proof_data

    def import_from_json(self, proof_data):
        self.premises.clear()
        self.lines.clear()
        self.subproofs.clear()
        self.current_subproof = None
        self.next_line_number = 1

        next_auto = 1
        for premise_data in proof_data.get("premises", []):
            ln = premise_data.get("line_number", next_auto)
            premise = ProofLine(
                ln,
                premise_data.get("statement", ""),
                premise_data.get("justification", "premise"),
                premise_data.get("line_type", "premise"),
                fresh_constant=premise_data.get("fresh_constant"),
            )
            self.premises.append(premise)
            next_auto = max(next_auto, ln + 1)

        created_pairs = []
        for line_data in proof_data.get("lines", []):
            ln = line_data.get("line_number")
            if ln is None:
                ln = next_auto
                next_auto += 1
            else:
                next_auto = max(next_auto, ln + 1)
            line = ProofLine(
                ln,
                line_data.get("statement", ""),
                line_data.get("justification", ""),
                line_data.get("line_type", "inferred"),
                fresh_constant=line_data.get("fresh_constant"),
            )
            if line_data.get("subproof") and line.line_type == "subproof_start":
                subproof = Subproof(line, parent_subproof=None)
                line.subproof = subproof
                self.subproofs.append(subproof)
            self.lines.append(line)
            created_pairs.append((line, line_data))

        by_num = {}
        for p in self.premises:
            by_num[p.line_number] = p
        for line in self.lines:
            by_num[line.line_number] = line

        for line, line_data in created_pairs:
            if getattr(line, "subproof", None):
                sp = line.subproof
                meta = line_data.get("subproof") or {}
                parent_ln = meta.get("parent_subproof")
                if parent_ln is not None:
                    parent_line = by_num.get(parent_ln)
                    if parent_line and getattr(parent_line, "subproof", None):
                        sp.parent_subproof = parent_line.subproof
                    else:
                        sp.parent_subproof = None
                else:
                    sp.parent_subproof = None

        for line, line_data in created_pairs:
            psl = line_data.get("parent_subproof_start_line")
            if psl is not None:
                parent_header = by_num.get(psl)
                if parent_header and getattr(parent_header, "subproof", None):
                    line.parent_subproof = parent_header.subproof
                else:
                    line.parent_subproof = None
            else:
                line.parent_subproof = None

        self._rebuild_subproof_child_lists()
        self._sync_next_line_number_after_import()
