"""
Configuration for Fitch Proof Checker
====================================

This module contains configuration constants, settings, and styling information
for the Fitch Proof Checker application.

Author: Thomas Ewender
Date: 2026-03-28
Version: 0.1
"""

# Application Configuration
APP_NAME = "Fitch Proof Checker"
APP_VERSION = "0.1"
APP_AUTHOR = "Thomas Ewender"
APP_DESCRIPTION = "A PyQt5-based application for checking Fitch-style natural deduction proofs"

# Window Configuration
WINDOW_WIDTH = 1400
WINDOW_HEIGHT = 700
WINDOW_X = 100
WINDOW_Y = 100

# UI Configuration
MAX_FIELDS = 30
DEFAULT_FONT_FAMILY = "Inter"
DEFAULT_FONT_SIZE = 9
# Shared font size for section headers (Premises, Fitch Rules, File Operations, etc.)
SECTION_HEADER_FONT_SIZE = 12
# Vertical gap between inferred-line action buttons and the goal row
GOAL_SECTION_TOP_SPACING = 20
# Minimum visible height for the scroll region that lists inferred proof lines
INFERRED_SECTION_SCROLL_MIN_HEIGHT = 140

# Button Sizes
BUTTON_SIZE_SMALL = (30, 30)
BUTTON_SIZE_MEDIUM = (35, 35)
BUTTON_SIZE_LARGE = (40, 40)
# Thin gap between inferred rows; + uses opacity (never hide) so layout does not jump
INFERRED_BETWEEN_STRIP_HEIGHT = 12
INFERRED_BETWEEN_PLUS_SIZE = (10, 10)

# Field Sizes
LINE_LABEL_SIZE = (40, 32)
JUSTIFICATION_FIELD_WIDTH = 120
RESULT_LABEL_SIZE = (32, 32)

# Indentation
INDENTATION_WIDTH = 20
FITCH_BAR_WIDTH = 4
PROOF_ROW_HEIGHT = 34

# Colors
COLORS = {
    # Primary colors
    'primary': '#007bff',
    'primary_hover': '#0056b3',
    'secondary': '#6c757d',
    'secondary_hover': '#545b62',
    
    # Success/Error colors
    'success': '#28a745',
    'success_hover': '#1e7e34',
    'danger': '#dc3545',
    'danger_hover': '#c82333',
    'warning': '#ffc107',
    'warning_hover': '#e0a800',
    'info': '#17a2b8',
    'info_hover': '#138496',
    
    # Background colors
    'background': '#f8f9fa',
    'background_white': '#ffffff',
    'background_light': '#e9ecef',
    
    # Border colors
    'border': '#dee2e6',
    'border_light': '#ced4da',
    
    # Text colors
    'text_primary': '#495057',
    'text_secondary': '#6c757d',
    'text_light': '#ffffff',
    
    # Subproof colors
    'subproof': '#6f42c1',
    'subproof_hover': '#5a32a3',
    
    # Goal colors
    'goal_background': '#fff3cd',
    'goal_border': '#ffeaa7',
    'goal_text': '#856404'
}

