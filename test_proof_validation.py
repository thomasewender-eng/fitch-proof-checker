"""Tests for proof_validation.ProofValidator justification parsing."""

import json
from pathlib import Path

import pytest

from fitch_core.proof_model import Proof
from fitch_core.proof_validation import ProofValidator


def test_parse_existential_elim_accepts_space_before_e():
    validator = ProofValidator(Proof())
    rule, refs = validator.parse_justification("∃ E 3, 4-10")
    assert rule == "∃E"
    assert refs == [3, 4, 10]


def test_existential_elim_proof_with_spaced_rule_name():
    # End-to-end check of the same spaced-rule-name path against a real
    # exercise file. .proof files are untracked (see test_proof_fixtures),
    # so skip when it isn't present locally; the parse-level test above
    # still covers the fix in CI.
    bug_proof = Path(__file__).with_name("existential_elim_bug.proof")
    if not bug_proof.exists():
        pytest.skip("existential_elim_bug.proof not present locally (.proof files are untracked)")
    proof = Proof()
    proof.import_from_json(json.loads(bug_proof.read_text(encoding="utf-8")))
    ok, _ = ProofValidator(proof).validate_line(11)
    assert ok is True
