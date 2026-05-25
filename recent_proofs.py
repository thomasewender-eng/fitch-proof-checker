"""
Persist and manage recently opened proof files.
"""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import config


def _history_store_path() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home())) / "FitchProofChecker"
    else:
        base = Path.home() / ".config" / "fitch-proof-checker"
    base.mkdir(parents=True, exist_ok=True)
    return base / config.RECENT_PROOFS_STORE_FILENAME


class RecentProofsHistory:
    """MRU list of proof file paths, stored as JSON under the user config directory."""

    def __init__(self, max_entries: int | None = None):
        self.max_entries = max_entries or config.MAX_RECENT_PROOFS
        self._paths: List[str] = []
        self._load()

    def _load(self) -> None:
        store = _history_store_path()
        if not store.is_file():
            self._paths = []
            return
        try:
            with open(store, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            self._paths = []
            return
        raw = data.get("entries", []) if isinstance(data, dict) else []
        paths: List[str] = []
        for item in raw:
            if isinstance(item, str):
                paths.append(os.path.normpath(item))
            elif isinstance(item, dict) and item.get("path"):
                paths.append(os.path.normpath(str(item["path"])))
        self._paths = paths[: self.max_entries]

    def _save(self) -> None:
        store = _history_store_path()
        payload = {
            "entries": [
                {
                    "path": p,
                    "opened_at": datetime.now(timezone.utc).isoformat(),
                }
                for p in self._paths
            ]
        }
        with open(store, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)

    def add(self, filepath: str) -> None:
        """Record a proof path at the front of the MRU list."""
        path = os.path.normpath(os.path.abspath(filepath))
        self._paths = [p for p in self._paths if p != path]
        self._paths.insert(0, path)
        self._paths = self._paths[: self.max_entries]
        self._save()

    def remove(self, filepath: str) -> None:
        path = os.path.normpath(os.path.abspath(filepath))
        if path in self._paths:
            self._paths.remove(path)
            self._save()

    def list_recent(self, *, existing_only: bool = False) -> List[str]:
        """Return recent paths, optionally skipping files that no longer exist."""
        if not existing_only:
            return list(self._paths)
        return [p for p in self._paths if os.path.isfile(p)]

    def display_name(self, filepath: str) -> str:
        return os.path.basename(filepath) or filepath
