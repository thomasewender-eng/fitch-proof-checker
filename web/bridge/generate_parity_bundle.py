"""Generate the input bundle for the browser parity test (WEB_PLAN Phase 1).

Reads every .proof file in the repo root and proofs/, computes the CPython
validation results via fitch_core, and writes web/bridge/parity_bundle.json.
The bridge test page (index.html) replays the same proofs through Pyodide
and compares against these results.

The bundle embeds the proof content, so it must stay untracked, like the
.proof files themselves (.gitignore covers it).

Usage: python web/bridge/generate_parity_bundle.py
"""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT))

from fitch_core.api import check_proof_dict  # noqa: E402

BUNDLE_PATH = Path(__file__).resolve().parent / "parity_bundle.json"


def main() -> int:
    proofs, skipped = {}, {}
    files = sorted(
        list(REPO_ROOT.glob("*.proof")) + list((REPO_ROOT / "proofs").glob("*.proof"))
    )
    for path in files:
        name = path.relative_to(REPO_ROOT).as_posix()
        try:
            proof = json.loads(path.read_text(encoding="utf-8"))
            proofs[name] = {"proof": proof, "expected": check_proof_dict(proof)}
        except Exception as exc:  # a broken local file must not kill the bundle
            skipped[name] = f"{type(exc).__name__}: {exc}"
    BUNDLE_PATH.write_text(
        json.dumps({"proofs": proofs, "skipped": skipped}, ensure_ascii=False, indent=1)
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {BUNDLE_PATH.name}: {len(proofs)} proofs, {len(skipped)} skipped")
    for name, reason in skipped.items():
        print(f"  skipped {name}: {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
