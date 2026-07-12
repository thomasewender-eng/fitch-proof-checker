"""Tests for proof_validation_service (goal check and line validation)."""

from fitch_core.proof_model import Proof
from fitch_core.proof_validation_service import ProofValidationService
from fitch_core.validation_states import ERROR_STATE, VALID_STATE


def test_blank_subproof_start_does_not_block_goal():
    """Blank ∀I headers must not produce ERROR line_results that abort goal checking."""
    proof = Proof()
    proof.add_premise("P")
    proof.start_subproof("", "", fresh_constant="a")
    proof.add_line("P", "R1", target_subproof=None)
    goal = "P"
    service = ProofValidationService()
    summary = service.validate_proof(proof, goal)
    for ln, fb in summary.line_results.items():
        line = proof.get_line_by_number(ln)
        if line and line.line_type == "subproof_start":
            assert fb.state == VALID_STATE, f"line {ln}: {fb.message}"
    assert summary.goal_result.state == VALID_STATE, summary.goal_result.message


def test_subproof_start_validated_before_empty_statement_check():
    proof = Proof()
    line, _ = proof.start_subproof("", "", fresh_constant="a")
    assert line.line_type == "subproof_start"
    assert not (line.statement or "").strip()
    fb = ProofValidationService().validate_line(proof, line)
    assert fb.state == VALID_STATE
    assert fb.state != ERROR_STATE


def test_inferred_line_still_requires_statement():
    proof = Proof()
    line = proof.add_line("", "∀E1")
    fb = ProofValidationService().validate_line(proof, line)
    assert fb.state == ERROR_STATE


if __name__ == "__main__":
    test_subproof_start_validated_before_empty_statement_check()
    test_inferred_line_still_requires_statement()
    test_blank_subproof_start_does_not_block_goal()
    print("All tests passed.")
