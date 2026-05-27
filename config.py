"""
Configuration for Fitch Proof Checker
====================================

This module contains configuration constants, settings, and styling information
for the Fitch Proof Checker application.

Author: Thomas Ewender
Date: 2026-03-28
"""

# Application Configuration
APP_NAME = "Fitch Proof Checker"
APP_VERSION = "0.82"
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
# Font size for proof rows: line numbers, statement/justification fields, goal, clear button
PROOF_LINE_FONT_SIZE = 12
# Shared font size for section headers (Premises, Fitch Rules, File Operations, etc.)
SECTION_HEADER_FONT_SIZE = 12
# Vertical gap between inferred-line action buttons and the goal row
GOAL_SECTION_TOP_SPACING = 20
# Minimum visible height for the scroll region that lists inferred proof lines
INFERRED_SECTION_SCROLL_MIN_HEIGHT = 140

# Right-hand logic palette (Fitch rules / operators / predicates) — readable on 1080p projection
LOGIC_PANEL_MIN_WIDTH = 300
PALETTE_SECTION_HEADER_FONT_SIZE = 14
PALETTE_RULE_BUTTON_FONT_SIZE = 13
PALETTE_LOGIC_BUTTON_FONT_SIZE = 14
PALETTE_PREDICATE_BUTTON_FONT_SIZE = 13
# Minimum height per scroll region so text stays legible when the window is short
PALETTE_RULES_SCROLL_MIN_HEIGHT = 170
PALETTE_OPERATORS_SCROLL_MIN_HEIGHT = 115
PALETTE_PREDICATES_SCROLL_MIN_HEIGHT = 140

# Button Sizes
BUTTON_SIZE_SMALL = (30, 30)
BUTTON_SIZE_MEDIUM = (35, 35)
BUTTON_SIZE_LARGE = (40, 40)
# Add-premise "+" control (half of BUTTON_SIZE_LARGE)
ADD_PREMISE_BUTTON_SIZE = (20, 20)
ADD_PREMISE_BUTTON_FONT_SIZE = 10
# Between inferred rows: fixed height; icons sized to fit (no vertical layout jump on hover).
INFERRED_BETWEEN_STRIP_HEIGHT = 16
INFERRED_BETWEEN_ICON_SIZE = (16, 16)

# Field Sizes
LINE_LABEL_SIZE = (40, 32)
JUSTIFICATION_FIELD_WIDTH = 120
FRESH_CONSTANT_COMBO_WIDTH = 48  # ∀I fresh-name combo on subproof start
RESULT_LABEL_SIZE = (32, 32)

# Indentation
INDENTATION_WIDTH = 20
FITCH_BAR_WIDTH = 4
PROOF_ROW_HEIGHT = 34

# Colors — warm paper / navy / forest / rust palette (see design reference)
COLORS = {
    # Surfaces
    'background': '#F2ECE0',
    'background_white': '#FFFFFF',
    'background_light': '#E8E4DC',
    'background_input': '#FAF8F5',
    'sidebar_bg': '#E8E4DC',

    # Accents (Fitch rules, primary actions, premise line numbers)
    'navy': '#1E3A5F',
    'navy_hover': '#162D4A',
    'primary': '#1E3A5F',
    'primary_hover': '#162D4A',

    # Forest (inferred line numbers, predicates)
    'forest': '#2D4A2D',
    'forest_hover': '#243A24',
    'success': '#2D4A2D',
    'success_hover': '#243A24',

    # Rust (operators, warm secondary actions)
    'rust': '#7A2C16',
    'rust_hover': '#5F220F',
    'secondary': '#7A2C16',
    'secondary_hover': '#5F220F',

    # Neutrals / text
    'border': '#D4CFC4',
    'border_light': '#C9C4BA',
    'text_primary': '#3D3830',
    'text_secondary': '#6B6458',
    'text_muted_header': '#A69580',
    'text_light': '#FFFFFF',

    # Status
    'danger': '#9B2C2C',
    'danger_hover': '#7A2323',
    'warning': '#C48B3C',
    'warning_hover': '#A87630',
    'info': '#1E3A5F',
    'info_hover': '#162D4A',

    # Subproof (distinct from premise/inferred)
    'subproof': '#4A3A6B',
    'subproof_hover': '#3D3058',

    # Goal row
    'goal_background': '#FAF8F5',
    'goal_border': '#D4CFC4',
    'goal_text': '#A69580',
}

