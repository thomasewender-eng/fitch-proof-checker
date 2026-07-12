"""
fitch_core — UI-free core of the Fitch Proof Checker.

Contains the proof model, all inference-rule validation (Barwise &
Etchemendy-style dialect, incl. boxed fresh constants for ∀I/∃E),
parsing, text/symbol utilities, and `.proof` (JSON) file handling.

Consumed by the PyQt5 desktop app and by the web frontend via Pyodide.
The JSON entry point for frontends is `fitch_core.api.check_proof`.
"""

from .proof_model import Proof, ProofLine, Subproof
from .proof_validation import ProofValidator
from .proof_validation_service import (
    ProofValidationService,
    ProofValidationSummary,
    ValidationFeedback,
)
from .validation_states import (
    ERROR_STATE,
    INVALID_STATE,
    PENDING_STATE,
    VALID_STATE,
)
from .api import check_proof, check_proof_dict

__all__ = [
    "Proof",
    "ProofLine",
    "Subproof",
    "ProofValidator",
    "ProofValidationService",
    "ProofValidationSummary",
    "ValidationFeedback",
    "ERROR_STATE",
    "INVALID_STATE",
    "PENDING_STATE",
    "VALID_STATE",
    "check_proof",
    "check_proof_dict",
]

__version__ = "0.82.0"
