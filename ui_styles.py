"""
UI styling helpers for the Fitch Proof Checker.

This module keeps widget presentation details separate from the main window's
layout and behavior code.
"""

import config
from fitch_core.validation_states import ERROR_STATE, INVALID_STATE, PENDING_STATE, VALID_STATE

TRANSPARENT_STYLE = "background-color: transparent;"

RESULT_VISUALS = {
    PENDING_STATE: ("⏳", config.STYLES["result_label"]),
    VALID_STATE: ("✅", config.STYLES["result_success"]),
    INVALID_STATE: ("❌", config.STYLES["result_error"]),
    ERROR_STATE: ("❌", config.STYLES["result_error"]),
}

LINE_LABEL_STYLES = {
    "premise": config.STYLES["line_label"],
    "inferred": config.STYLES["line_label_inferred"],
    "subproof_start": config.STYLES["subproof_line_label"],
}


def line_label_style(line_type):
    """Return the appropriate line-number style for a proof line."""
    return LINE_LABEL_STYLES.get(line_type, config.STYLES["line_label"])


def result_visual(state):
    """Return the symbol and stylesheet for a validation state."""
    return RESULT_VISUALS.get(state, RESULT_VISUALS[PENDING_STATE])


def statement_placeholder(line_type, line_number):
    """Return the correct placeholder text for a proof line."""
    if line_type == "premise":
        return f"Line {line_number}: Enter premise"
    if line_type == "subproof_start":
        return f"Line {line_number}: Assumption (optional; general conditional ∀I: P(c) with fresh c)"
    return f"Line {line_number}: Enter statement"
