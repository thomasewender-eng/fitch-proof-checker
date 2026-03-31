"""
Proof validation service for the Fitch Proof Checker.

This module contains UI-agnostic validation orchestration so the main window
does not need to know how validation states are derived.
"""

from dataclasses import dataclass
from typing import Dict

from proof_structure import Proof, ProofLine
from validation_states import ERROR_STATE, INVALID_STATE, VALID_STATE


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
        if not line.statement:
            return ValidationFeedback(ERROR_STATE, "Missing statement")

        if line.line_type == "subproof_start":
            return ValidationFeedback(VALID_STATE, "Assumption line")

        if not line.justification:
            return ValidationFeedback(ERROR_STATE, "Missing justification")

        is_valid, message = proof.validate_line(line.line_number)
        if is_valid is None:
            return ValidationFeedback(INVALID_STATE, message)
        if is_valid:
            return ValidationFeedback(VALID_STATE, message)
        return ValidationFeedback(INVALID_STATE, message)

    def validate_goal(
        self, proof: Proof, goal_statement: str, goal_justification: str
    ) -> ValidationFeedback:
        if not goal_statement.strip():
            return ValidationFeedback(ERROR_STATE, "Enter a goal sentence.")

        if not goal_justification.strip():
            return ValidationFeedback(ERROR_STATE, "Enter a rule for the goal.")

        is_valid, message = proof.validate_goal_derivation(
            goal_statement, goal_justification
        )
        if is_valid:
            return ValidationFeedback(VALID_STATE, message)
        return ValidationFeedback(INVALID_STATE, message)

    def validate_proof(
        self,
        proof: Proof,
        goal_statement: str = "",
        goal_justification: str = "",
    ) -> ProofValidationSummary:
        line_results = {
            line.line_number: self.validate_line(proof, line)
            for line in proof.lines
        }
        goal_result = self.validate_goal(proof, goal_statement, goal_justification)
        return ProofValidationSummary(line_results=line_results, goal_result=goal_result)
