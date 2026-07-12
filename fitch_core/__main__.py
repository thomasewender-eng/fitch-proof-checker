"""Command-line proof checking: python -m fitch_core check FILE.proof [...]

Prints per-line results and the goal verdict; exit code 0 iff every
checked file reaches its goal with no invalid lines. Useful for grading
scripts and CI regression checks over the exercise .proof files.
"""

import json
import sys

from .api import check_proof_dict
from .validation_states import VALID_STATE

# Proof lines contain logic symbols (∀, →, …); Windows consoles often
# default to a legacy codepage that cannot encode them.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def _check_file(path: str) -> bool:
    with open(path, "r", encoding="utf-8") as f:
        proof_data = json.load(f)
    result = check_proof_dict(proof_data)

    ok = True
    for line_number in sorted(result["lines"], key=int):
        feedback = result["lines"][line_number]
        if feedback["state"] != VALID_STATE:
            ok = False
        print(f"  line {line_number}: {feedback['state']}"
              + (f" — {feedback['message']}" if feedback["message"] else ""))
    goal = result["goal"]
    if goal["state"] != VALID_STATE:
        ok = False
    print(f"  goal: {goal['state']}" + (f" — {goal['message']}" if goal["message"] else ""))
    return ok


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "check":
        print(__doc__)
        return 2
    all_ok = True
    for path in argv[1:]:
        print(path)
        if not _check_file(path):
            all_ok = False
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
