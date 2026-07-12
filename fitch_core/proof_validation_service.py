"""
Proof validation service for the Fitch Proof Checker.

This module contains UI-agnostic validation orchestration so the main window
does not need to know how validation states are derived.
"""

from dataclasses import dataclass
from typing import Dict

from .proof_model import Proof, ProofLine
from .validation_states import ERROR_STATE, INVALID_STATE, VALID_STATE


@dataclass(frozen=True)
class ValidationFeedback:
    state: str
    message: str = ""


@dataclass(frozen=True)
class ProofValidationSummary:
    line_results: Dict[int, ValidationFeedback]
    goal_result: ValidationFeedback


class ProofValidationService:
    """Translate proof validation outcomes into UI-friendly states."""

    def validate_line(self, proof: Proof, line: ProofLine) -> ValidationFeedback:
        if line.line_type == "subproof_start":
            return ValidationFeedback(VALID_STATE, "Assumption line")

        if not line.statement:
            return ValidationFeedback(ERROR_STATE, "Missing statement")

        if not line.justification:
            return ValidationFeedback(ERROR_STATE, "Missing justification")

        is_valid, message = proof.validate_line(line.line_number)
        if is_valid is None:
            return ValidationFeedback(INVALID_STATE, message)
        if is_valid:
            return ValidationFeedback(VALID_STATE, message)
        return ValidationFeedback(INVALID_STATE, message)

    def validate_goal(
        self,
        proof: Proof,
        goal_statement: str,
        line_results: Dict[int, ValidationFeedback] | None = None,
    ) -> ValidationFeedback:
        if not goal_statement.strip():
            return ValidationFeedback(ERROR_STATE, "Enter a goal sentence.")

        results = line_results or {
            line.line_number: self.validate_line(proof, line) for line in proof.lines
        }
        invalid_line_numbers = sorted(
            ln
            for ln, feedback in results.items()
            if feedback.state in (ERROR_STATE, INVALID_STATE)
        )
        if invalid_line_numbers:
            first = invalid_line_numbers[0]
            return ValidationFeedback(
                INVALID_STATE,
                f"Fix invalid inferred rules first (starting at line {first}).",
            )

        for line in proof.lines:
            if line.line_type != "inferred":
                continue
            if getattr(line, "parent_subproof", None) is not None:
                continue
            is_goal_line, _ = proof.validate_reiteration_for_goal(
                goal_statement, line.line_number
            )
            if is_goal_line:
                return ValidationFeedback(
                    VALID_STATE, f"Goal reached at top proof level (line {line.line_number})."
                )
        return ValidationFeedback(
            INVALID_STATE,
            "Goal not reached on the top proof level of inferred sentences.",
        )

    def validate_proof(
        self,
        proof: Proof,
        goal_statement: str = "",
    ) -> ProofValidationSummary:
        line_results = {
            line.line_number: self.validate_line(proof, line)
            for line in proof.lines
        }
        goal_result = self.validate_goal(proof, goal_statement, line_results)
        return ProofValidationSummary(line_results=line_results, goal_result=goal_result)
