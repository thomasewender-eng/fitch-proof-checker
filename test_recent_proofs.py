"""Recent proofs MRU list."""

import json
import tempfile
from pathlib import Path
from unittest import mock

from recent_proofs import RecentProofsHistory


def test_add_moves_to_front_and_dedupes():
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "recent_proofs.json"
        with mock.patch("recent_proofs._history_store_path", return_value=store):
            hist = RecentProofsHistory(max_entries=5)
            hist.add(r"C:\proofs\a.proof")
            hist.add(r"C:\proofs\b.proof")
            hist.add(r"C:\proofs\a.proof")
            assert hist.list_recent() == [
                str(Path(r"C:\proofs\a.proof")),
                str(Path(r"C:\proofs\b.proof")),
            ]


def test_max_entries_trimmed():
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "recent_proofs.json"
        p1 = str(Path(tmp) / "p1.proof")
        p2 = str(Path(tmp) / "p2.proof")
        p3 = str(Path(tmp) / "p3.proof")
        with mock.patch("recent_proofs._history_store_path", return_value=store):
            hist = RecentProofsHistory(max_entries=2)
            hist.add(p1)
            hist.add(p2)
            hist.add(p3)
            assert hist.list_recent() == [p3, p2]


def test_persists_to_disk():
    with tempfile.TemporaryDirectory() as tmp:
        store = Path(tmp) / "recent_proofs.json"
        saved = str(Path(tmp) / "saved.proof")
        with mock.patch("recent_proofs._history_store_path", return_value=store):
            RecentProofsHistory(max_entries=5).add(saved)
            hist2 = RecentProofsHistory(max_entries=5)
            assert hist2.list_recent() == [saved]
        data = json.loads(store.read_text(encoding="utf-8"))
        assert data["entries"][0]["path"] == saved