# Styling
STYLES = {
    'main_window': f"""
        QWidget {{
            background-color: {COLORS['background']};
            border: 2px solid {COLORS['border']};
            border-radius: 8px;
            padding: 10px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
    """,
    
    'panel': f"""
        QWidget {{
            background-color: {COLORS['background']};
            border: 2px solid {COLORS['border']};
            border-radius: 8px;
            padding: 8px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
    """,
    
    'input_widget': f"""
        QWidget {{
            background-color: {COLORS['background_white']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 6px;
            padding: 4px;
            margin: 2px;
        }}
    """,
    
    'line_label': f"""
        background-color: {COLORS['secondary']};
        color: {COLORS['text_light']};
        border: 1.5px solid {COLORS['secondary_hover']};
        font-weight: bold;
        font-size: 16px;
        padding: 4px 8px;
        border-radius: 8px;
    """,
    
    'subproof_line_label': f"""
        background-color: {COLORS['subproof']};
        color: {COLORS['text_light']};
        border: 1.5px solid {COLORS['subproof_hover']};
        font-weight: bold;
        font-size: 16px;
        padding: 4px 8px;
        border-radius: 8px;
    """,
    
    'justification_field': f"""
        QLineEdit {{
            background-color: {COLORS['background']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 4px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: 12px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['primary']};
        }}
    """,

    # Premise and inferred statement boxes (must match each other; avoid default QLineEdit sizing drift).
    'proof_statement_field': f"""
        QLineEdit {{
            background-color: {COLORS['background']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 4px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: 12px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['primary']};
        }}
    """,
    
    'clear_button': f"""
        QPushButton {{
            background-color: grey;
            color: #000000;
            border: none;
            border-radius: 16px;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: #5a6268;
        }}
    """,
    
    'result_label': f"""
        background-color: {COLORS['background']};
        color: {COLORS['text_secondary']};
        border: 1px solid {COLORS['border_light']};
        font-weight: bold;
        font-size: 14px;
    """,
    
    'result_success': f"""
        background-color: #d4edda;
        color: #155724;
        border: 1px solid #c3e6cb;
        font-weight: bold;
        font-size: 14px;
    """,
    
    'result_error': f"""
        background-color: #f8d7da;
        color: #721c24;
        border: 1px solid #f5c6cb;
        font-weight: bold;
        font-size: 14px;
    """,
    
    'add_button': f"""
        QPushButton {{
            background-color: {COLORS['primary']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 20px;
            font-weight: bold;
            font-size: 20px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['primary_hover']};
        }}
    """,

    'add_button_inferred_between': f"""
        QPushButton {{
            background-color: {COLORS['primary']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 5px;
            font-weight: bold;
            font-size: 9px;
            padding: 0px;
            min-width: 10px;
            min-height: 10px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['primary_hover']};
        }}
    """,
    
    'subproof_button': f"""
        QPushButton {{
            background-color: {COLORS['subproof']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 20px;
            font-weight: bold;
            font-size: 18px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['subproof_hover']};
        }}
    """,
    
    # Match rule_button padding and font so grid rows share the same height as Fitch Rules.
    'logic_button': f"""
        QPushButton {{
            background-color: {COLORS['warning']};
            color: #212529;
            border: none;
            padding: 8px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['warning_hover']};
        }}
    """,
    
    'rule_button': f"""
        QPushButton {{
            background-color: {COLORS['secondary']};
            color: {COLORS['text_light']};
            border: none;
            padding: 8px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['secondary_hover']};
        }}
    """,
    
    'predicate_button': f"""
        QPushButton {{
            background-color: {COLORS['success']};
            color: {COLORS['text_light']};
            border: none;
            padding: 6px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 11px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['success_hover']};
        }}
    """,
    
    'goal_widget': f"""
        QWidget {{
            background-color: {COLORS['goal_background']};
            border: 1px solid {COLORS['goal_border']};
            border-radius: 4px;
            padding: 4px;
            margin: 2px;
        }}
    """,
    
    # Match proof_statement_field typography and chrome; goal_widget still frames the row.
    'goal_field': f"""
        QLineEdit {{
            background-color: {COLORS['background']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 4px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: 12px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['primary']};
        }}
    """,

    'logic_header': f"""
        QLabel {{
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {SECTION_HEADER_FONT_SIZE}px;
            font-weight: bold;
            color: {COLORS['text_primary']};
            padding: 8px;
            background-color: {COLORS['background_light']};
            border-radius: 6px;
            margin-bottom: 8px;
        }}
    """,

    'section_label_sm': f"""
        font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-weight: bold;
        color: {COLORS['text_primary']};
        margin-bottom: 2px;
        font-size: {SECTION_HEADER_FONT_SIZE}px;
    """,

    'section_label_md': f"""
        font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-weight: bold;
        color: {COLORS['text_primary']};
        margin-bottom: 5px;
        font-size: {SECTION_HEADER_FONT_SIZE}px;
    """,

    'goal_label': f"""
        font-weight: bold;
        color: {COLORS['goal_text']};
        font-size: 11px;
    """,

    'fitch_vertical_bar': f"""
        background-color: {COLORS['text_primary']};
        border-radius: 2px;
    """,

    'new_proof_button': f"""
        QPushButton {{
            background-color: #fd7e14;
            color: white;
            border: none;
            padding: 8px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background-color: #e8690b;
        }}
    """,

    'check_button_neutral': f"""
        QPushButton {{
            background-color: {COLORS['secondary']};
            color: white;
            border: none;
            padding: 12px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['secondary_hover']};
        }}
    """,

    'check_button_success': f"""
        QPushButton {{
            background-color: {COLORS['success']};
            color: white;
            border: none;
            padding: 12px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['success_hover']};
        }}
    """,

    'check_button_error': f"""
        QPushButton {{
            background-color: {COLORS['danger']};
            color: white;
            border: none;
            padding: 12px;
            border-radius: 4px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['danger_hover']};
        }}
    """,

    'round_success_button': f"""
        QPushButton {{
            background-color: {COLORS['success']};
            color: white;
            border: none;
            border-radius: 20px;
            font-weight: bold;
            font-size: 20px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['success_hover']};
        }}
    """,

    'warning_round_button': f"""
        QPushButton {{
            background-color: #fd7e14;
            color: white;
            border: none;
            border-radius: 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: #e8690b;
        }}
    """,

    'danger_round_button': f"""
        QPushButton {{
            background-color: {COLORS['danger']};
            color: white;
            border: none;
            border-radius: 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['danger_hover']};
        }}
    """,

    'file_button_save': f"""
        QPushButton {{
            background-color: {COLORS['info']};
            color: white;
            border: none;
            padding: 6px;
            border-radius: 3px;
            font-weight: bold;
            font-size: 10px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['info_hover']};
        }}
    """,

    'file_button_load': f"""
        QPushButton {{
            background-color: {COLORS['subproof']};
            color: white;
            border: none;
            padding: 6px;
            border-radius: 3px;
            font-weight: bold;
            font-size: 10px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['subproof_hover']};
        }}
    """,

    'file_button_clear': f"""
        QPushButton {{
            background-color: {COLORS['danger']};
            color: white;
            border: none;
            padding: 6px;
            border-radius: 3px;
            font-weight: bold;
            font-size: 10px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['danger_hover']};
        }}
    """
}

