"""
Text Processing for Fitch Proof Checker
======================================

This module handles text processing, input handling, and logical symbol conversion
for the Fitch Proof Checker.

Functions:
    - convert_logical_symbols: Convert ASCII symbols to Unicode logical symbols
    - insert_text_at_cursor: Insert text at cursor position
    - parse_justification: Parse justification text to extract rule and line numbers
    - format_proof_line: Format a proof line for display

Author: [Your Name]
Date: [Current Date]
Version: 1.0
"""

import re
from typing import TYPE_CHECKING, Tuple, Optional, List, Pattern

if TYPE_CHECKING:  # Qt is only needed for type hints; the module must stay importable without it (Pyodide)
    from PyQt5.QtWidgets import QLineEdit


def apply_pattern_replacement_with_cursor(
    text: str, cursor_pos: int, old_pat: str, new_pat: str
) -> Tuple[str, int]:
    """Replace every occurrence of old_pat with new_pat; keep cursor after the edit point."""
    if old_pat not in text:
        return text, cursor_pos
    parts: List[str] = []
    new_cursor = cursor_pos
    i = 0
    old_len = len(old_pat)
    new_len = len(new_pat)
    while i < len(text):
        if text.startswith(old_pat, i):
            if i < cursor_pos:
                if i + old_len <= cursor_pos:
                    new_cursor -= old_len - new_len
                else:
                    new_cursor = sum(len(p) for p in parts) + new_len
            parts.append(new_pat)
            i += old_len
        else:
            parts.append(text[i])
            i += 1
    return "".join(parts), new_cursor


def apply_regex_replacement_with_cursor(
    text: str, cursor_pos: int, pattern: Pattern[str], new_pat: str
) -> Tuple[str, int]:
    """Replace regex matches with new_pat (same length as match for cursor math)."""
    if not pattern.search(text):
        return text, cursor_pos
    parts: List[str] = []
    new_cursor = cursor_pos
    pos = 0
    for match in pattern.finditer(text):
        start, end = match.start(), match.end()
        parts.append(text[pos:start])
        if pos < cursor_pos:
            if end <= cursor_pos:
                new_cursor -= (end - start) - len(new_pat)
            elif start < cursor_pos < end:
                new_cursor = sum(len(p) for p in parts) + len(new_pat)
        parts.append(new_pat)
        pos = end
    parts.append(text[pos:])
    return "".join(parts), new_cursor


