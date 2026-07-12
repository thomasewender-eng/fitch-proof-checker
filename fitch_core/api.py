"""
JSON entry point for frontends (web UI via Pyodide, CLI, grading scripts).

Input is the `.proof` file format (format_version 2) as produced by
`Proof.export_to_json` / the desktop app. Output maps every inferred
line to a validation state + message, plus the goal verdict:

    {
      "lines": {"4": {"state": "valid", "message": "..."}, ...},
      "goal": {"state": "invalid", "message": "..."}
    }

States are the shared names from `validation_states`:
"valid" | "invalid" | "error" (and "pending" reserved for UIs).
"""

import json
from typing import Any, Dict

from .proof_model import Proof
from .proof_validation_service import ProofValidationService


def check_proof_dict(proof_data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate a proof given as a parsed `.proof` (format_version 2) dict."""
    proof = Proof()
    proof.import_from_json(proof_data)

    goal_statement = ""
    goal = proof_data.get("goal")
    if isinstance(goal, dict):
        goal_statement = goal.get("statement", "") or ""

    summary = ProofValidationService().validate_proof(proof, goal_statement)
    return {
        "lines": {
            str(line_number): {"state": feedback.state, "message": feedback.message}
            for line_number, feedback in summary.line_results.items()
        },
        "goal": {
            "state": summary.goal_result.state,
            "message": summary.goal_result.message,
        },
    }


def check_proof(proof_json: str) -> str:
    """Validate a proof given as a `.proof` JSON string; returns a JSON string.

    String-in/string-out so it can be called directly across the
    Pyodide/JavaScript boundary without proxy objects.
    """
    return json.dumps(check_proof_dict(json.loads(proof_json)), ensure_ascii=False)