# Styling
STYLES = {
    'main_window': f"""
        QWidget {{
            background-color: {COLORS['background']};
            border: none;
            border-radius: 8px;
            padding: 10px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
    """,
    
    'panel': f"""
        QWidget {{
            background-color: {COLORS['background']};
            border: none;
            border-radius: 10px;
            padding: 10px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
    """,

    # Only the outer panel — do not use bare QWidget {{ }}, or QScrollBar descendants
    # inherit border/padding/background and scrollbar thumbs can disappear on Windows.
    'panel_sidebar': f"""
        QWidget#LogicPanelSidebar {{
            background-color: {COLORS['sidebar_bg']};
            border: 1px solid {COLORS['border']};
            border-radius: 10px;
            padding: 8px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}
    """,
    
    'input_widget': f"""
        QWidget {{
            background-color: {COLORS['background_white']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 8px;
            padding: 4px;
            margin: 2px;
        }}
    """,

    # Viewport chrome for proof scroll areas (scrollbar paint is on verticalScrollBar(); see scroll_bar_vertical).
    'scroll_area': f"""
        QScrollArea#ProofScrollArea {{
            background-color: {COLORS['background_white']};
            border: none;
        }}
    """,

    # Applied with setStyleSheet on each QScrollArea.verticalScrollBar() so ancestor
    # panel styles cannot suppress the handle (especially under QWidget#LogicPanelSidebar).
    'scroll_bar_vertical': f"""
        QScrollBar:vertical {{
            border: none;
            background-color: {COLORS['background_light']};
            width: 12px;
            margin: 0px;
        }}
        QScrollBar::groove:vertical {{
            border: none;
            background-color: {COLORS['border']};
            border-radius: 6px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {COLORS['navy']};
            border: 1px solid {COLORS['navy_hover']};
            border-radius: 5px;
            min-height: 28px;
            margin: 2px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {COLORS['navy_hover']};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            border: none;
            background: none;
            height: 0px;
        }}
        QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
            background: none;
        }}
    """,
    
    # Premise line numbers — navy badge
    'line_label': f"""
        background-color: {COLORS['navy']};
        color: {COLORS['text_light']};
        border: 1.5px solid {COLORS['navy_hover']};
        font-weight: bold;
        font-size: {PROOF_LINE_FONT_SIZE}px;
        padding: 4px 8px;
        border-radius: 16px;
        min-width: 1.4em;
    """,

    'line_label_inferred': f"""
        background-color: {COLORS['forest']};
        color: {COLORS['text_light']};
        border: 1.5px solid {COLORS['forest_hover']};
        font-weight: bold;
        font-size: {PROOF_LINE_FONT_SIZE}px;
        padding: 4px 8px;
        border-radius: 16px;
        min-width: 1.4em;
    """,
    
    'subproof_line_label': f"""
        background-color: {COLORS['subproof']};
        color: {COLORS['text_light']};
        border: 1.5px solid {COLORS['subproof_hover']};
        font-weight: bold;
        font-size: {PROOF_LINE_FONT_SIZE}px;
        padding: 4px 8px;
        border-radius: 16px;
        min-width: 1.4em;
    """,
    
    # Default: match inferred statement field; valid/error applied in MainWindow._apply_rule_field_feedback
    'justification_field': f"""
        QLineEdit {{
            background-color: {COLORS['background_input']};
            color: {COLORS['text_primary']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 6px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {PROOF_LINE_FONT_SIZE}px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['navy']};
        }}
    """,

    'justification_field_valid': f"""
        QLineEdit {{
            background-color: #D8EDE0;
            color: {COLORS['forest']};
            border: 1px solid #B8D9C8;
            border-radius: 6px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {PROOF_LINE_FONT_SIZE}px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['forest']};
        }}
    """,

    'justification_field_error': f"""
        QLineEdit {{
            background-color: #F5E0E0;
            color: {COLORS['danger']};
            border: 1px solid #E8C4C4;
            border-radius: 6px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {PROOF_LINE_FONT_SIZE}px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['danger']};
        }}
    """,

    # Premise and inferred statement boxes (must match each other; avoid default QLineEdit sizing drift).
    'proof_statement_field': f"""
        QLineEdit {{
            background-color: {COLORS['background_input']};
            color: {COLORS['text_primary']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 6px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {PROOF_LINE_FONT_SIZE}px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['navy']};
        }}
    """,

    # Fresh-name combo on subproof start (∀I / ∃E). Must set popup colors explicitly —
    # on macOS, ancestor QWidget stylesheets leave QAbstractItemView text white on white.
    'fresh_constant_combo': f"""
        QComboBox {{
            background-color: {COLORS['background_input']};
            color: {COLORS['text_primary']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 6px;
            padding: 4px 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {PROOF_LINE_FONT_SIZE}px;
        }}
        QComboBox:focus {{
            border: 1px solid {COLORS['navy']};
        }}
        QComboBox QAbstractItemView {{
            background-color: {COLORS['background_white']};
            color: {COLORS['text_primary']};
            selection-background-color: {COLORS['navy']};
            selection-color: {COLORS['text_light']};
            border: 1px solid {COLORS['border_light']};
        }}
    """,
    
    'clear_button': f"""
        QPushButton {{
            background-color: {COLORS['border']};
            color: {COLORS['text_primary']};
            border: none;
            border-radius: 16px;
            font-size: {PROOF_LINE_FONT_SIZE}px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {COLORS['border_light']};
        }}
    """,

    # Subproof indent strip (same fill as the per-line X button so the row reads as one band).
    'subproof_indent_spacer': f"""
        QWidget {{
            background-color: {COLORS['border']};
        }}
    """,
    
    'result_label': f"""
        background-color: {COLORS['background_input']};
        color: {COLORS['text_secondary']};
        border: 1px solid {COLORS['border_light']};
        font-weight: bold;
        font-size: 13px;
        border-radius: 6px;
    """,
    
    'result_success': f"""
        background-color: #D8EDE0;
        color: {COLORS['forest']};
        border: 1px solid #B8D9C8;
        font-weight: bold;
        font-size: 14px;
        border-radius: 6px;
    """,
    
    'result_error': f"""
        background-color: #F5E0E0;
        color: {COLORS['danger']};
        border: 1px solid #E8C4C4;
        font-weight: bold;
        font-size: 14px;
        border-radius: 6px;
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

    'inferred_between_icon_add': f"""
        QPushButton {{
            background-color: {COLORS['primary']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 8px;
            font-weight: bold;
            font-size: 11px;
            padding: 0px;
            min-width: 16px;
            max-width: 16px;
            min-height: 16px;
            max-height: 16px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['primary_hover']};
        }}
    """,

    'inferred_between_icon_subproof': f"""
        QPushButton {{
            background-color: {COLORS['subproof']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 8px;
            font-weight: bold;
            font-size: 10px;
            padding: 0px;
            min-width: 16px;
            max-width: 16px;
            min-height: 16px;
            max-height: 16px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['subproof_hover']};
        }}
    """,

    'inferred_between_icon_finish_line': f"""
        QPushButton {{
            background-color: {COLORS['warning']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 8px;
            font-weight: bold;
            font-size: 7px;
            padding: 0px;
            min-width: 16px;
            max-width: 16px;
            min-height: 16px;
            max-height: 16px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['warning_hover']};
        }}
    """,

    'inferred_between_icon_finish_new': f"""
        QPushButton {{
            background-color: {COLORS['danger']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 8px;
            font-weight: bold;
            font-size: 6px;
            padding: 0px;
            min-width: 16px;
            max-width: 16px;
            min-height: 16px;
            max-height: 16px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['danger_hover']};
        }}
    """,

    'inferred_between_bar': f"""
        QWidget {{
            background-color: {COLORS['background_light']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 6px;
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
            background-color: {COLORS['rust']};
            color: {COLORS['text_light']};
            border: none;
            padding: 9px;
            border-radius: 8px;
            font-weight: bold;
            font-size: {PALETTE_LOGIC_BUTTON_FONT_SIZE}px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['rust_hover']};
        }}
    """,
    
    'rule_button': f"""
        QPushButton {{
            background-color: {COLORS['navy']};
            color: {COLORS['text_light']};
            border: none;
            padding: 9px;
            border-radius: 8px;
            font-weight: bold;
            font-size: {PALETTE_RULE_BUTTON_FONT_SIZE}px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['navy_hover']};
        }}
    """,
    
    'predicate_button': f"""
        QPushButton {{
            background-color: {COLORS['forest']};
            color: {COLORS['text_light']};
            border: none;
            padding: 8px 14px;
            border-radius: 8px;
            font-weight: bold;
            font-size: {PALETTE_PREDICATE_BUTTON_FONT_SIZE}px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['forest_hover']};
        }}
    """,
    
    'goal_widget': f"""
        QWidget {{
            background-color: {COLORS['background_white']};
            border: 1px solid {COLORS['border']};
            border-radius: 8px;
            padding: 4px;
            margin: 2px;
        }}
    """,
    
    # Match proof_statement_field typography and chrome; goal_widget still frames the row.
    'goal_field': f"""
        QLineEdit {{
            background-color: {COLORS['background_input']};
            color: {COLORS['text_primary']};
            border: 1px solid {COLORS['border_light']};
            border-radius: 6px;
            padding: 6px;
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {PROOF_LINE_FONT_SIZE}px;
        }}
        QLineEdit:focus {{
            border: 1px solid {COLORS['navy']};
        }}
    """,

    'logic_header': f"""
        QLabel {{
            font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            font-size: {SECTION_HEADER_FONT_SIZE}px;
            font-weight: bold;
            color: {COLORS['text_muted_header']};
            padding: 8px 4px;
            background-color: transparent;
            border-radius: 0;
            margin-bottom: 4px;
        }}
    """,

    'section_label_sm': f"""
        font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-weight: bold;
        color: {COLORS['text_muted_header']};
        margin-bottom: 2px;
        font-size: {SECTION_HEADER_FONT_SIZE}px;
        letter-spacing: 0.04em;
    """,

    'section_label_md': f"""
        font-family: '{DEFAULT_FONT_FAMILY}', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        font-weight: bold;
        color: {COLORS['text_muted_header']};
        margin-bottom: 5px;
        font-size: {PALETTE_SECTION_HEADER_FONT_SIZE}px;
        letter-spacing: 0.03em;
    """,

    'goal_label': f"""
        font-weight: bold;
        color: {COLORS['goal_text']};
        font-size: 11px;
    """,

    'fitch_vertical_bar': f"""
        background-color: {COLORS['navy']};
        border-radius: 2px;
    """,

    'new_proof_button': f"""
        QPushButton {{
            background-color: {COLORS['rust']};
            color: {COLORS['text_light']};
            border: none;
            padding: 8px 14px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 12px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['rust_hover']};
        }}
    """,

    'check_button_neutral': f"""
        QPushButton {{
            background-color: {COLORS['navy']};
            color: {COLORS['text_light']};
            border: none;
            padding: 12px 18px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['navy_hover']};
        }}
    """,

    'check_button_success': f"""
        QPushButton {{
            background-color: {COLORS['forest']};
            color: {COLORS['text_light']};
            border: none;
            padding: 12px 18px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['forest_hover']};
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
            background-color: {COLORS['navy']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: {ADD_PREMISE_BUTTON_SIZE[0] // 2}px;
            font-weight: bold;
            font-size: {ADD_PREMISE_BUTTON_FONT_SIZE}px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['navy_hover']};
        }}
    """,

    'warning_round_button': f"""
        QPushButton {{
            background-color: {COLORS['rust']};
            color: {COLORS['text_light']};
            border: none;
            border-radius: 20px;
            font-weight: bold;
            font-size: 14px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['rust_hover']};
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
            background-color: {COLORS['navy']};
            color: {COLORS['text_light']};
            border: none;
            padding: 6px 10px;
            border-radius: 6px;
            font-weight: bold;
            font-size: 10px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['navy_hover']};
        }}
    """,

    'file_button_load': f"""
        QPushButton {{
            background-color: {COLORS['forest']};
            color: {COLORS['text_light']};
            border: none;
            padding: 6px 10px;
            border-radius: 6px;
            font-weight: bold;
            font-size: 10px;
        }}
        QPushButton:hover {{
            background-color: {COLORS['forest_hover']};
        }}
    """,

    'file_button_clear': f"""
        QPushButton {{
            background-color: {COLORS['danger']};
            color: {COLORS['text_light']};
            border: none;
            padding: 6px 10px;
            border-radius: 6px;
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
MAX_RECENT_PROOFS = 10
RECENT_PROOFS_STORE_FILENAME = "recent_proofs.json"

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