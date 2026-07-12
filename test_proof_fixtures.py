"""End-to-end regression tests over the local exercise .proof files.

.proof files are deliberately not tracked in git (they contain exercise
solutions), so only their expected validation results are committed:
each entry in proof_fixture_expectations.json names a .proof file and
pins the full result of fitch_core.api.check_proof_dict for it (per-line
states and messages plus the goal verdict). Files that validate fully
must stay fully valid, and files with known-bad lines must keep
reporting exactly the recorded errors.

Fixture files missing from the working directory are skipped, so on a
fresh checkout (e.g. CI) these tests only run for whatever .proof files
are present locally.

After an intentional behavior change, refresh the snapshot with

    python test_proof_fixtures.py --update

and review the diff before committing. To add a fixture:

    python test_proof_fixtures.py --update NEW.proof [...]
"""

import json
import sys
from pathlib import Path

import pytest

from fitch_core.api import check_proof_dict

REPO_ROOT = Path(__file__).resolve().parent
EXPECTATIONS_PATH = REPO_ROOT / "proof_fixture_expectations.json"


def load_expectations():
    with open(EXPECTATIONS_PATH, encoding="utf-8") as f:
        return json.load(f)


def compute_result(proof_file):
    with open(REPO_ROOT / proof_file, encoding="utf-8") as f:
        return check_proof_dict(json.load(f))


@pytest.mark.parametrize("proof_file", sorted(load_expectations()))
def test_proof_file_matches_snapshot(proof_file):
    if not (REPO_ROOT / proof_file).exists():
        pytest.skip(f"{proof_file} not present locally (.proof files are untracked)")
    assert compute_result(proof_file) == load_expectations()[proof_file], (
        f"validation results for {proof_file} changed; if intentional, run "
        "`python test_proof_fixtures.py --update` and review the diff."
    )


def _update_snapshot(extra_files):
    snapshot = load_expectations() if EXPECTATIONS_PATH.exists() else {}
    refreshed, missing = [], []
    for name in sorted(set(snapshot) | set(extra_files)):
        if (REPO_ROOT / name).exists():
            snapshot[name] = compute_result(name)
            refreshed.append(name)
        else:
            missing.append(name)
    with open(EXPECTATIONS_PATH, "w", encoding="utf-8", newline="\n") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")
    print(f"wrote {EXPECTATIONS_PATH.name}: refreshed {len(refreshed)} entr(y/ies)")
    for name in missing:
        print(f"  kept stale entry (file not present locally): {name}")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--update"]:
        _update_snapshot(sys.argv[2:])
    else:
        print(__doc__)
        sys.exit(2)
