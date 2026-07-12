"""End-to-end regression tests over the tracked exercise .proof files.

Every git-tracked *.proof file is validated through
fitch_core.api.check_proof_dict, and the full result (per-line states and
messages plus the goal verdict) must equal the snapshot stored in
proof_fixture_expectations.json. This pins the checker's observable
behavior: files that validate fully must stay fully valid, and the
*_bug.proof files must keep reporting exactly the recorded errors.

After an intentional behavior change, regenerate the snapshot with

    python test_proof_fixtures.py --update

and review the diff before committing.

To add a fixture: `git add -f NEW.proof` (.gitignore excludes *.proof by
default; fixtures are tracked explicitly), then regenerate the snapshot.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from fitch_core.api import check_proof_dict

REPO_ROOT = Path(__file__).resolve().parent
EXPECTATIONS_PATH = REPO_ROOT / "proof_fixture_expectations.json"


def tracked_proof_files():
    output = subprocess.run(
        ["git", "ls-files", "*.proof"],
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return sorted(line for line in output.splitlines() if line)


def load_expectations():
    with open(EXPECTATIONS_PATH, encoding="utf-8") as f:
        return json.load(f)


def compute_result(proof_file):
    with open(REPO_ROOT / proof_file, encoding="utf-8") as f:
        return check_proof_dict(json.load(f))


def test_every_tracked_proof_file_has_a_snapshot():
    assert tracked_proof_files() == sorted(load_expectations()), (
        "Tracked .proof files and proof_fixture_expectations.json entries "
        "differ; run `python test_proof_fixtures.py --update` and review the diff."
    )


@pytest.mark.parametrize("proof_file", tracked_proof_files())
def test_proof_file_matches_snapshot(proof_file):
    expected = load_expectations().get(proof_file)
    assert expected is not None, f"no snapshot for {proof_file}; see module docstring"
    assert compute_result(proof_file) == expected, (
        f"validation results for {proof_file} changed; if intentional, run "
        "`python test_proof_fixtures.py --update` and review the diff."
    )


def _update_snapshot():
    snapshot = {path: compute_result(path) for path in tracked_proof_files()}
    with open(EXPECTATIONS_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(f"wrote {EXPECTATIONS_PATH.name} for {len(snapshot)} proof file(s)")


if __name__ == "__main__":
    if sys.argv[1:] == ["--update"]:
        _update_snapshot()
    else:
        print(__doc__)
        sys.exit(2)