class TextProcessor:
    """Handles text processing and conversion for logical symbols"""
    
    # Symbol mappings
    SYMBOL_MAPPINGS = {
        '&': '∧',    # Conjunction
        '|': '∨',    # Disjunction
        '!': '¬',    # Negation
        '->': '→',   # Implication
        '<->': '↔',  # Biconditional
        '@': '∀',    # Universal quantifier
        '€': '∃',    # Existential quantifier
        '⊥': '⊥',    # Bottom/contradiction
        '=': '='     # Equality
    }
    
    # Reverse mappings for conversion back to ASCII
    REVERSE_MAPPINGS = {v: k for k, v in SYMBOL_MAPPINGS.items()}
    
    def __init__(self):
        self.conversion_enabled = True
    
    # Order matters: longer patterns before shorter prefixes (e.g. <-> before ->).
    _CONVERSION_PATTERNS: Tuple[Tuple[str, str], ...] = (
        ("<->", "↔"),
        ("->", "→"),
        ("|", "∨"),
        ("&", "∧"),
        ("!", "¬"),
        ("@", "∀"),
        ("€", "∃"),
    )

    def convert_logical_symbols(self, text: str) -> str:
        """
        Convert ASCII logical symbols to Unicode symbols
        
        Args:
            text: Input text with ASCII symbols
            
        Returns:
            str: Text with Unicode logical symbols
        """
        converted, _ = self.convert_logical_symbols_with_cursor(text, len(text))
        return converted

    def convert_logical_symbols_with_cursor(
        self, text: str, cursor_pos: int
    ) -> Tuple[str, int]:
        """Convert symbols and return the cursor position after the same logical edit point."""
        if not self.conversion_enabled:
            return text, cursor_pos
        result = text
        pos = max(0, min(cursor_pos, len(text)))
        for old_pat, new_pat in self._CONVERSION_PATTERNS:
            result, pos = apply_pattern_replacement_with_cursor(
                result, pos, old_pat, new_pat
            )
        return result, pos
    
    def convert_to_ascii(self, text: str) -> str:
        """
        Convert Unicode logical symbols back to ASCII
        
        Args:
            text: Input text with Unicode symbols
            
        Returns:
            str: Text with ASCII symbols
        """
        result = text
        
        # Handle multi-character symbols first
        result = result.replace('↔', '<->')
        result = result.replace('→', '->')
        
        # Handle single-character symbols
        for unicode_sym, ascii_sym in self.REVERSE_MAPPINGS.items():
            if len(ascii_sym) == 1:
                result = result.replace(unicode_sym, ascii_sym)
        
        return result
    
    def insert_text_at_cursor(self, field: "QLineEdit", text: str) -> None:
        """
        Insert text at the current cursor position in a QLineEdit
        
        Args:
            field: The QLineEdit widget
            text: Text to insert
        """
        cursor_pos = field.cursorPosition()
        current_text = field.text()
        
        # Insert the text
        new_text = current_text[:cursor_pos] + text + current_text[cursor_pos:]
        field.setText(new_text)
        
        # Move cursor to end of inserted text
        new_cursor_pos = cursor_pos + len(text)
        field.setCursorPosition(new_cursor_pos)
        
        # Set focus back to the field
        field.setFocus()
    
    def parse_justification(self, justification_text: str) -> Tuple[Optional[str], List[int]]:
        """
        Parse justification text to extract rule and line numbers
        
        Args:
            justification_text: The justification text (e.g., "→E 1,2")
            
        Returns:
            Tuple: (rule_name, list_of_line_numbers)
        """
        if not justification_text:
            return None, []
        
        parts = justification_text.strip().split()
        if not parts:
            return None, []
        
        rule_name = parts[0]
        line_numbers = []
        
        # Parse line numbers from remaining parts
        for part in parts[1:]:
            # Handle ranges like "1-3"
            if '-' in part:
                try:
                    start, end = part.split('-')
                    start_num, end_num = int(start), int(end)
                    line_numbers.extend(range(start_num, end_num + 1))
                except ValueError:
                    continue
            else:
                # Handle individual line numbers
                try:
                    # Remove commas and parse
                    clean_part = part.replace(',', '')
                    line_numbers.append(int(clean_part))
                except ValueError:
                    continue
        
        return rule_name, line_numbers
    
    def format_justification(self, rule: str, line_numbers: List[int]) -> str:
        """
        Format a justification from rule and line numbers
        
        Args:
            rule: The rule name
            line_numbers: List of line numbers
            
        Returns:
            str: Formatted justification text
        """
        if not rule:
            return ""
        
        if not line_numbers:
            return rule
        
        # Convert line numbers to strings
        line_strs = [str(num) for num in line_numbers]
        
        return f"{rule} {','.join(line_strs)}"
    
    def validate_logical_expression(self, expression: str) -> Tuple[bool, str]:
        """
        Basic validation of logical expressions
        
        Args:
            expression: The logical expression to validate
            
        Returns:
            Tuple: (is_valid, error_message)
        """
        if not expression.strip():
            return True, ""
        
        # Basic checks for balanced parentheses
        open_parens = expression.count('(')
        close_parens = expression.count(')')
        
        if open_parens != close_parens:
            return False, "Unbalanced parentheses"
        
        # Check for valid logical symbols
        valid_symbols = set('∧∨¬→↔∀∃⊥=()[]{}')
        valid_chars = set('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ')
        
        for char in expression:
            if char not in valid_symbols and char not in valid_chars:
                return False, f"Invalid character: {char}"
        
        return True, ""
    
    def get_symbol_info(self, symbol: str) -> Optional[dict]:
        """
        Get information about a logical symbol
        
        Args:
            symbol: The logical symbol
            
        Returns:
            dict: Information about the symbol, or None if not found
        """
        symbol_info = {
            '∧': {'name': 'Conjunction', 'ascii': '&', 'description': 'Logical AND'},
            '∨': {'name': 'Disjunction', 'ascii': '|', 'description': 'Logical OR'},
            '¬': {'name': 'Negation', 'ascii': '!', 'description': 'Logical NOT'},
            '→': {'name': 'Implication', 'ascii': '->', 'description': 'If-then'},
            '↔': {'name': 'Biconditional', 'ascii': '<->', 'description': 'If and only if'},
            '∀': {'name': 'Universal Quantifier', 'ascii': '@', 'description': 'For all'},
            '∃': {'name': 'Existential Quantifier', 'ascii': '€', 'description': 'There exists'},
            '⊥': {'name': 'Bottom', 'ascii': '⊥', 'description': 'Contradiction'},
            '=': {'name': 'Equality', 'ascii': '=', 'description': 'Equals'}
        }
        
        return symbol_info.get(symbol)


# Global instance for convenience
text_processor = TextProcessor()


# Convenience functions for backward compatibility
def convert_logical_symbols_generic(field: "QLineEdit") -> None:
    """Convert logical symbols in a QLineEdit field"""
    text = field.text()
    cursor_pos = field.cursorPosition()
    converted_text, new_cursor = text_processor.convert_logical_symbols_with_cursor(
        text, cursor_pos
    )
    if converted_text != text:
        # Temporarily disconnect to prevent recursion
        field.textChanged.disconnect()
        field.setText(converted_text)
        field.setCursorPosition(new_cursor)
        # Reconnect (this would need to be handled by the caller)


def insert_text(text: str, field: "QLineEdit") -> None:
    """Insert text at cursor position in a field"""
    text_processor.insert_text_at_cursor(field, text)


def parse_justification_text(justification: str) -> Tuple[Optional[str], List[int]]:
    """Parse justification text to extract rule and line numbers"""
    return text_processor.parse_justification(justification) 