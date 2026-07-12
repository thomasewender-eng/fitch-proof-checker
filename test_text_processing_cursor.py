"""Cursor position after logical symbol auto-replacement."""

import re

from fitch_core.text_processing import (
    apply_pattern_replacement_with_cursor,
    apply_regex_replacement_with_cursor,
    text_processor,
)

_CONTRADICTION_X_RE = re.compile(r"(?<![A-Za-z0-9_(])X(?![A-Za-z0-9_)])")


def test_arrow_replacement_cursor_after_symbol():
    text = "P->"
    converted, cursor = text_processor.convert_logical_symbols_with_cursor(text, 3)
    assert converted == "P→"
    assert cursor == 2


def test_biconditional_replacement_cursor_after_symbol():
    text = "P<->"
    converted, cursor = text_processor.convert_logical_symbols_with_cursor(text, 4)
    assert converted == "P↔"
    assert cursor == 2


def test_existential_shortcut_cursor_after_symbol():
    text = "€x"
    converted, cursor = text_processor.convert_logical_symbols_with_cursor(text, 1)
    assert converted == "∃x"
    assert cursor == 1


def test_cursor_unchanged_when_replacement_is_before_cursor():
    text, cursor = apply_pattern_replacement_with_cursor("P->Q->R", 6, "->", "→")
    assert text == "P→Q→R"
    assert cursor == 4


def test_contradiction_x_cursor_after_replacement():
    text = " X"
    converted, cursor = apply_regex_replacement_with_cursor(
        text, 2, _CONTRADICTION_X_RE, "⊥"
    )
    assert converted == " ⊥"
    assert cursor == 2
