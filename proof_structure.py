"""Compatibility layer for old imports.

The implementation lives in the UI-free ``fitch_core`` package:
- ``fitch_core.proof_model`` for Proof/line/subproof organization
- ``fitch_core.proof_validation`` for rule parsing and validation

(The legacy string-based Proof implementation that used to sit below
this shim shadowed these imports and was dead code; it was removed
when the core moved into ``fitch_core``.)
"""

from fitch_core.proof_model import Proof, ProofLine, Subproof
from fitch_core.proof_validation import ProofValidator

__all__ = ["Proof", "ProofLine", "Subproof", "ProofValidator"]