# Fitch Rules
FITCH_RULES = [
    "∧I", "∧E", "∨I", "∨E", "→I", "→E", 
    "¬I", "¬E", "⊥I", "⊥E", "∀I", "∀E", 
    "∃I", "∃E", "=I", "=E", "R (Reit)"
]

# Logical Operators
LOGICAL_OPERATORS = ['∧', '∨', '¬', '→', '↔', '∀', '∃', '⊥', '=']
OPERATOR_MAP = {
    '∧': '&', '∨': '|', '¬': '!', '→': '->', '↔': '<->', 
    '∀': '@', '∃': '€', '⊥': '⊥', '=': '='
}

# File Extensions
SUPPORTED_FILE_EXTENSIONS = [".proof", ".json"]
DEFAULT_FILE_EXTENSION = ".proof"

# Validation Settings
VALIDATION_SETTINGS = {
    'max_line_length': 1000,
    'max_premises': 50,
    'max_inferred_lines': 100,
    'max_subproof_depth': 10
}

# Error Messages
ERROR_MESSAGES = {
    'file_not_found': "File not found: {}",
    'invalid_file_format': "Invalid file format",
    'save_failed': "Failed to save proof: {}",
    'load_failed': "Failed to load proof: {}",
    'max_fields_reached': "Maximum number of fields reached",
    'invalid_justification': "Invalid justification format",
    'rule_not_found': "Rule not found: {}",
    'line_not_found': "Line not found: {}"
}

# Success Messages
SUCCESS_MESSAGES = {
    'proof_saved': "Proof saved to {}",
    'proof_loaded': "Proof loaded from {}",
    'rule_applied': "Rule applied successfully",
    'proof_valid': "Proof is valid"
} 