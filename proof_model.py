"""
Proof model classes for Fitch-style natural deduction.

This module owns line/subproof organization and proof mutation.
Validation logic is delegated to `proof_validation.ProofValidator`.
"""


class ProofLine:
    """Represents a single line in a Fitch proof."""

    def __init__(self, line_number, statement, justification, line_type="inferred"):
        self.line_number = line_number
        self.statement = statement
        self.justification = justification
        self.line_type = line_type  # "premise", "inferred", "subproof_start"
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
            from proof_validation import ProofValidator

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

    def add_line(self, statement, justification, insert_after=None):
        line = ProofLine(self.next_line_number, statement, justification, "inferred")
        if insert_after is None:
            self.lines.append(line)
        else:
            insert_index = self._find_line_index(insert_after)
            if insert_index is not None:
                self.lines.insert(insert_index + 1, line)
            else:
                self.lines.append(line)

        if self.current_subproof:
            self.current_subproof.add_line(line)
        self.renumber_lines()
        return line

    def start_subproof(self, statement, justification, insert_after=None):
        parent_start = (
            self.current_subproof.start_line.line_number
            if self.current_subproof and self.current_subproof.start_line
            else None
        )
        print(
            f"[Subproof] start_subproof called "
            f"(parent_start={parent_start}, insert_after={insert_after})"
        )
        line = ProofLine(self.next_line_number, statement, justification, "subproof_start")
        subproof = Subproof(line, self.current_subproof)
        line.subproof = subproof
        line.parent_subproof = self.current_subproof

        if insert_after is None:
            self.lines.append(line)
        else:
            insert_index = self._find_line_index(insert_after)
            if insert_index is not None:
                self.lines.insert(insert_index + 1, line)
            else:
                self.lines.append(line)

        if self.current_subproof:
            self.current_subproof.add_line(line)

        self.subproofs.append(subproof)
        self.current_subproof = subproof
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
        for subproof in self.subproofs:
            if subproof.find_line_by_number(line_number):
                return subproof
        return None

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

    def export_to_json(self):
        proof_data = {
            "premises": [],
            "lines": [],
            "subproofs": [],
        }

        for premise in self.premises:
            proof_data["premises"].append(
                {
                    "line_number": premise.line_number,
                    "statement": premise.statement,
                    "justification": premise.justification,
                    "line_type": premise.line_type,
                }
            )

        for line in self.lines:
            line_data = {
                "line_number": line.line_number,
                "statement": line.statement,
                "justification": line.justification,
                "line_type": line.line_type,
            }
            if hasattr(line, "subproof") and line.subproof:
                line_data["subproof"] = {
                    "depth": line.subproof.get_depth(),
                    "parent_subproof": (
                        line.subproof.parent_subproof.start_line.line_number
                        if line.subproof.parent_subproof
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

        for premise_data in proof_data.get("premises", []):
            premise = ProofLine(
                premise_data["line_number"],
                premise_data["statement"],
                premise_data["justification"],
                premise_data["line_type"],
            )
            self.premises.append(premise)
            self.next_line_number = max(
                self.next_line_number, premise_data["line_number"] + 1
            )

        for line_data in proof_data.get("lines", []):
            line = ProofLine(
                line_data["line_number"],
                line_data["statement"],
                line_data["justification"],
                line_data["line_type"],
            )
            if "subproof" in line_data:
                subproof = Subproof(line)
                line.subproof = subproof
                self.subproofs.append(subproof)
            self.lines.append(line)
            self.next_line_number = max(
                self.next_line_number, line_data["line_number"] + 1
            )
