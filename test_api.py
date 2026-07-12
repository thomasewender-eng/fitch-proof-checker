"""Tests for fitch_core.api — the JSON entry point used by web/CLI frontends."""

import json

from fitch_core.api import check_proof, check_proof_dict
from fitch_core.validation_states import ERROR_STATE, INVALID_STATE, VALID_STATE


def _modus_ponens_proof(conclusion="Q", justification="→E1,2"):
    return {
        "format_version": 2,
        "premises": [
            {"line_number": 1, "statement": "P → Q", "justification": "premise", "line_type": "premise"},
            {"line_number": 2, "statement": "P", "justification": "premise", "line_type": "premise"},
        ],
        "lines": [
            {
                "line_number": 3,
                "statement": conclusion,
                "justification": justification,
                "line_type": "inferred",
                "parent_subproof_start_line": None,
            },
        ],
        "goal": {"statement": conclusion},
    }


def test_valid_proof_reports_valid_lines_and_goal():
    result = check_proof_dict(_modus_ponens_proof())
    assert result["lines"]["3"]["state"] == VALID_STATE
    assert result["goal"]["state"] == VALID_STATE


def test_wrong_conclusion_reports_invalid_line_and_goal():
    result = check_proof_dict(_modus_ponens_proof(conclusion="R"))
    assert result["lines"]["3"]["state"] == INVALID_STATE
    assert result["lines"]["3"]["message"]
    assert result["goal"]["state"] == INVALID_STATE


def test_missing_justification_reports_error_state():
    result = check_proof_dict(_modus_ponens_proof(justification=""))
    assert result["lines"]["3"]["state"] == ERROR_STATE


def test_missing_goal_reports_error_state():
    proof_data = _modus_ponens_proof()
    del proof_data["goal"]
    result = check_proof_dict(proof_data)
    assert result["goal"]["state"] == ERROR_STATE


def test_string_roundtrip_matches_dict_api():
    proof_data = _modus_ponens_proof()
    from_string = json.loads(check_proof(json.dumps(proof_data, ensure_ascii=False)))
    assert from_string == check_proof_dict(proof_data)
