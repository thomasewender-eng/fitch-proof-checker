import sys
import os
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QFileDialog,
    QMessageBox,
    QGraphicsOpacityEffect,
    QScrollArea,
    QFrame,
    QSizePolicy,
    QAction,
    QMenu,
)
from PyQt5.QtGui import QPainter, QColor, QBrush, QFont, QPen
from PyQt5.QtCore import Qt, QRect, QPoint
import PyQt5.QtCore as QtCore
import config
from fitch_core.predicate_parser import PredicateParser
from fitch_core.predicate_registry import predicate_registry
from fitch_core.proof_model import Proof
from fitch_core.proof_validation_service import ProofValidationService
from ui_components import ClickableResultLabel, FocusTrackingLineEdit
from fitch_core.text_processing import (
    apply_regex_replacement_with_cursor,
    text_processor,
)
from ui_styles import (
    line_label_style,
    result_visual,
    statement_placeholder,
)
from fitch_core.validation_states import ERROR_STATE, INVALID_STATE, PENDING_STATE, VALID_STATE
from recent_proofs import RecentProofsHistory
import math
import json
import re


def _is_legacy_flat_proof_json(data):
    """Pre-structure save format: only line1, line2, … keys (inferred text only)."""
    if not isinstance(data, dict):
        return False
    if data.get("premises") is not None or data.get("lines") is not None:
        return False
    return any(
        isinstance(k, str) and k.startswith("line") and k[4:].isdigit()
        for k in data
    )


"""
Fitch Proof Checker
============================

Author: Thomas Ewender
Date: 2026-03-28
Version: 0.1

Description:
    A PyQt5-based application for checking Fitch-style natural deduction proofs
    in first-order logic.
    
    Features:
    - Fitch-style proof input with numbered lines
    - Rule validation and checking
    - Support for logical operators and quantifiers
    - Real-time proof validation

License: MIT
"""


def bump_line_numbers_in_justification_text(text: str, threshold: int) -> str:
    """Increment every integer strictly greater than threshold (for citations after a line insert)."""

    def repl(m):
        n = int(m.group(0))
        return str(n + 1) if n > threshold else m.group(0)

    return re.sub(r"\d+", repl, text or "")


def shift_line_numbers_down_after_delete(text: str, deleted_line_numbers) -> str:
    """Rewrite citation integers after lines are removed: each n becomes n − (# deleted lines with number < n)."""

    deleted_sorted = sorted({int(x) for x in deleted_line_numbers})
    if not deleted_sorted:
        return text or ""

    def repl(m):
        n = int(m.group(0))
        k = sum(1 for d in deleted_sorted if d < n)
        return str(n - k)

    return re.sub(r"\d+", repl, text or "")


class InferredBetweenStrip(QWidget):
    """Between inferred rows: thin bar over statement + rule fields with the same actions as the toolbar icons."""

    def __init__(self, main_window, after_index: int):
        super().__init__()
        self._main_window = main_window
        self._after_index = after_index
        self.setFixedHeight(config.INFERRED_BETWEEN_STRIP_HEIGHT)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAutoFillBackground(False)
        # Side regions are layout-only; do not paint a strip across the full row width.
        self.setStyleSheet(
            "QWidget { background-color: transparent; border: none; }"
        )

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        _invisible = "QWidget { background-color: transparent; border: none; }"
        self._left_spacer = QWidget()
        self._left_spacer.setFixedWidth(0)
        self._left_spacer.setAutoFillBackground(False)
        self._left_spacer.setStyleSheet(_invisible)
        root.addWidget(self._left_spacer)

        self._center = QWidget()
        self._center.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._center.setFixedHeight(config.INFERRED_BETWEEN_STRIP_HEIGHT)
        self._center.setAutoFillBackground(False)
        cl = QHBoxLayout(self._center)
        cl.setContentsMargins(4, 0, 4, 0)
        cl.setSpacing(4)

        sz = config.INFERRED_BETWEEN_ICON_SIZE
        self._btn_add = QPushButton("+")
        self._btn_add.setFixedSize(*sz)
        self._btn_add.setStyleSheet(config.STYLES["inferred_between_icon_add"])
        self._btn_add.setToolTip("Insert inferred sentence after the line above")
        self._btn_add.clicked.connect(self._on_add_clicked)

        self._btn_sub = QPushButton("⊢")
        self._btn_sub.setFixedSize(*sz)
        self._btn_sub.setStyleSheet(config.STYLES["inferred_between_icon_subproof"])
        self._btn_sub.setToolTip("New subproof after the line above")
        self._btn_sub.clicked.connect(
            lambda: self._main_window.insert_subproof_between(self._after_index)
        )

        self._btn_finish_line = QPushButton("⊣+")
        self._btn_finish_line.setFixedSize(*sz)
        self._btn_finish_line.setStyleSheet(config.STYLES["inferred_between_icon_finish_line"])
        self._btn_finish_line.setToolTip(
            "Add line after subproof (one level up from the line above)"
        )
        self._btn_finish_line.clicked.connect(
            lambda: self._main_window.finish_subproof_add_line_at_between(self._after_index)
        )

        self._btn_finish_new = QPushButton("⊣⊢")
        self._btn_finish_new.setFixedSize(*sz)
        self._btn_finish_new.setStyleSheet(config.STYLES["inferred_between_icon_finish_new"])
        self._btn_finish_new.setToolTip(
            "Start sibling subproof one level above the line above"
        )
        self._btn_finish_new.clicked.connect(
            lambda: self._main_window.finish_subproof_start_new_at_between(self._after_index)
        )

        cl.addWidget(self._btn_add)
        cl.addWidget(self._btn_sub)
        cl.addWidget(self._btn_finish_line)
        cl.addWidget(self._btn_finish_new)
        cl.addStretch(1)

        self._center_opacity = QGraphicsOpacityEffect(self._center)
        self._center.setGraphicsEffect(self._center_opacity)
        self._center_opacity.setOpacity(0.0)
        self._center.setStyleSheet("")

        root.addWidget(self._center, 1)

        self._right_spacer = QWidget()
        self._right_spacer.setFixedWidth(0)
        self._right_spacer.setAutoFillBackground(False)
        self._right_spacer.setStyleSheet(_invisible)
        root.addWidget(self._right_spacer)

        self.refresh_geometry()

    def _on_add_clicked(self):
        self._main_window.insert_inferred_line_between(self._after_index)

    def refresh_geometry(self):
        mw = self._main_window
        lines = mw.proof.lines
        i = self._after_index
        if i < 0 or i >= len(lines):
            return
        ref = lines[i + 1] if i + 1 < len(lines) else lines[i]
        self._left_spacer.setFixedWidth(mw._inferred_row_left_offset_to_statement_px(ref))
        self._right_spacer.setFixedWidth(mw._inferred_row_right_chrome_px(ref))
        anchor = lines[i]
        show_finish = mw.proof.get_subproof_for_line(anchor.line_number) is not None
        self._btn_finish_line.setVisible(show_finish)
        self._btn_finish_new.setVisible(show_finish)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_geometry()

    def enterEvent(self, event):
        self._center.setStyleSheet(config.STYLES["inferred_between_bar"])
        self._center_opacity.setOpacity(1.0)
        mw = self._main_window
        can = len(mw.proof.lines) < mw.max_fields
        self._btn_add.setEnabled(can)
        self._btn_sub.setEnabled(can)
        self._btn_finish_line.setEnabled(can and self._btn_finish_line.isVisible())
        self._btn_finish_new.setEnabled(can and self._btn_finish_new.isVisible())
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._center_opacity.setOpacity(0.0)
        self._center.setStyleSheet("")
        for b in (
            self._btn_add,
            self._btn_sub,
            self._btn_finish_line,
            self._btn_finish_new,
        ):
            b.setEnabled(False)
        super().leaveEvent(event)


class FitchProofChecker(QWidget):
    def __init__(self):
        super().__init__()
        self.edit_fields = []  # List to store all edit fields (inferred sentences)
        self.premise_fields = []  # List to store all premise fields
        self.justification_fields = []  # List to store all justification fields
        self.result_labels = []  # List to store all result labels
        self.max_fields = 20  # Increased for proof lines
        self.last_focused_field = None  # Track the last focused field
        self.last_focused_justification = None  # Track the last focused justification field
        self.subproof_levels = []  # Track subproof structure: list of line indices that start subproofs
        self.current_subproof_level = 0  # Current indentation level (0 = main proof)
        self.initUI()

    def initUI(self):
        self.setMinimumSize(400, 300)
        self.setStyleSheet(config.STYLES["main_window"])

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # Initialize the proof structure
        self.proof = Proof()
        self.validation_service = ProofValidationService()
        self.recent_proofs = RecentProofsHistory()
        
        # UI element lists (for backward compatibility during refactoring)
        self.edit_fields = []  # List to store all edit fields
        self.premise_fields = []  # List to store all premise fields
        self.justification_fields = []  # List to store all justification fields
        self.result_labels = []  # List to store all result labels
        self.premise_result_labels = []  # List to store premise result labels
        self.line_ui_map = {}  # Maps ProofLine objects to their UI widgets/layout
        self._between_strip_widgets = []  # Hover strips between inferred rows (rebuilt by refresh)
        self.max_fields = config.MAX_FIELDS  # Increased for proof lines
        self.last_focused_field = None  # Track the last focused field
        self.last_focused_justification = None  # Track the last focused justification field
        
        # Legacy subproof tracking (will be removed after refactoring)
        self.subproof_levels = []  # Track subproof structure: list of line indices that start subproofs
        self.current_subproof_level = 0  # Current indentation level (0 = main proof)
        
        self.initUI()

    def _proof_scroll_area(self, content_widget, min_height):
        """Same QScrollArea setup and styling as the inferred-proof list (shared with logic palette)."""
        scroll = QScrollArea()
        scroll.setObjectName("ProofScrollArea")
        scroll.setWidget(content_widget)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setStyleSheet(config.STYLES["scroll_area"])
        scroll.verticalScrollBar().setStyleSheet(config.STYLES["scroll_bar_vertical"])
        scroll.setMinimumHeight(min_height)
        scroll.setSizePolicy(QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding))
        return scroll

    def initUI(self):
        self.setWindowTitle(config.APP_NAME + " (v" + config.APP_VERSION + ")" )
        self.setGeometry(
            config.WINDOW_X,
            config.WINDOW_Y,
            config.WINDOW_WIDTH,
            config.WINDOW_HEIGHT,
        )

        # Set Inter font for the entire application
        app = QApplication.instance()
        if app:
            font = app.font()
            font.setFamily(config.DEFAULT_FONT_FAMILY)
            font.setPointSize(config.DEFAULT_FONT_SIZE)
            QApplication.setFont(font)

        menubar = self.menuBar()
        file_menu = menubar.addMenu("&File")
        act_new = QAction("New Proof", self)
        act_new.setShortcut("Ctrl+N")
        act_new.setStatusTip("Start a fresh proof")
        act_new.triggered.connect(self.new_proof)
        file_menu.addAction(act_new)
        act_save = QAction("Save Proof…", self)
        act_save.setShortcut("Ctrl+S")
        act_save.setStatusTip("Save the proof to a file")
        act_save.triggered.connect(self.save_proof)
        file_menu.addAction(act_save)
        act_load = QAction("Load Proof…", self)
        act_load.setShortcut("Ctrl+O")
        act_load.setStatusTip("Load a proof from a file")
        act_load.triggered.connect(self.load_proof)
        file_menu.addAction(act_load)
        self._recent_proofs_menu = QMenu("Load &Recent", self)
        self._recent_proofs_menu.aboutToShow.connect(self._populate_recent_proofs_menu)
        file_menu.addMenu(self._recent_proofs_menu)
        file_menu.addSeparator()
        act_quit = QAction("Exit", self)
        act_quit.setShortcut("Ctrl+Q")
        act_quit.setStatusTip("Close the application")
        act_quit.triggered.connect(self.close)
        file_menu.addAction(act_quit)

        central_widget = QWidget()
        central_widget.setStyleSheet(
            f"QWidget {{ background-color: {config.COLORS['background']}; }}"
        )
        self.setCentralWidget(central_widget)

        main_layout = QHBoxLayout()
        main_layout.setSpacing(15)
        central_widget.setLayout(main_layout)

        # Left Panel: Proof Input (2/3 of width)
        proof_panel = QWidget()
        proof_panel.setStyleSheet(config.STYLES["panel"])
        proof_layout = QVBoxLayout()
        proof_layout.setSpacing(6)
        proof_panel.setLayout(proof_layout)

        # Proof input section
        proof_input_widget = QWidget()
        proof_input_widget.setStyleSheet(config.STYLES["input_widget"])
        proof_input_layout = QVBoxLayout()
        proof_input_layout.setSpacing(2)
        proof_input_widget.setLayout(proof_input_layout)

        # Premises section
        premises_label = QLabel("Premises:")
        premises_label.setStyleSheet(config.STYLES["section_label_sm"])
        proof_input_layout.addWidget(premises_label)

        # Container for premise fields
        self.premises_container = QVBoxLayout()
        proof_input_layout.addLayout(self.premises_container)

        # Add button for premises
        add_premise_button = QPushButton("+")
        add_premise_button.setFixedSize(*config.ADD_PREMISE_BUTTON_SIZE)
        add_premise_button.setToolTip("Add premise")
        add_premise_button.setStyleSheet(config.STYLES["round_success_button"])
        # Wrap: QPushButton.clicked emits bool; do not pass it to add_premise_field(focus_new=...)
        add_premise_button.clicked.connect(lambda: self.add_premise_field())
        proof_input_layout.addWidget(add_premise_button)

        # Inferred sentences section (scrollable so goal / check proof / right panel stay visible)
        inferred_label = QLabel("Inferred Sentences:")
        inferred_label.setStyleSheet(config.STYLES["section_label_sm"])
        proof_input_layout.addWidget(inferred_label)

        self._inferred_scroll_content = QWidget()
        self._inferred_scroll_content.setStyleSheet(
            f"QWidget {{ background-color: {config.COLORS['background_white']}; }}"
        )
        self.edit_fields_container = QVBoxLayout()
        self._inferred_scroll_content.setLayout(self.edit_fields_container)
        self.edit_fields_container.setContentsMargins(0, 0, 0, 0)
        self.edit_fields_container.setSpacing(0)

        self.inferred_scroll = self._proof_scroll_area(
            self._inferred_scroll_content, config.INFERRED_SECTION_SCROLL_MIN_HEIGHT
        )
        proof_input_layout.addWidget(self.inferred_scroll, 1)

        # Create check proof button first (but don't add to layout yet)
        check_proof_button = QPushButton("Check Goal")
        check_proof_button.setStyleSheet(config.STYLES["check_button_neutral"])
        check_proof_button.setFocusPolicy(Qt.StrongFocus)
        check_proof_button.clicked.connect(self.check_proof)
        self.check_proof_button = check_proof_button

        # Add initial proof lines using the new proof structure
        self.add_edit_field_new(focus_new=False)

        # Add initial premise field
        self.add_premise_field(focus_new=False)

        # Add buttons for new line and new subproof
        self.buttons_layout = QHBoxLayout()
        self.buttons_layout.setSpacing(8)
        
        # Add button to add more fields
        self.add_field_button = QPushButton("+")
        self.add_field_button.setFixedSize(*config.BUTTON_SIZE_LARGE)
        self.add_field_button.setToolTip(
            "New line after the last inferred sentence (above the goal)"
        )
        self.add_field_button.setStyleSheet(config.STYLES["add_button"])
        self.add_field_button.clicked.connect(self.add_edit_field_before_goal)
        self.buttons_layout.addWidget(self.add_field_button)
        
        # Add button for new subproof
        self.add_subproof_button = QPushButton("⊢")
        self.add_subproof_button.setFixedSize(*config.BUTTON_SIZE_LARGE)
        self.add_subproof_button.setToolTip("New subproof")
        self.add_subproof_button.setStyleSheet(config.STYLES["subproof_button"])
        self.add_subproof_button.clicked.connect(self.add_subproof_before_goal)
        self.buttons_layout.addWidget(self.add_subproof_button)
        
        # Add button for adding line in current subproof
        self.add_subproof_line_button = QPushButton("+")
        self.add_subproof_line_button.setFixedSize(*config.BUTTON_SIZE_LARGE)
        self.add_subproof_line_button.setToolTip("Add line in subproof")
        self.add_subproof_line_button.setStyleSheet(config.STYLES["add_button"])
        self.add_subproof_line_button.clicked.connect(self.add_subproof_line_at_focus)
        self.add_subproof_line_button.setVisible(False)  # Initially hidden
        self.buttons_layout.addWidget(self.add_subproof_line_button)
        
        # Add button for finishing subproof and adding line
        self.finish_subproof_line_button = QPushButton("⊣+")
        self.finish_subproof_line_button.setFixedSize(*config.BUTTON_SIZE_LARGE)
        self.finish_subproof_line_button.setToolTip("Finish subproof, add line")
        self.finish_subproof_line_button.setStyleSheet(config.STYLES["warning_round_button"])
        self.finish_subproof_line_button.clicked.connect(self.finish_subproof_add_line)
        self.finish_subproof_line_button.setVisible(False)  # Initially hidden
        self.buttons_layout.addWidget(self.finish_subproof_line_button)
        
        # Add button for creating nested subproof within current subproof
        self.add_nested_subproof_button = QPushButton("⊢")
        self.add_nested_subproof_button.setFixedSize(*config.BUTTON_SIZE_LARGE)
        self.add_nested_subproof_button.setToolTip("New nested subproof")
        self.add_nested_subproof_button.setStyleSheet(config.STYLES["subproof_button"])
        self.add_nested_subproof_button.clicked.connect(self.add_nested_subproof)
        self.add_nested_subproof_button.setVisible(False)  # Initially hidden
        self.buttons_layout.addWidget(self.add_nested_subproof_button)
        
        # Add button for finishing subproof and starting another
        self.finish_subproof_new_button = QPushButton("⊣⊢")
        self.finish_subproof_new_button.setFixedSize(*config.BUTTON_SIZE_LARGE)
        self.finish_subproof_new_button.setToolTip("Finish subproof, start another")
        self.finish_subproof_new_button.setStyleSheet(config.STYLES["danger_round_button"])
        self.finish_subproof_new_button.clicked.connect(self.finish_subproof_start_new)
        self.finish_subproof_new_button.setVisible(False)  # Initially hidden
        self.buttons_layout.addWidget(self.finish_subproof_new_button)
        
        proof_input_layout.addLayout(self.buttons_layout)
        proof_input_layout.addSpacing(config.GOAL_SECTION_TOP_SPACING)

        # Create goal field container (single row: G. | bar | statement | indicator | spacer)
        goal_widget = QWidget()
        goal_widget.setStyleSheet(config.STYLES["goal_widget"])
        goal_layout = QHBoxLayout()
        goal_layout.setSpacing(6)
        goal_layout.setContentsMargins(0, 0, 0, 0)
        goal_widget.setLayout(goal_layout)

        goal_label = QLabel("G.")
        goal_label.setFixedSize(*config.LINE_LABEL_SIZE)
        goal_label.setAlignment(Qt.Alignment(0x0004))
        goal_label.setStyleSheet(config.STYLES["line_label"])
        goal_layout.addWidget(goal_label)
        goal_layout.addWidget(self._create_fitch_vertical_bar())

        self.goal_field = FocusTrackingLineEdit(
            focus_callback=self.on_field_focus,
            ctrl_enter_callback=self._on_ctrl_enter_line_edit,
        )
        self.goal_field.setFocusPolicy(Qt.StrongFocus)
        self.goal_field.setPlaceholderText("Enter the goal statement to prove")
        self.goal_field.setStyleSheet(config.STYLES["goal_field"])
        self.goal_field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
        self.goal_field.textChanged.connect(lambda: self.convert_logical_symbols_generic(self.goal_field))
        goal_layout.addWidget(self.goal_field, 1)

        goal_symbol, goal_style = result_visual(PENDING_STATE)
        self.goal_result_label = ClickableResultLabel(goal_symbol)
        self.goal_result_label.setFixedSize(*config.RESULT_LABEL_SIZE)
        self.goal_result_label.setAlignment(Qt.Alignment(0x0004))
        self.goal_result_label.setStyleSheet(goal_style)
        self.goal_result_label.clicked.connect(self.evaluate_goal_only)
        goal_layout.addWidget(self.goal_result_label)

        goal_clear_spacer = QWidget()
        goal_clear_spacer.setFixedSize(*config.BUTTON_SIZE_MEDIUM)
        goal_layout.addWidget(goal_clear_spacer)

        # Add goal widget to layout
        proof_input_layout.addWidget(goal_widget)

        # Add check proof button to layout
        proof_input_layout.addWidget(check_proof_button)

        proof_layout.addWidget(proof_input_widget, 1)

        # Add proof panel to main layout (2/3 of width)
        main_layout.addWidget(proof_panel, 2)

        # Right Panel: Logic Palette (1/3 of width)
        logic_panel = QWidget()
        logic_panel.setObjectName("LogicPanelSidebar")
        logic_panel.setStyleSheet(config.STYLES["panel_sidebar"])
        logic_panel.setMinimumWidth(config.LOGIC_PANEL_MIN_WIDTH)
        self.right_layout = QVBoxLayout()
        self.right_layout.setSpacing(8)
        logic_panel.setLayout(self.right_layout)

        # Fitch rules section (scrollable)
        rules_inner = QWidget()
        rules_inner.setStyleSheet(config.STYLES["input_widget"])
        rules_layout = QVBoxLayout()
        rules_inner.setLayout(rules_layout)

        rules_label = QLabel("Fitch Rules:")
        rules_label.setStyleSheet(config.STYLES["section_label_md"])
        rules_layout.addWidget(rules_label)

        # Create rule buttons in a grid layout
        rules_grid = QGridLayout()
        rules_layout.addLayout(rules_grid)

        # Common Fitch rules
        fitch_rules = [
            "∧I", "∧E", "∨I", "∨E", "→I", "→E",
            "↔I", "↔E",
            "¬I", "¬E", "⊥I", "⊥E", "∀I", "∀E",
            "∃I", "∃E", "=I", "=E", "R",
        ]

        # Create buttons in a 3-column grid
        for i, rule in enumerate(fitch_rules):
            row = i // 3
            col = i % 3
            button = QPushButton(rule)
            button.setStyleSheet(config.STYLES["rule_button"])
            if rule == "R":
                button.setToolTip("Reiteration — repeat an earlier sentence, e.g. R1")
            if rule == "∧I":
                button.setToolTip("Conjunction introduction — conclusion is A ∧ B; cite both lines, e.g. ∧I1,2")
            if rule == "∧E":
                button.setToolTip("Conjunction elimination — from A ∧ B infer one conjunct; cite the conjunction, e.g. ∧E1")
            if rule == "→I":
                button.setToolTip(
                    "Implication introduction — after a subproof that assumes A and contains B, "
                    "conclude A→B on the next line; use →I with no line cites (the checker uses the "
                    "subproof that ends on the line above)."
                )
            if rule == "→E":
                button.setToolTip(
                    "Implication elimination (modus ponens) — from A→B and A infer B; cite both lines "
                    "in any order, e.g. →E1,2"
                )
            if rule == "∨I":
                button.setToolTip(
                    "Disjunction introduction — from A infer A∨B or B∨A; cite the line that matches "
                    "one disjunct of your conclusion, e.g. ∨I1"
                )
            if rule == "∨E":
                button.setToolTip(
                    "Disjunction elimination — cite the disjunction, then one subproof "
                    "range per disjunct, e.g. ∨E 1,2-3,4-5 (or OR Elim, 1, 2-3, 4-5)"
                )
            if rule == "↔I":
                button.setToolTip(
                    "Biconditional introduction — cite two subproof ranges, one showing "
                    "P⇒Q and the other Q⇒P, e.g. ↔I 1-4,5-6"
                )
            if rule == "↔E":
                button.setToolTip(
                    "Biconditional elimination — cite the biconditional and one side, "
                    "infer the other side, e.g. ↔E 1,2"
                )
            if rule == "=I":
                button.setToolTip(
                    "Equality introduction (reflexivity) — conclude t=t for any term t; use =I with "
                    "no line cites, e.g. =I"
                )
            if rule == "=E":
                button.setToolTip(
                    "Equality elimination — substitute one side of the second identity "
                    "for the other in the first sentence (predicate or identity, e.g. "
                    "a=b and b=c gives a=c); cite first line then identity, e.g. =E1,2"
                )
            if rule == "¬I":
                button.setToolTip(
                    "Negation introduction — cite the subproof from its assumption through ⊥, "
                    "e.g. ¬I 2-9; the conclusion is ¬φ where φ is that assumption (or A if the "
                    "assumption was ¬A)."
                )
            if rule == "¬E":
                button.setToolTip(
                    "Negation elimination (double negation) — from ¬¬P infer P; cite the "
                    "double-negated line, e.g. ¬E1"
                )
            if rule == "⊥I":
                button.setToolTip(
                    "Contradiction introduction — from P and ¬P infer ⊥; cite both lines, e.g. ⊥I1,2"
                )
            if rule == "⊥E":
                button.setToolTip(
                    "Contradiction elimination (ex falso) — from ⊥ infer any sentence; "
                    "cite the ⊥ line, e.g. ⊥E1"
                )
            if rule == "∀I":
                button.setToolTip(
                    "Universal introduction — set a fresh name (a-f) on the subproof start. Ordinary: leave the "
                    "assumption field blank, prove φ(c), conclude ∀v φ(v). General conditional: put the antecedent "
                    "P(c) on the same line as the fresh name, prove Q(c) inside the subproof, conclude ∀v(P(v)→Q(v)); "
                    "cite the subproof range (e.g. ∀I 3-9). Blank fresh-name when the subproof is not for ∀I."
                )
            if rule == "∀E":
                button.setToolTip(
                    "Universal elimination — from ∀v φ (outermost ∀; v must be t-z, optional digits) infer φ "
                    "with every free v replaced by one name (constants a-f or n1, n2, ...); variables are not "
                    "allowed as instances. Cite only the universal line, e.g. ∀E1 or @E1 (@ for ∀ in formulas)."
                )
            if rule == "∃I":
                button.setToolTip(
                    "Existential introduction — from a formula with a name (a-f, n1, n2, ...) infer "
                    "∃v with that name generalized to v (t-z, optional digits) in the matrix; cite the "
                    "instance line only, e.g. ∃I1 or €I1 (€ for ∃ in formulas)."
                )
            if rule == "∃E":
                button.setToolTip(
                    "Existential elimination — cite the existential line and one subproof range, "
                    "e.g. ∃E 3,4-10. The subproof must start with an instance of the existential "
                    "matrix using a fresh name (set in the dropdown), end with the same conclusion, "
                    "and that fresh name must not occur outside the subproof nor in the conclusion."
                )
            button.clicked.connect(lambda checked, r=rule: self.insert_rule(r))
            rules_grid.addWidget(button, row, col)

        rules_scroll = self._proof_scroll_area(
            rules_inner, config.PALETTE_RULES_SCROLL_MIN_HEIGHT
        )
        self.right_layout.addWidget(rules_scroll, 1)

        # Logical operators section (scrollable)
        operators_inner = QWidget()
        operators_inner.setStyleSheet(config.STYLES["input_widget"])
        operators_layout = QVBoxLayout()
        operators_inner.setLayout(operators_layout)

        logical_operators_label = QLabel("Logical Operators:")
        logical_operators_label.setStyleSheet(config.STYLES["section_label_md"])
        logical_operators_label.setToolTip(
            "Symbols for connectives, quantifiers, contradiction (⊥), and equality. "
            "Click a button to insert, or type the ASCII shortcut in a sentence field—"
            "shortcuts convert to symbols as you edit (see each button’s tooltip)."
        )
        operators_layout.addWidget(logical_operators_label)

        logical_grid = QGridLayout()
        operators_layout.addLayout(logical_grid)

        logical_operators = ['∧', '∨', '¬', '→', '↔', '∀', '∃', '⊥', '=']
        operator_map = {'∧': '&', '∨': '|', '¬': '!', '→': '->', '↔': '<->', '∀': '@', '∃': '€', '⊥': '⊥', '=': '='}
        # Shortcuts match convert_logical_symbols_generic (typed text is replaced on change).
        operator_tooltips = {
            '∧': "Conjunction (∧)\nShortcut: &",
            '∨': "Disjunction (∨)\nShortcut: |",
            '¬': "Negation (¬)\nShortcut: !",
            '→': "Implication (→)\nShortcut: ->",
            '↔': "Biconditional (↔)\nShortcut: <->",
            '∀': "Universal quantifier (∀)\nShortcut: @\nBind only t, u, v, w, x, y, z (optional digits).",
            '∃': "Existential quantifier (∃)\nShortcut: €\nBind only t, u, v, w, x, y, z (optional digits).",
            '⊥': "Contradiction (⊥)\nShortcut: X (capital X)",
            '=': "Equality (=)\nShortcut: =",
        }
        for i, operator in enumerate(logical_operators):
            row = i // 3
            col = i % 3
            button = QPushButton(operator)
            button.setStyleSheet(config.STYLES["logic_button"])
            button.setToolTip(operator_tooltips[operator])
            button.clicked.connect(lambda checked, op=operator_map[operator]: self.insert_operator(op))
            logical_grid.addWidget(button, row, col)

        operators_scroll = self._proof_scroll_area(
            operators_inner, config.PALETTE_OPERATORS_SCROLL_MIN_HEIGHT
        )
        self.right_layout.addWidget(operators_scroll, 1)

        # Predicates section (scrollable)
        predicates_inner = QWidget()
        predicates_inner.setStyleSheet(config.STYLES["input_widget"])
        predicates_layout = QVBoxLayout()
        predicates_inner.setLayout(predicates_layout)

        predicate_buttons_label = QLabel("Predicates:")
        predicate_buttons_label.setStyleSheet(config.STYLES["section_label_md"])
        predicates_layout.addWidget(predicate_buttons_label)

        # Create predicate buttons in a grid layout
        predicate_grid = QGridLayout()
        predicates_layout.addLayout(predicate_grid)

        # Get UI-visible predicates from the centralized registry
        predicates = predicate_registry.get_palette_predicates()

        # Create buttons in a 2-column grid
        for i, (predicate, arity) in enumerate(predicates.items()):
            row = i // 2
            col = i % 2
            button = QPushButton(predicate)
            button.setStyleSheet(config.STYLES["predicate_button"])
            button.clicked.connect(lambda checked, p=predicate: self.insert_predicate(p))
            predicate_grid.addWidget(button, row, col)

        predicates_scroll = self._proof_scroll_area(
            predicates_inner, config.PALETTE_PREDICATES_SCROLL_MIN_HEIGHT
        )
        self.right_layout.addWidget(predicates_scroll, 1)

        # Add logic panel to main layout (1/3 of width)
        main_layout.addWidget(logic_panel, 1)

        # Set initial tab order
        self.update_tab_order()

        # Initialize parser used by the input helpers
        self.parser = PredicateParser()

        # Set initial focus to the first input field
        if self.edit_fields:
            self.edit_fields[0].setFocus()

    def add_subproof(self, insert_after_index=None):
        """Add a new subproof with indentation"""
        if len(self.edit_fields) < self.max_fields:
            # Determine where to insert the new field
            if insert_after_index is None:
                # Insert at the end
                insert_position = len(self.edit_fields)
            else:
                # Insert after the specified index
                insert_position = insert_after_index + 1
            
            # Create horizontal layout for this field
            row_layout = QHBoxLayout()
            row_layout.setSpacing(6)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            # Create line number label - start after premises
            # Calculate the correct line number based on where this will be inserted
            line_number = len(self.premise_fields) + insert_position + 1
            line_label = QLabel(f"{line_number}.")
            line_label.setFixedSize(*config.LINE_LABEL_SIZE)
            line_label.setAlignment(Qt.Alignment(0x0004))
            line_label.setStyleSheet(config.STYLES["subproof_line_label"])
            row_layout.addWidget(line_label)
            row_layout.addWidget(self._create_fitch_vertical_bar())
            
            # Add indentation spacer for subproof
            spacer = QWidget()
            spacer.setFixedWidth(config.INDENTATION_WIDTH * (self.current_subproof_level + 1))
            self._apply_subproof_indent_spacer_style(spacer)
            row_layout.addWidget(spacer)
            
            # Create edit field using FocusTrackingLineEdit
            field = FocusTrackingLineEdit(
                focus_callback=self.on_field_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            field.setFocusPolicy(Qt.StrongFocus)
            field.setPlaceholderText(f"Line {line_number}: Enter subproof statement")
            field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            field.setStyleSheet(config.STYLES["proof_statement_field"])
            field.textChanged.connect(lambda: self.convert_logical_symbols_generic(field))
            row_layout.addWidget(field, 1)
            
            # Create justification field
            justification_field = FocusTrackingLineEdit(
                focus_callback=self.on_justification_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            justification_field.setFixedWidth(config.JUSTIFICATION_FIELD_WIDTH)
            justification_field.setPlaceholderText("Rule")
            justification_field.setStyleSheet(config.STYLES["justification_field"])
            justification_field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            justification_field.textChanged.connect(lambda: self.convert_logical_symbols_generic(justification_field))
            row_layout.addWidget(justification_field)
            
            # Create result label (status indicator) before remove button to align with goal row
            result_symbol, result_style = result_visual(PENDING_STATE)
            result_label = ClickableResultLabel(result_symbol)
            result_label.setFixedSize(*config.RESULT_LABEL_SIZE)
            result_label.setAlignment(Qt.Alignment(0x0004))
            result_label.setStyleSheet(result_style)
            result_label.clicked.connect(
                lambda f=field: self._evaluate_line_for_statement_field(f)
            )
            row_layout.addWidget(result_label)
            
            # Create clear button for this field
            clear_button = QPushButton("X")
            clear_button.setFixedSize(*config.BUTTON_SIZE_MEDIUM)
            clear_button.setStyleSheet(config.STYLES["clear_button"])
            clear_button.setToolTip("Remove inferred sentence")
            row_layout.addWidget(clear_button)
            
            # Insert the new field at the specified position
            self.edit_fields.insert(insert_position, field)
            self.justification_fields.insert(insert_position, justification_field)
            self.result_labels.insert(insert_position, result_label)
            
            # Insert the layout at the correct position in the container
            self.edit_fields_container.insertLayout(insert_position, row_layout)
            
            # Now set the clear button callback to remove the entire line
            clear_button.clicked.connect(lambda: self.remove_edit_line(field, justification_field, result_label, row_layout))
            
            # Track this as a subproof line
            self.subproof_levels.append(insert_position)  # Store the index of this line
            self.current_subproof_level += 1
            
            # Update line numbers for fields after the insertion
            self.update_line_numbers_after_insertion(insert_position)
            
            # Update button visibility
            self.update_subproof_buttons()
            
            # Update tab order
            self.update_tab_order()
            
            # Enable/disable add button based on field count
            self.update_add_button_state()

    def add_edit_field(self, insert_after_index=None):
        """Add a new edit field and result label to the layout"""
        if len(self.edit_fields) < self.max_fields:
            # Determine where to insert the new field
            if insert_after_index is None:
                # Insert at the end
                insert_position = len(self.edit_fields)
            else:
                # Insert after the specified index
                insert_position = insert_after_index + 1
            
            # Create horizontal layout for this field
            row_layout = QHBoxLayout()
            row_layout.setSpacing(6)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            # Create line number label - start after premises
            # Calculate the correct line number based on where this will be inserted
            line_number = len(self.premise_fields) + insert_position + 1
            line_label = QLabel(f"{line_number}.")
            line_label.setFixedSize(*config.LINE_LABEL_SIZE)
            line_label.setAlignment(Qt.Alignment(0x0004))
            line_label.setStyleSheet(config.STYLES["line_label_inferred"])
            row_layout.addWidget(line_label)
            row_layout.addWidget(self._create_fitch_vertical_bar())
            
            # Add indentation if we're in a subproof
            if self.current_subproof_level > 0:
                spacer = QWidget()
                spacer.setFixedWidth(config.INDENTATION_WIDTH * self.current_subproof_level)
                self._apply_subproof_indent_spacer_style(spacer)
                row_layout.addWidget(spacer)
            
            # Create edit field using FocusTrackingLineEdit
            field = FocusTrackingLineEdit(
                focus_callback=self.on_field_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            field.setFocusPolicy(Qt.StrongFocus)
            field.setPlaceholderText(f"Line {line_number}: Enter statement")
            field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            field.setStyleSheet(config.STYLES["proof_statement_field"])
            field.textChanged.connect(lambda: self.convert_logical_symbols_generic(field))
            row_layout.addWidget(field, 1)
            self.edit_fields.append(field)
            
            # Create justification field
            justification_field = FocusTrackingLineEdit(
                focus_callback=self.on_justification_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            justification_field.setFixedWidth(config.JUSTIFICATION_FIELD_WIDTH)
            justification_field.setPlaceholderText("Rule")
            justification_field.setStyleSheet(config.STYLES["justification_field"])
            justification_field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            justification_field.textChanged.connect(lambda: self.convert_logical_symbols_generic(justification_field))
            row_layout.addWidget(justification_field)
            self.justification_fields.append(justification_field)
            
            # Create result label (status indicator) before remove button to align with goal row
            result_symbol, result_style = result_visual(PENDING_STATE)
            result_label = ClickableResultLabel(result_symbol)
            result_label.setFixedSize(*config.RESULT_LABEL_SIZE)
            result_label.setAlignment(Qt.Alignment(0x0004))
            result_label.setStyleSheet(result_style)
            result_label.clicked.connect(
                lambda f=field: self._evaluate_line_for_statement_field(f)
            )
            row_layout.addWidget(result_label)
            
            # Create clear button for this field
            clear_button = QPushButton("X")
            clear_button.setFixedSize(*config.BUTTON_SIZE_MEDIUM)
            clear_button.setStyleSheet(config.STYLES["clear_button"])
            clear_button.setToolTip("Remove inferred sentence")
            row_layout.addWidget(clear_button)
            
            # Insert the new field at the specified position
            self.edit_fields.insert(insert_position, field)
            self.justification_fields.insert(insert_position, justification_field)
            self.result_labels.insert(insert_position, result_label)
            
            # Insert the layout at the correct position in the container
            self.edit_fields_container.insertLayout(insert_position, row_layout)
            
            # Now set the clear button callback to remove the entire line
            clear_button.clicked.connect(lambda: self.remove_edit_line(field, justification_field, result_label, row_layout))
            
            # Update line numbers for fields after the insertion
            self.update_line_numbers_after_insertion(insert_position)
            
            # Update tab order
            self.update_tab_order()
            
            # Enable/disable add button based on field count
            self.update_add_button_state()
            
            # Update subproof button visibility (only if buttons exist)
            if hasattr(self, 'add_field_button'):
                self.update_subproof_buttons()

    def get_focused_edit_field_index(self):
        """Index in self.edit_fields for the focused inferred/premise statement field, or None."""
        for i, field in enumerate(self.edit_fields):
            if field.hasFocus():
                return i
        return None

    def _anchor_line_for_statement_field(self, field):
        """Map a statement QLineEdit to its ProofLine (not edit_fields index)."""
        if field is None:
            return None
        return self._proof_line_for_statement_field(field)

    def _trailing_proof_line(self):
        """Last inferred line in the proof — anchor for toolbar actions above the goal."""
        return self.proof.lines[-1] if self.proof.lines else None

    def _append_line_at_proof_end(self):
        """Append a new inferred line after the last proof line, in that line's scope.

        Position is ALWAYS the very bottom (just above the goal) and is completely
        independent of which sentence field currently has focus. This is what every
        bottom-toolbar line-adding button uses, so repeated presses never redirect
        insertion to the previously focused intermediate line.
        """
        if not self.proof.lines:
            return self.add_edit_field_new()
        last_idx = len(self.proof.lines) - 1
        scope = self._line_innermost_scope(self.proof.lines[last_idx])
        return self._insert_at_proof_index(last_idx, target_subproof=scope)

    def add_edit_field_before_goal(self):
        """Toolbar + (top-level context): append a new line at the very end of the proof."""
        self._append_line_at_proof_end()

    def _subproof_last_flat_index(self, subproof):
        """Largest index in proof.lines belonging to `subproof` (its header or any nested line)."""
        if subproof is None:
            return -1
        members = {id(line) for line in subproof.get_all_lines()}
        if subproof.start_line is not None:
            members.add(id(subproof.start_line))
        last = -1
        for i, line in enumerate(self.proof.lines):
            if id(line) in members:
                last = i
        return last

    def add_edit_field_at_focus(self):
        """Add a new edit field after the currently focused field (legacy / internal)."""
        anchor = None
        idx = self.get_focused_edit_field_index()
        if idx is not None and idx < len(self.edit_fields):
            anchor = self._anchor_line_for_statement_field(self.edit_fields[idx])
        elif self.last_focused_field is not None:
            anchor = self._anchor_line_for_statement_field(self.last_focused_field)
        if anchor is None and self.proof.lines:
            anchor = self._trailing_proof_line()

        if anchor is not None:
            self._insert_inferred_after_anchor(
                anchor, self._line_innermost_scope(anchor)
            )
        else:
            self.add_edit_field_new()

    def add_edit_field_new(self, insert_after_line=None, focus_new=True):
        """Add a new inferred line using the proof structure"""
        if len(self.proof.lines) < self.max_fields:
            # Create the proof line
            line = self.proof.add_line("", "", insert_after_line)
            insert_pos = self.proof.lines.index(line)

            # Create UI for the line
            ui = self.create_ui_for_proof_line(
                line, insert_position=insert_pos, defer_inferred_row_layout=True
            )

            # Update line numbers in UI
            self.proof.renumber_lines()
            self.update_all_ui_line_numbers()
            self.refresh_inferred_section_layout()

            # Update button visibility
            if hasattr(self, 'add_field_button'):
                self.update_subproof_buttons()

            # Update tab order
            self.update_tab_order()

            self.update_add_button_state()

            if focus_new:
                self._focus_statement_field(ui.get("field"))

            return line

    def add_subproof_before_goal(self):
        """Start a new subproof after the last inferred line (toolbar ⊢ above goal)."""
        print("[Subproof/UI] Button pressed: New subproof (⊢)")
        anchor = self._trailing_proof_line()
        if anchor is not None:
            self.add_subproof_new(
                insert_after_line=anchor.line_number,
                parent_subproof=self._line_innermost_scope(anchor),
            )
        else:
            self.add_subproof_new(parent_subproof=None)

    def add_subproof_at_focus(self):
        """Add a new subproof after the currently focused field."""
        print("[Subproof/UI] Button pressed: New subproof at focus (⊢)")
        anchor = None
        idx = self.get_focused_edit_field_index()
        if idx is not None and idx < len(self.edit_fields):
            anchor = self._anchor_line_for_statement_field(self.edit_fields[idx])
        elif self.last_focused_field is not None:
            anchor = self._anchor_line_for_statement_field(self.last_focused_field)
        if anchor is None and self.proof.lines:
            anchor = self._trailing_proof_line()

        if anchor is not None:
            self.add_subproof_new(
                insert_after_line=anchor.line_number,
                parent_subproof=self._line_innermost_scope(anchor),
            )
        else:
            self.add_subproof_new(parent_subproof=None)

    def add_subproof_new(self, insert_after_line=None, parent_subproof="auto"):
        """Add a new subproof using the proof structure"""
        print(
            f"[Subproof/UI] add_subproof_new(insert_after_line={insert_after_line}, "
            f"parent_subproof={'auto' if parent_subproof == 'auto' else 'explicit'})"
        )
        if len(self.proof.lines) < self.max_fields:
            # Create the subproof
            line, subproof = self.proof.start_subproof(
                "", "", insert_after_line, parent_subproof=parent_subproof
            )
            insert_pos = self.proof.lines.index(line)

            # Create UI for the subproof start line
            ui = self.create_ui_for_proof_line(
                line, insert_position=insert_pos, defer_inferred_row_layout=True
            )

            # Update line numbers in UI
            self.proof.renumber_lines()
            self.update_all_ui_line_numbers()
            self.refresh_inferred_section_layout()

            # Update button visibility
            if hasattr(self, 'add_field_button'):
                self.update_subproof_buttons()

            # Update tab order
            self.update_tab_order()

            self._focus_statement_field(ui.get("field"))

            return line, subproof

    def add_subproof_line_at_focus(self):
        """Toolbar + shown while inside a subproof: append at the very end of the proof.

        Position is the absolute bottom (above the goal), independent of focus, so repeated
        presses never insert after the previously focused intermediate line. Use the hover
        '+' strip between rows for precise placement inside a specific subproof.
        """
        print("[Subproof/UI] Button pressed: Add line in subproof (+)")
        self._append_line_at_proof_end()

    def add_subproof_line_new(self, insert_after_line=None):
        """Compatibility wrapper: insert after cited line in that line's innermost scope."""
        anchor = self.get_line_by_number(insert_after_line) if insert_after_line else None
        if anchor is None:
            return None
        return self._insert_inferred_after_anchor(
            anchor, self._line_innermost_scope(anchor)
        )

    def update_line_numbers_after_insertion(self, insert_position):
        """Update line numbers for fields after an insertion"""
        # Check if edit_fields_container exists and is valid
        if not hasattr(self, 'edit_fields_container'):
            return
        container = self.edit_fields_container
        if container is None:
            return
            
        # Get all layouts in the edit fields container
        container_count = container.count()
        for i in range(container_count):
            item = container.itemAt(i)
            if item is None:
                continue
            layout = item.layout()
            if layout is None:
                continue
                
            # Find the line label - it could be at index 0 (no indentation) or index 1 (with indentation)
            line_label = None
            if layout.count() > 0:
                # Check if first widget is a spacer (indentation)
                first_widget = layout.itemAt(0).widget()
                if first_widget and hasattr(first_widget, 'styleSheet') and 'background-color: transparent' in first_widget.styleSheet():
                    # First widget is a spacer, so line label is at index 1
                    if layout.count() > 1:
                        line_label_item = layout.itemAt(1)
                        if line_label_item and line_label_item.widget():
                            line_label = line_label_item.widget()
                else:
                    # First widget is the line label (no indentation)
                    line_label_item = layout.itemAt(0)
                    if line_label_item and line_label_item.widget():
                        line_label = line_label_item.widget()
            
            if line_label and isinstance(line_label, QLabel):
                # Calculate new line number
                new_line_number = len(self.premise_fields) + i + 1
                line_label.setText(f"{new_line_number}.")
                
                # Find the corresponding edit field and update its placeholder
                if i < len(self.edit_fields):
                    edit_field = self.edit_fields[i]
                    edit_field.setPlaceholderText(f"Line {new_line_number}: Enter statement")

    def update_inferred_numbering(self):
        """Update the numbering of all inferred sentences after premise changes"""
        # Check if edit_fields_container exists and is valid
        if not hasattr(self, 'edit_fields_container'):
            return
        container = self.edit_fields_container
        if container is None:
            return
            
        # Get all layouts in the edit fields container
        container_count = container.count()
        for i in range(container_count):
            item = container.itemAt(i)
            if item is None:
                continue
            layout = item.layout()
            if layout is None:
                continue
                
            # The first widget in the row layout should be the line label
            if layout.count() > 0:
                line_label_item = layout.itemAt(0)
                if line_label_item is None:
                    continue
                widget = line_label_item.widget()
                if widget is None:
                    continue
                    
                if isinstance(widget, QLabel):
                    # Calculate new line number
                    new_line_number = len(self.premise_fields) + i + 1
                    widget.setText(f"{new_line_number}.")
                    
                    # Find the corresponding edit field and update its placeholder
                    if i < len(self.edit_fields):
                        edit_field = self.edit_fields[i]
                        edit_field.setPlaceholderText(f"Line {new_line_number}: Enter statement")

    def update_premise_numbering(self):
        """Update the numbering of all premise lines after premise changes"""
        # Check if premises_container exists and is valid
        if not hasattr(self, 'premises_container'):
            return
        container = self.premises_container
        if container is None:
            return
            
        # Get all layouts in the premises container
        container_count = container.count()
        for i in range(container_count):
            item = container.itemAt(i)
            if item is None:
                continue
            layout = item.layout()
            if layout is None:
                continue
                
            # The first widget in the row layout should be the line label
            if layout.count() > 0:
                line_label_item = layout.itemAt(0)
                if line_label_item is None:
                    continue
                widget = line_label_item.widget()
                if widget is None:
                    continue
                    
                if isinstance(widget, QLabel):
                    # Calculate new line number
                    new_line_number = i + 1
                    widget.setText(f"{new_line_number}.")
                    
                    # Find the corresponding premise field and update its placeholder
                    if i < len(self.premise_fields):
                        premise_field = self.premise_fields[i]
                        premise_field.setPlaceholderText(f"Line {new_line_number}: Enter premise")

    def add_premise_field(self, focus_new=True):
        """Add a new premise field and result label to the layout"""
        if len(self.premise_fields) < self.max_fields:
            # Create the proof line
            premise_line = self.proof.add_premise("")
            
            # Create UI for the premise line
            ui = self.create_ui_for_proof_line(premise_line)
            
            # Update line numbers in UI
            self.proof.renumber_lines()
            self.update_all_ui_line_numbers()
            
            # Update tab order
            self.update_tab_order()
            
            # Enable/disable add button based on field count
            self.update_add_premise_button_state()
            
            if focus_new:
                self._focus_statement_field(ui.get("field"))
            
            return premise_line

    def _focus_statement_field(self, field):
        """Move keyboard focus to a statement field after layout/tab-order updates."""
        if field is None:
            return
        QtCore.QTimer.singleShot(0, lambda f=field: f.setFocus())

    def on_field_focus(self, field, event):
        """Track which field has focus"""
        self.last_focused_field = field
        if hasattr(self, "add_field_button"):
            self.update_subproof_buttons()

    def on_justification_focus(self, field, event):
        """Track which justification field has focus"""
        self.last_focused_justification = field
        line = self._proof_line_for_ui_field(field)
        if line is not None:
            stmt = self._get_line_ui(line).get("field")
            if stmt is not None:
                self.last_focused_field = stmt
        if hasattr(self, "add_field_button"):
            self.update_subproof_buttons()

    def get_focused_field_index(self):
        """Get the index of the currently focused field, or None if no field is focused"""
        # Check edit fields first
        for i, field in enumerate(self.edit_fields):
            if field.hasFocus():
                return i
        
        # Check premise fields
        for i, field in enumerate(self.premise_fields):
            if field.hasFocus():
                return i
        
        # No field is focused
        return None

    _CONTRADICTION_X_RE = re.compile(
        r"(?<![A-Za-z0-9_(])X(?![A-Za-z0-9_)])"
    )

    def convert_logical_symbols_generic(self, edit_field):
        """Generic logical symbol converter for any edit field"""
        text = edit_field.text()
        if (
            "|" in text
            or "&" in text
            or "!" in text
            or "->" in text
            or "<->" in text
            or "@" in text
            or "€" in text
            or self._CONTRADICTION_X_RE.search(text)
        ):
            cursor_pos = edit_field.cursorPosition()
            converted_text, new_cursor = text_processor.convert_logical_symbols_with_cursor(
                text, cursor_pos
            )
            converted_text, new_cursor = apply_regex_replacement_with_cursor(
                converted_text,
                new_cursor,
                self._CONTRADICTION_X_RE,
                "⊥",
            )
            if converted_text != text:
                # Temporarily disconnect the signal to prevent recursion
                edit_field.textChanged.disconnect()
                edit_field.setText(converted_text)
                edit_field.setCursorPosition(new_cursor)
                # Reconnect the signal
                edit_field.textChanged.connect(
                    lambda: self.convert_logical_symbols_generic(edit_field)
                )

    def clear_edit_field_content(self, edit_field, result_label):
        """Clear the content of a specific edit field and reset its result label"""
        edit_field.clear()
        self.update_result_label(result_label, None, is_error=True)

    def clear_premise_field_content(self, edit_field):
        """Clear the content of a specific premise field and remove it from the list"""
        edit_field.clear()
        # Remove the field from the premise_fields list
        if edit_field in self.premise_fields:
            self.premise_fields.remove(edit_field)
            # Update numbering of inferred sentences
            self.update_inferred_numbering()

    def remove_edit_line(self, edit_field, justification_field, result_label, row_layout):
        """Remove an entire edit line and renumber remaining lines"""
        # Find the index of this edit field
        if edit_field in self.edit_fields:
            index = self.edit_fields.index(edit_field)
            
            # Remove from lists
            self.edit_fields.pop(index)
            if justification_field in self.justification_fields:
                self.justification_fields.pop(index)
            if result_label in self.result_labels:
                self.result_labels.pop(index)
            
            # Remove all widgets from the row layout
            while row_layout.count() > 0:
                item = row_layout.takeAt(0)
                if item is not None and item.widget() is not None:
                    item.widget().deleteLater()
            
            # Remove the row layout from the container
            if hasattr(self, 'edit_fields_container') and self.edit_fields_container is not None:
                # Find and remove the row layout from the container
                for i in range(self.edit_fields_container.count()):
                    item = self.edit_fields_container.itemAt(i)
                    if item is not None and item.layout() == row_layout:
                        self.edit_fields_container.removeItem(item)
                        break
            
            # Update subproof tracking if this was a subproof line
            if index in self.subproof_levels:
                self.subproof_levels.remove(index)
                # Adjust indices for lines after the removed line
                self.subproof_levels = [i if i < index else i - 1 for i in self.subproof_levels]
                # Recalculate current subproof level
                self.current_subproof_level = len(self.subproof_levels)
            
            # Update numbering of all remaining inferred lines
            self.update_inferred_numbering()
            
            # Update tab order
            self.update_tab_order()
            
            # Enable/disable add button based on field count
            self.update_add_button_state()
            
            # Update subproof button visibility (only if buttons exist)
            if hasattr(self, 'add_field_button'):
                self.update_subproof_buttons()

    def remove_premise_line(self, premise_field, row_layout):
        """Remove an entire premise line and renumber remaining lines"""
        # Find the index of this premise field
        if premise_field in self.premise_fields:
            index = self.premise_fields.index(premise_field)
            
            # Remove from list
            self.premise_fields.pop(index)
            
            # Remove all widgets from the row layout
            while row_layout.count() > 0:
                item = row_layout.takeAt(0)
                if item is not None and item.widget() is not None:
                    item.widget().deleteLater()
            
            # Remove the row layout from the container
            if hasattr(self, 'premises_container') and self.premises_container is not None:
                # Find and remove the row layout from the container
                for i in range(self.premises_container.count()):
                    item = self.premises_container.itemAt(i)
                    if item is not None and item.layout() == row_layout:
                        self.premises_container.removeItem(item)
                        break
            
            # Update numbering of all remaining premise lines
            self.update_premise_numbering()
            
            # Update numbering of inferred sentences
            self.update_inferred_numbering()
            
            # Update tab order
            self.update_tab_order()
            
            # Enable/disable add button based on field count
            self.update_add_premise_button_state()

    def update_add_button_state(self):
        """Enable/disable add button based on field count"""
        # Check if edit_fields_container exists and is valid
        if not hasattr(self, 'edit_fields_container') or self.edit_fields_container is None:
            return
            
        # Find the add button (it's the button before the check proof button)
        for i in reversed(range(self.edit_fields_container.count())):
            item = self.edit_fields_container.itemAt(i)
            if item is not None:
                widget = item.widget()
                if isinstance(widget, QPushButton) and widget.text() == "+":
                    widget.setEnabled(len(self.edit_fields) < self.max_fields)
                    break

    def update_add_premise_button_state(self):
        """Enable/disable add button based on field count"""
        # Check if premises_container exists and is valid
        if not hasattr(self, 'premises_container') or self.premises_container is None:
            return
            
        # Find the add button (it's the button before the check proof button)
        for i in reversed(range(self.premises_container.count())):
            item = self.premises_container.itemAt(i)
            if item is not None:
                widget = item.widget()
                if isinstance(widget, QPushButton) and widget.text() == "+":
                    widget.setEnabled(len(self.premise_fields) < self.max_fields)
                    break

    def _anchor_is_inside_subproof_body(self, line):
        """True when the focused line is part of a subproof body (not a top-level sentence)."""
        if line is None:
            return False
        if line.line_type == "subproof_start":
            return True
        if line.parent_subproof is None:
            return False
        return line in line.parent_subproof.lines

    def update_subproof_buttons(self):
        """Show top-toolbar actions based on active inferred-line scope."""
        anchor = self._toolbar_anchor_line()
        if not self._anchor_is_inside_subproof_body(anchor):
            self.add_field_button.setVisible(True)
            self.add_subproof_button.setVisible(True)
            self.add_subproof_line_button.setVisible(False)
            self.add_nested_subproof_button.setVisible(False)
            self.finish_subproof_line_button.setVisible(False)
            self.finish_subproof_new_button.setVisible(False)
            return
        # Subproof context: expose the four subproof-level actions.
        self.add_field_button.setVisible(False)
        self.add_subproof_button.setVisible(False)
        self.add_subproof_line_button.setVisible(True)      # add within subproof
        self.finish_subproof_line_button.setVisible(True)   # add at parent level
        self.finish_subproof_new_button.setVisible(True)    # sibling subproof
        self.add_nested_subproof_button.setVisible(True)    # nested subproof

    def finish_subproof_add_line(self):
        """Add a line at the parent level, after the whole active subproof."""
        print("[Subproof/UI] Button pressed: Finish subproof, add line (⊣+)")
        anchor = self._toolbar_anchor_line()
        if anchor is None:
            return
        scope = self._line_innermost_scope(anchor)
        parent_scope = scope.parent_subproof if scope is not None else None
        last_idx = self._subproof_last_flat_index(scope)
        if last_idx < 0:
            last_idx = len(self.proof.lines) - 1
        self._insert_at_proof_index(last_idx, target_subproof=parent_scope)

    def add_subproof_line(self, insert_after_index=None):
        """Add a new line at the current subproof level"""
        if len(self.edit_fields) < self.max_fields:
            # Determine where to insert the new field
            if insert_after_index is None:
                # Insert at the end
                insert_position = len(self.edit_fields)
            else:
                # Insert after the specified index
                insert_position = insert_after_index + 1
            
            # Create horizontal layout for this field
            row_layout = QHBoxLayout()
            row_layout.setSpacing(6)
            row_layout.setContentsMargins(0, 0, 0, 0)
            
            # Create line number label - start after premises
            # Calculate the correct line number based on where this will be inserted
            line_number = len(self.premise_fields) + insert_position + 1
            line_label = QLabel(f"{line_number}.")
            line_label.setFixedSize(*config.LINE_LABEL_SIZE)
            line_label.setAlignment(Qt.Alignment(0x0004))
            line_label.setStyleSheet(config.STYLES["line_label_inferred"])
            row_layout.addWidget(line_label)
            row_layout.addWidget(self._create_fitch_vertical_bar())
            
            # Add indentation for current subproof level
            spacer = QWidget()
            spacer.setFixedWidth(config.INDENTATION_WIDTH * self.current_subproof_level)
            self._apply_subproof_indent_spacer_style(spacer)
            row_layout.addWidget(spacer)
            
            # Create edit field using FocusTrackingLineEdit
            field = FocusTrackingLineEdit(
                focus_callback=self.on_field_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            field.setFocusPolicy(Qt.StrongFocus)
            field.setPlaceholderText(f"Line {line_number}: Enter statement")
            field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            field.setStyleSheet(config.STYLES["proof_statement_field"])
            field.textChanged.connect(lambda: self.convert_logical_symbols_generic(field))
            row_layout.addWidget(field, 1)
            self.edit_fields.append(field)
            
            # Create justification field
            justification_field = FocusTrackingLineEdit(
                focus_callback=self.on_justification_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            justification_field.setFixedWidth(config.JUSTIFICATION_FIELD_WIDTH)
            justification_field.setPlaceholderText("Rule")
            justification_field.setStyleSheet(config.STYLES["justification_field"])
            justification_field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            justification_field.textChanged.connect(lambda: self.convert_logical_symbols_generic(justification_field))
            row_layout.addWidget(justification_field)
            self.justification_fields.append(justification_field)
            
            # Create result label (status indicator) before remove button to align with goal row
            result_symbol, result_style = result_visual(PENDING_STATE)
            result_label = ClickableResultLabel(result_symbol)
            result_label.setFixedSize(*config.RESULT_LABEL_SIZE)
            result_label.setAlignment(Qt.Alignment(0x0004))
            result_label.setStyleSheet(result_style)
            result_label.clicked.connect(
                lambda f=field: self._evaluate_line_for_statement_field(f)
            )
            row_layout.addWidget(result_label)
            
            # Create clear button for this field
            clear_button = QPushButton("X")
            clear_button.setFixedSize(*config.BUTTON_SIZE_MEDIUM)
            clear_button.setStyleSheet(config.STYLES["clear_button"])
            clear_button.setToolTip("Remove inferred sentence")
            row_layout.addWidget(clear_button)
            
            # Insert the new field at the specified position
            self.edit_fields.insert(insert_position, field)
            self.justification_fields.insert(insert_position, justification_field)
            self.result_labels.insert(insert_position, result_label)
            
            # Insert the layout at the correct position in the container
            self.edit_fields_container.insertLayout(insert_position, row_layout)
            
            # Now set the clear button callback to remove the entire line
            clear_button.clicked.connect(lambda: self.remove_edit_line(field, justification_field, result_label, row_layout))
            
            # Update line numbers for fields after the insertion
            self.update_line_numbers_after_insertion(insert_position)
            
            # Update tab order
            self.update_tab_order()
            
            # Enable/disable add button based on field count
            self.update_add_button_state()
            
            # Update subproof button visibility (only if buttons exist)
            if hasattr(self, 'add_field_button'):
                self.update_subproof_buttons()

    def add_nested_subproof(self):
        """Add a nested subproof under the active anchor line."""
        print("[Subproof/UI] Button pressed: New nested subproof (⊢)")
        anchor = self._toolbar_anchor_line()
        if anchor is None:
            return None
        return self.add_subproof_new(
            insert_after_line=anchor.line_number,
            parent_subproof=self._line_innermost_scope(anchor),
        )

    def finish_subproof_start_new(self):
        """Start a sibling subproof one scope up from the active subproof."""
        print("[Subproof/UI] Button pressed: Finish subproof, start another (⊣⊢)")
        anchor = self._toolbar_anchor_line()
        if anchor is None:
            return
        scope = self._line_innermost_scope(anchor)
        parent_scope = scope.parent_subproof if scope is not None else None
        self.add_subproof_new(
            insert_after_line=anchor.line_number,
            parent_subproof=parent_scope,
        )

    def _safe_set_tab_order(self, w1, w2):
        """Link Tab: w1 → w2 when both are in the same window."""
        if (
            w1 is not None
            and w2 is not None
            and w1.window() == w2.window()
            and w1.window() is not None
        ):
            self.setTabOrder(w1, w2)

    def update_tab_order(self):
        """Tab order: premises, then inferred statement/rule pairs, then goal, then Check Goal."""
        prev = None

        for pf in self.premise_fields:
            if prev is not None:
                self._safe_set_tab_order(prev, pf)
            prev = pf

        for line in self.proof.lines:
            ui = self._get_line_ui(line)
            if not ui:
                continue
            field = ui.get("field")
            if not field:
                continue
            jf = ui.get("justification_field")
            combo = ui.get("fresh_constant_combo")
            first_widget = combo if combo is not None else field
            if prev is not None:
                self._safe_set_tab_order(prev, first_widget)
            elif self.premise_fields:
                self._safe_set_tab_order(self.premise_fields[-1], first_widget)
            if combo is not None:
                self._safe_set_tab_order(combo, field)
            prev = field
            if jf:
                self._safe_set_tab_order(field, jf)
                prev = jf

        if hasattr(self, "goal_field") and self.goal_field is not None:
            if prev is not None:
                self._safe_set_tab_order(prev, self.goal_field)
            elif self.premise_fields:
                self._safe_set_tab_order(self.premise_fields[-1], self.goal_field)
            prev = self.goal_field

        if hasattr(self, "check_proof_button") and self.check_proof_button is not None and prev is not None:
            self._safe_set_tab_order(prev, self.check_proof_button)

    def new_proof(self):
        """Create a new proof with premises and goal"""
        # Clear all existing proof lines
        self.clear_edit_fields()
        
        # Clear the goal field
        if hasattr(self, 'goal_field'):
            self.goal_field.clear()
        
        # Clear the goal result label
        if hasattr(self, 'goal_result_label'):
            self.set_result_state(self.goal_result_label, PENDING_STATE)
        
        # Add one premise field
        self.add_premise_field(focus_new=False)
        
        # Add one inferred sentence field
        self.add_edit_field_new(focus_new=False)
        
        # Update button visibility (only if buttons exist)
        if hasattr(self, 'add_field_button'):
            self.update_subproof_buttons()
        
        # Set focus to the first premise field
        if self.premise_fields:
            self.premise_fields[0].setFocus()

        self._reset_check_proof_button_style()

    def clear_edit_fields(self):
        """Clear all edit fields and result labels"""
        # Clear the premises container layout
        while self.premises_container.count():
            child = self.premises_container.takeAt(0)
            if child is not None:
                widget = child.widget()
                if widget is not None:
                    widget.deleteLater()
                else:
                    layout = child.layout()
                    if layout is not None:
                        while layout.count():
                            subchild = layout.takeAt(0)
                            if subchild is not None and subchild.widget() is not None:
                                subchild.widget().deleteLater()
        
        # Clear the edit fields container layout
        while self.edit_fields_container.count():
            child = self.edit_fields_container.takeAt(0)
            if child is not None:
                widget = child.widget()
                if widget is not None:
                    widget.deleteLater()
                else:
                    layout = child.layout()
                    if layout is not None:
                        while layout.count():
                            subchild = layout.takeAt(0)
                            if subchild is not None and subchild.widget() is not None:
                                subchild.widget().deleteLater()
        
        # Clear the lists
        self.edit_fields.clear()
        self.premise_fields.clear()
        self.justification_fields.clear()
        self.result_labels.clear()
        self.line_ui_map.clear()
        
        # Clear the proof structure
        self.proof = Proof()
        
        # Update button visibility (only if buttons exist)
        if hasattr(self, 'add_field_button'):
            self.update_subproof_buttons()

    def _get_line_ui(self, proof_line):
        """Return UI references for a proof line."""
        return self.line_ui_map.get(proof_line, {})

    def _register_line_ui(self, proof_line, ui_elements):
        """Store UI references for a proof line."""
        self.line_ui_map[proof_line] = ui_elements

    def _unregister_line_ui(self, proof_line):
        """Remove UI references for a proof line."""
        self.line_ui_map.pop(proof_line, None)

    def _create_fitch_vertical_bar(self):
        """Create a vertical Fitch-style bar used in proof rows."""
        bar = QWidget()
        bar.setFixedWidth(config.FITCH_BAR_WIDTH)
        bar.setMinimumHeight(config.PROOF_ROW_HEIGHT)
        bar.setStyleSheet(config.STYLES["fitch_vertical_bar"])
        return bar

    def _apply_subproof_indent_spacer_style(self, spacer):
        spacer.setMinimumHeight(config.PROOF_ROW_HEIGHT)
        spacer.setStyleSheet(config.STYLES["subproof_indent_spacer"])

    def create_ui_for_proof_line(
        self, proof_line, insert_position=None, defer_inferred_row_layout=False
    ):
        """Create UI elements for a proof line and add them to the layout."""
        # Create horizontal layout for this line
        row_layout = QHBoxLayout()
        row_layout.setSpacing(6)
        row_layout.setContentsMargins(0, 0, 0, 0)
        # Create line number label (left of Fitch bar).
        line_label = QLabel(f"{proof_line.line_number}.")
        line_label.setFixedSize(*config.LINE_LABEL_SIZE)
        line_label.setAlignment(Qt.Alignment(0x0004))
        line_label.setStyleSheet(line_label_style(proof_line.line_type))
        row_layout.addWidget(line_label)
        row_layout.addWidget(self._create_fitch_vertical_bar())

        # Add indentation based on subproof nesting.
        indentation_level = proof_line.get_indentation_level()
        if indentation_level > 0:
            spacer = QWidget()
            spacer.setFixedWidth(config.INDENTATION_WIDTH * indentation_level)
            self._apply_subproof_indent_spacer_style(spacer)
            row_layout.addWidget(spacer)

        fresh_constant_combo = None
        if proof_line.line_type == "subproof_start":
            fresh_constant_combo = QComboBox()
            fresh_constant_combo.setStyleSheet(config.STYLES["fresh_constant_combo"])
            fresh_constant_combo.setToolTip(
                "Fresh name for ∀I (a-f). For a general conditional, enter the antecedent P(c) in the statement "
                "field on this same line. Leave blank for subproofs used only with ¬I, →I, nested ∀I shells, etc."
            )
            fresh_constant_combo.addItem("", "")
            for _c in "abcdef":
                fresh_constant_combo.addItem(_c, _c)
            fc = (getattr(proof_line, "fresh_constant", None) or "").strip()
            # Do not use `fc in "abcdef"` — in Python `"" in "abcdef"` is True, which wrongly selected "a".
            if len(fc) == 1 and fc in "abcdef":
                fresh_constant_combo.setCurrentIndex("abcdef".index(fc) + 1)
            else:
                fresh_constant_combo.setCurrentIndex(0)
            fresh_constant_combo.setFixedWidth(config.FRESH_CONSTANT_COMBO_WIDTH)
            row_layout.addWidget(fresh_constant_combo)

        # Create edit field
        field = FocusTrackingLineEdit(
            focus_callback=self.on_field_focus,
            ctrl_enter_callback=self._on_ctrl_enter_line_edit,
        )
        field.setFocusPolicy(Qt.StrongFocus)
        field.setPlaceholderText(statement_placeholder(proof_line.line_type, proof_line.line_number))
        field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
        field.setStyleSheet(config.STYLES["proof_statement_field"])
        field.textChanged.connect(lambda: self.convert_logical_symbols_generic(field))
        row_layout.addWidget(field, 1)
        
        # Create justification field (only for inferred lines; assumptions need no rule)
        justification_field = None
        if proof_line.line_type == "inferred":
            justification_field = FocusTrackingLineEdit(
                focus_callback=self.on_justification_focus,
                ctrl_enter_callback=self._on_ctrl_enter_line_edit,
            )
            justification_field.setFixedWidth(config.JUSTIFICATION_FIELD_WIDTH)
            justification_field.setPlaceholderText("Rule")
            justification_field.setStyleSheet(config.STYLES["justification_field"])
            justification_field.setMinimumHeight(config.PROOF_ROW_HEIGHT)
            justification_field.textChanged.connect(lambda: self.convert_logical_symbols_generic(justification_field))
            row_layout.addWidget(justification_field)
        
        # Create result label only for inferred lines (assumptions are always valid)
        result_label = None
        if proof_line.line_type == "inferred":
            result_symbol, result_style = result_visual(PENDING_STATE)
            result_label = ClickableResultLabel(result_symbol)
            result_label.setFixedSize(*config.RESULT_LABEL_SIZE)
            result_label.setAlignment(Qt.Alignment(0x0004))
            result_label.setStyleSheet(result_style)
            result_label.clicked.connect(
                lambda _=False, pl=proof_line: self.evaluate_single_proof_line(pl)
            )
            row_layout.addWidget(result_label)
        
        # Create clear button
        clear_button = QPushButton("X")
        clear_button.setFixedSize(*config.BUTTON_SIZE_MEDIUM)
        clear_button.setStyleSheet(config.STYLES["clear_button"])
        if proof_line.line_type == "premise":
            clear_button.setToolTip("Remove premise")
        else:
            clear_button.setToolTip("Remove inferred sentence")
        row_layout.addWidget(clear_button)
        
        # Store UI references in MainWindow-owned mapping
        ui_elements = {
            'field': field,
            'justification_field': justification_field,
            'line_label': line_label,
            'result_label': result_label,
            'clear_button': clear_button,
            'row_layout': row_layout,
            'fresh_constant_combo': fresh_constant_combo,
        }
        self._register_line_ui(proof_line, ui_elements)
        
        # Add to UI lists for backward compatibility
        if proof_line.line_type == "premise":
            self.premise_fields.append(field)
            # Add to premises container
            if insert_position is not None:
                self.premises_container.insertLayout(insert_position, row_layout)
            else:
                self.premises_container.addLayout(row_layout)
        else:
            if insert_position is not None:
                self.edit_fields.insert(insert_position, field)
                if justification_field:
                    self.justification_fields.insert(insert_position, justification_field)
                if result_label:
                    self.result_labels.insert(insert_position, result_label)
            else:
                self.edit_fields.append(field)
                if justification_field:
                    self.justification_fields.append(justification_field)
                if result_label:
                    self.result_labels.append(result_label)
            if not defer_inferred_row_layout:
                if insert_position is not None:
                    self.edit_fields_container.insertLayout(insert_position, row_layout)
                else:
                    self.edit_fields_container.addLayout(row_layout)
        
        # Set clear button callback
        clear_button.clicked.connect(lambda: self.remove_proof_line(proof_line))
        
        return ui_elements

    def refresh_inferred_section_layout(self):
        """Rebuild inferred-rows layout: row + strip between each pair of consecutive rows."""
        if not hasattr(self, "edit_fields_container"):
            return
        self._between_strip_widgets.clear()
        while self.edit_fields_container.count():
            item = self.edit_fields_container.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        for i, line in enumerate(self.proof.lines):
            ui = self._get_line_ui(line)
            if not ui or "row_layout" not in ui:
                continue
            self.edit_fields_container.addLayout(ui["row_layout"])
            if i < len(self.proof.lines) - 1:
                strip = InferredBetweenStrip(self, i)
                self._between_strip_widgets.append(strip)
                self.edit_fields_container.addWidget(strip)
                strip.refresh_geometry()

    def _inferred_row_left_offset_to_statement_px(self, proof_line):
        """Horizontal offset from row start to the left edge of the statement field (matches QHBoxLayout spacing)."""
        row_sp = 6
        w = config.LINE_LABEL_SIZE[0] + row_sp + config.FITCH_BAR_WIDTH
        lv = proof_line.get_indentation_level()
        if lv > 0:
            w += row_sp + config.INDENTATION_WIDTH * lv
        if proof_line.line_type == "subproof_start":
            w += row_sp + config.FRESH_CONSTANT_COMBO_WIDTH
        w += row_sp
        return w

    def _inferred_row_right_chrome_px(self, proof_line):
        """Width from the right edge of the rule field to the end of the row (result + clear only).

        The between-row bar spans statement + justification; this is the tail after the rule field.
        """
        row_sp = 6
        w = row_sp + config.BUTTON_SIZE_MEDIUM[0]
        if proof_line.line_type == "inferred":
            w += row_sp + config.RESULT_LABEL_SIZE[0]
        return w

    def _bump_justifications_after_threshold(self, threshold: int):
        """After inserting a line after global line number `threshold`, bump citation integers > threshold."""
        for line in self.proof.lines:
            ui = self._get_line_ui(line)
            jf = ui.get("justification_field")
            if jf and jf.text():
                jf.setText(bump_line_numbers_in_justification_text(jf.text(), threshold))
    def _collect_subproof_line_numbers(self, subproof):
        """Global line numbers removed when deleting this subproof (header + contents)."""
        nums = set()
        if subproof and subproof.start_line:
            nums.add(subproof.start_line.line_number)
        for line in self.proof.get_lines_in_subproof(subproof):
            nums.add(line.line_number)
        return nums

    def _shift_justifications_after_line_deletion(self, deleted_line_numbers: set):
        """Adjust rule citations on surviving inferred lines and the goal after line(s) are removed."""
        if not deleted_line_numbers:
            return
        deleted_key = tuple(sorted(deleted_line_numbers))

        def shift(t):
            return shift_line_numbers_down_after_delete(t, deleted_key)

        for line in self.proof.lines:
            if line.line_number in deleted_line_numbers:
                continue
            j = line.justification or ""
            if not str(j).strip():
                continue
            new_j = shift(j)
            if new_j == j:
                continue
            line.justification = new_j
            ui = self._get_line_ui(line)
            jf = ui.get("justification_field")
            if jf is not None:
                jf.setText(new_j)

    def _line_innermost_scope(self, line):
        """Innermost scope containing `line` (or None for top level)."""
        if line is None:
            return None
        if line.line_type == "subproof_start" and getattr(line, "subproof", None):
            return line.subproof
        return getattr(line, "parent_subproof", None)

    def _toolbar_anchor_line(self):
        """Best anchor line for subproof-toolbar actions (focused field, else trailing line)."""
        idx = self.get_focused_edit_field_index()
        if idx is not None and idx < len(self.edit_fields):
            line = self._anchor_line_for_statement_field(self.edit_fields[idx])
            if line is not None:
                return line
        if self.last_focused_field is not None:
            line = self._anchor_line_for_statement_field(self.last_focused_field)
            if line is not None:
                return line
        return self._trailing_proof_line()

    def _scope_for_gap_insert(self, after_index: int):
        """Subproof scope for a new line in the gap after proof.lines[after_index].

        A line inserted in a gap continues the scope of the line directly above it:
        - below a subproof header -> inside that subproof (its first body line);
        - below any other line -> that line's own scope.
        It never silently jumps to a shallower scope just because the line below
        the gap happens to be shallower (e.g. the gap after the last line of a
        subproof). Moving one level up is the job of the dedicated finish-subproof
        buttons (⊣+, ⊣⊢), not the plain insert.
        """
        above = self.proof.lines[after_index]
        return self._line_innermost_scope(above)

    def _insert_at_proof_index(self, after_index: int, target_subproof="auto"):
        """Insert after proof.lines[after_index] by flat index (ignores statement-field focus).

        target_subproof:
          - "auto": derive scope from the surrounding lines (used by the hover gap +).
          - None: force a top-level line.
          - Subproof: place the new line in that subproof.
        """
        if len(self.proof.lines) >= self.max_fields:
            return None
        if after_index < -1 or after_index >= len(self.proof.lines):
            return None

        self.sync_proof_with_ui()
        above = self.proof.lines[after_index] if after_index >= 0 else None
        if above is not None:
            self._bump_justifications_after_threshold(above.line_number)
        self.sync_proof_with_ui()

        if target_subproof == "auto":
            if after_index + 1 < len(self.proof.lines):
                target_subproof = self._scope_for_gap_insert(after_index)
            else:
                target_subproof = (
                    self._line_innermost_scope(above) if above is not None else None
                )

        line = self.proof.insert_inferred_after_flat_index(
            after_index, "", "", target_subproof=target_subproof
        )
        insert_pos = after_index + 1
        ui = self.create_ui_for_proof_line(
            line, insert_position=insert_pos, defer_inferred_row_layout=True
        )
        self.proof.renumber_lines()
        self.update_all_ui_line_numbers()
        self.refresh_inferred_section_layout()
        if hasattr(self, "add_field_button"):
            self.update_subproof_buttons()
        self.update_tab_order()
        self.update_add_button_state()
        self._focus_statement_field(ui.get("field"))
        return line

    def _insert_inferred_after_anchor(self, anchor_line, target_scope):
        """Insert inferred line after anchor, explicitly in target scope (None = top level)."""
        if anchor_line is None:
            return None
        try:
            after_index = self.proof.lines.index(anchor_line)
        except ValueError:
            return None
        return self._insert_at_proof_index(after_index, target_subproof=target_scope)

    def insert_inferred_line_between(self, after_index: int):
        """Insert an inferred line between proof.lines[after_index] and proof.lines[after_index + 1]."""
        if after_index < 0 or after_index >= len(self.proof.lines) - 1:
            return
        self._insert_at_proof_index(after_index)

    def insert_subproof_between(self, after_index: int):
        """Start a new subproof after proof.lines[after_index] (between that line and the next)."""
        if len(self.proof.lines) >= self.max_fields:
            return
        if after_index < 0 or after_index >= len(self.proof.lines) - 1:
            return
        self.sync_proof_with_ui()
        threshold = self.proof.lines[after_index].line_number
        # Compute the gap scope before bumping justifications shifts indices, so a
        # subproof header directly above the gap nests the new subproof inside it.
        parent_scope = self._scope_for_gap_insert(after_index)
        self._bump_justifications_after_threshold(threshold)
        self.sync_proof_with_ui()
        self.add_subproof_new(insert_after_line=threshold, parent_subproof=parent_scope)

    def finish_subproof_add_line_at_between(self, after_index: int):
        """Insert a line one scope level above the line above the gap."""
        if after_index < 0 or after_index >= len(self.proof.lines):
            return
        anchor = self.proof.lines[after_index]
        anchor_scope = self._line_innermost_scope(anchor)
        if anchor_scope is None:
            return
        target_scope = anchor_scope.parent_subproof
        self._insert_at_proof_index(after_index, target_subproof=target_scope)

    def finish_subproof_start_new_at_between(self, after_index: int):
        """Start a sibling subproof one scope above the line above the gap."""
        if after_index < 0 or after_index >= len(self.proof.lines):
            return
        self.sync_proof_with_ui()
        anchor = self.proof.lines[after_index]
        anchor_scope = self._line_innermost_scope(anchor)
        if anchor_scope is None:
            return
        threshold = anchor.line_number
        self._bump_justifications_after_threshold(threshold)
        self.sync_proof_with_ui()
        self.add_subproof_new(
            insert_after_line=threshold,
            parent_subproof=anchor_scope.parent_subproof,
        )

    def remove_proof_line(self, proof_line):
        """Remove a proof line and its UI elements"""
        print(
            f"[Subproof/UI] delete requested line={proof_line.line_number} "
            f"type={proof_line.line_type}"
        )
        self.sync_proof_with_ui()
        # Check if this is a subproof start line
        if proof_line.line_type == "subproof_start" and hasattr(proof_line, 'subproof') and proof_line.subproof:
            # Get the subproof and count its lines
            subproof = proof_line.subproof
            subproof_lines = self.proof.get_lines_in_subproof(subproof)
            line_count = len(subproof_lines)
            
            # Create warning message
            if line_count == 1:
                message = f"This will delete the entire subproof (1 line).\n\nAre you sure you want to delete the whole subproof?"
            else:
                message = f"This will delete the entire subproof ({line_count} lines including all nested subproofs).\n\nAre you sure you want to delete the whole subproof?"
            
            # Show confirmation dialog
            reply = QMessageBox.question(
                self, 
                "Delete Subproof", 
                message,
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.No:
                print("[Subproof/UI] delete subproof cancelled by user")
                return  # User cancelled

            deleted_nums = self._collect_subproof_line_numbers(subproof)
            self._shift_justifications_after_line_deletion(deleted_nums)
            # Delete the entire subproof
            deleted_lines = self.proof.delete_subproof(subproof)
            print(
                f"[Subproof/UI] deleted subproof start={proof_line.line_number}, "
                f"removed_lines={[dl.line_number for dl in deleted_lines]}"
            )
            
            # Remove UI elements for all deleted lines
            for deleted_line in deleted_lines:
                deleted_line_ui = self._get_line_ui(deleted_line)
                if 'row_layout' in deleted_line_ui:
                    row_layout = deleted_line_ui['row_layout']
                    # Remove all widgets from the row layout
                    while row_layout.count() > 0:
                        item = row_layout.takeAt(0)
                        if item is not None and item.widget() is not None:
                            item.widget().deleteLater()
                    
                    # Remove the row layout from the container
                    if hasattr(self, 'edit_fields_container') and self.edit_fields_container is not None:
                        for i in range(self.edit_fields_container.count()):
                            item = self.edit_fields_container.itemAt(i)
                            if item is not None and item.layout() == row_layout:
                                self.edit_fields_container.removeItem(item)
                                break
                    
                    # Remove from UI lists
                    if deleted_line_ui.get('field') in self.edit_fields:
                        self.edit_fields.remove(deleted_line_ui['field'])
                    if deleted_line_ui.get('justification_field') in self.justification_fields:
                        self.justification_fields.remove(deleted_line_ui['justification_field'])
                    if deleted_line_ui.get('result_label') in self.result_labels:
                        self.result_labels.remove(deleted_line_ui['result_label'])
                self._unregister_line_ui(deleted_line)
            
            # Update UI
            self.proof.renumber_lines()
            self.update_all_ui_line_numbers()
            self.refresh_inferred_section_layout()

            # Update button visibility
            if hasattr(self, 'add_field_button'):
                self.update_subproof_buttons()

            return

        # Regular line deletion (not a subproof start)
        deleted_nums = {proof_line.line_number}
        self._shift_justifications_after_line_deletion(deleted_nums)
        # Remove from proof structure
        if proof_line.line_type == "premise":
            if proof_line in self.proof.premises:
                self.proof.premises.remove(proof_line)
        else:
            if proof_line in self.proof.lines:
                self.proof.lines.remove(proof_line)
            if (
                getattr(proof_line, "parent_subproof", None) is not None
                and proof_line in proof_line.parent_subproof.lines
            ):
                proof_line.parent_subproof.lines.remove(proof_line)
            print(
                f"[Subproof/UI] deleted proof line={proof_line.line_number} "
                f"parent_subproof_start="
                f"{proof_line.parent_subproof.start_line.line_number if getattr(proof_line, 'parent_subproof', None) and proof_line.parent_subproof.start_line else None}"
            )
        
        # Remove UI elements
        proof_line_ui = self._get_line_ui(proof_line)
        if 'row_layout' in proof_line_ui:
            row_layout = proof_line_ui['row_layout']
            # Remove all widgets from the row layout
            while row_layout.count() > 0:
                item = row_layout.takeAt(0)
                if item is not None and item.widget() is not None:
                    item.widget().deleteLater()
            
            # Remove the row layout from the container
            if hasattr(self, 'edit_fields_container') and self.edit_fields_container is not None:
                for i in range(self.edit_fields_container.count()):
                    item = self.edit_fields_container.itemAt(i)
                    if item is not None and item.layout() == row_layout:
                        self.edit_fields_container.removeItem(item)
                        break
        
        # Remove from UI lists
        if proof_line.line_type == "premise":
            if proof_line_ui.get('field') in self.premise_fields:
                self.premise_fields.remove(proof_line_ui['field'])
            if proof_line_ui.get('justification_field') in self.justification_fields:
                self.justification_fields.remove(proof_line_ui['justification_field'])
            if proof_line_ui.get('result_label') in self.result_labels:
                self.result_labels.remove(proof_line_ui['result_label'])
        else:
            if proof_line_ui.get('field') in self.edit_fields:
                self.edit_fields.remove(proof_line_ui['field'])
            if proof_line_ui.get('justification_field') in self.justification_fields:
                self.justification_fields.remove(proof_line_ui['justification_field'])
            if proof_line_ui.get('result_label') in self.result_labels:
                self.result_labels.remove(proof_line_ui['result_label'])
        self._unregister_line_ui(proof_line)
        
        # Renumber lines
        self.proof.renumber_lines()
        self.update_all_ui_line_numbers()
        if proof_line.line_type != "premise":
            self.refresh_inferred_section_layout()

    def update_all_ui_line_numbers(self):
        """Update all UI line numbers based on the proof structure"""
        # Update premises
        for premise in self.proof.premises:
            premise_ui = self._get_line_ui(premise)
            if 'line_label' in premise_ui:
                premise_ui['line_label'].setText(f"{premise.line_number}.")
            if 'field' in premise_ui:
                premise_ui['field'].setPlaceholderText(
                    statement_placeholder(premise.line_type, premise.line_number)
                )
        
        # Update inferred lines
        for line in self.proof.lines:
            line_ui = self._get_line_ui(line)
            if 'line_label' in line_ui:
                line_ui['line_label'].setText(f"{line.line_number}.")
            if 'field' in line_ui:
                line_ui['field'].setPlaceholderText(
                    statement_placeholder(line.line_type, line.line_number)
                )

    def _reset_check_proof_button_style(self):
        """Gray: initial state or after reset; incomplete check result uses the same style."""
        if hasattr(self, "check_proof_button"):
            self.check_proof_button.setStyleSheet(config.STYLES["check_button_neutral"])

    def set_result_state(self, label, state):
        """Apply a presentation state to a result label."""
        symbol, style = result_visual(state)
        label.setText(symbol)
        label.setStyleSheet(style)

    def update_result_label(self, label, result, is_error=False):
        """Update a result label with the appropriate symbol and color"""
        if is_error:
            self.set_result_state(label, "error")
        elif result is True:
            self.set_result_state(label, "valid")
        elif result is False:
            self.set_result_state(label, "invalid")
        else:
            self.set_result_state(label, PENDING_STATE)

    def _apply_rule_field_feedback(self, justification_field, feedback):
        if not justification_field:
            return
        justification_field.setToolTip("")
        if feedback.state == VALID_STATE:
            justification_field.setStyleSheet(config.STYLES["justification_field_valid"])
        elif feedback.state in (INVALID_STATE, ERROR_STATE):
            if feedback.message:
                justification_field.setToolTip(feedback.message)
            justification_field.setStyleSheet(config.STYLES["justification_field_error"])
        else:
            justification_field.setStyleSheet(config.STYLES["justification_field"])

    def _proof_line_for_statement_field(self, field):
        for line, ui in self.line_ui_map.items():
            if ui.get("field") is field:
                return line
        return None

    def _proof_line_for_ui_field(self, field):
        """Map a statement or justification QLineEdit to its ProofLine, if any."""
        for line, ui in self.line_ui_map.items():
            if ui.get("field") is field or ui.get("justification_field") is field:
                return line
        return None

    def _on_ctrl_enter_line_edit(self, field):
        """Ctrl+Enter: same as clicking the per-line status control (or goal status)."""
        if getattr(self, "goal_field", None) is field:
            self.evaluate_goal_only()
            return
        self.sync_proof_with_ui()
        pl = self._proof_line_for_ui_field(field)
        if pl is None and field in self.edit_fields:
            idx = self.edit_fields.index(field)
            if 0 <= idx < len(self.proof.lines):
                pl = self.proof.lines[idx]
        if pl is None and field in getattr(self, "justification_fields", []):
            idx = self.justification_fields.index(field)
            if 0 <= idx < len(self.proof.lines):
                pl = self.proof.lines[idx]
        if pl is not None and pl.line_type == "inferred":
            self.evaluate_single_proof_line(pl)

    def _evaluate_line_for_statement_field(self, field):
        self.sync_proof_with_ui()
        pl = self._proof_line_for_statement_field(field)
        if pl is None and field in self.edit_fields:
            idx = self.edit_fields.index(field)
            if 0 <= idx < len(self.proof.lines):
                pl = self.proof.lines[idx]
        if pl is not None and pl.line_type != "premise":
            self.evaluate_single_proof_line(pl)

    def evaluate_single_proof_line(self, proof_line):
        self.sync_proof_with_ui()
        feedback = self.validation_service.validate_line(self.proof, proof_line)
        line_ui = self._get_line_ui(proof_line)
        rl = line_ui.get("result_label")
        if rl:
            self.set_result_state(rl, feedback.state)
        self._apply_rule_field_feedback(line_ui.get("justification_field"), feedback)

    def evaluate_goal_only(self):
        self.check_proof()

    def check_proof(self):
        """Check the Fitch proof for validity using the new proof structure"""
        # First, sync the proof structure with the UI
        self.sync_proof_with_ui()
        default_just_style = config.STYLES["justification_field"]
        for line in self.proof.lines:
            line_ui = self._get_line_ui(line)
            jf = line_ui.get('justification_field')
            if jf:
                jf.setToolTip("")
                jf.setStyleSheet(default_just_style)

        goal_input = self.goal_field.text().strip() if hasattr(self, 'goal_field') else ''
        validation_summary = self.validation_service.validate_proof(
            self.proof,
            goal_input,
        )
        
        # Check each line in the proof structure
        for line in self.proof.lines:
            line_ui = self._get_line_ui(line)
            result_label = line_ui.get('result_label')
            if result_label is not None:
                feedback = validation_summary.line_results.get(line.line_number)
                if feedback:
                    self.set_result_state(result_label, feedback.state)
            jf = line_ui.get('justification_field')
            feedback = validation_summary.line_results.get(line.line_number)
            if jf and feedback:
                self._apply_rule_field_feedback(jf, feedback)
        
        # Check the goal line
        if hasattr(self, 'goal_result_label'):
            gr = validation_summary.goal_result
            self.set_result_state(self.goal_result_label, gr.state)
            self.goal_result_label.setToolTip(gr.message or "")

        premise_incomplete = any(
            not (p.statement or '').strip() for p in self.proof.premises
        )
        line_feedbacks = list(validation_summary.line_results.values())
        any_line_error = any(fb.state == ERROR_STATE for fb in line_feedbacks)
        any_line_invalid = any(fb.state == INVALID_STATE for fb in line_feedbacks)
        gr = validation_summary.goal_result
        goal_error = gr.state == ERROR_STATE
        goal_invalid = gr.state == INVALID_STATE

        all_ok = (
            not premise_incomplete
            and not any_line_error
            and not any_line_invalid
            and not goal_error
            and not goal_invalid
        )
        if hasattr(self, "check_proof_button"):
            if all_ok:
                self.check_proof_button.setStyleSheet(config.STYLES["check_button_success"])
            elif any_line_invalid or goal_invalid:
                self.check_proof_button.setStyleSheet(config.STYLES["check_button_error"])
            else:
                self._reset_check_proof_button_style()

    def sync_proof_with_ui(self):
        """Sync the proof structure with the current UI state"""
        # Sync premises
        for premise in self.proof.premises:
            premise_ui = self._get_line_ui(premise)
            if 'field' in premise_ui:
                premise.statement = premise_ui['field'].text().strip()
        
        # Sync inferred lines
        for line in self.proof.lines:
            line_ui = self._get_line_ui(line)
            if line_ui:
                if 'field' in line_ui:
                    line.statement = line_ui['field'].text().strip()
                if 'justification_field' in line_ui and line_ui['justification_field']:
                    line.justification = line_ui['justification_field'].text().strip()
                elif line.line_type == "subproof_start":
                    # Assumption rows intentionally have no rule field.
                    line.justification = ""
                if line.line_type == "subproof_start":
                    combo = line_ui.get("fresh_constant_combo")
                    if combo is not None:
                        data = combo.currentData()
                        s = (data or "").strip() if isinstance(data, str) else ""
                        line.fresh_constant = s if s else None

    def insert_rule(self, rule):
        """Insert Fitch rule into the focused justification field"""
        # Try to use the last focused justification field, otherwise find the focused one
        field = self.last_focused_justification
        if field is None:
            # Check if any justification field has focus
            for justification_field in self.justification_fields:
                if justification_field.hasFocus():
                    field = justification_field
                    break
            
        # If still no field found, don't insert anything (rules should only go in justification fields)
        if field is not None:
            self.insert_text(rule, field)

    def insert_operator(self, operator):
        """Insert logical operator into the focused text field"""
        # last_focused_field is required: clicking the palette moves focus to the button
        field = self.last_focused_field
        if field is None:
            for edit_field in self.edit_fields:
                if edit_field.hasFocus():
                    field = edit_field
                    break
        if field is None:
            for pf in self.premise_fields:
                if pf.hasFocus():
                    field = pf
                    break
        if field is None and hasattr(self, "goal_field") and self.goal_field.hasFocus():
            field = self.goal_field
        self.insert_text(operator, field)

    def insert_predicate(self, predicate):
        """Insert predicate into the focused text field"""
        field = self.last_focused_field
        if field is None:
            for edit_field in self.edit_fields:
                if edit_field.hasFocus():
                    field = edit_field
                    break
        if field is None:
            for pf in self.premise_fields:
                if pf.hasFocus():
                    field = pf
                    break
        if field is None and hasattr(self, "goal_field") and self.goal_field.hasFocus():
            field = self.goal_field
        self.insert_text(predicate, field)

    def insert_text(self, text, field=None):
        """Insert text into the specified field at cursor position"""
        # If no field specified, try to find the focused field
        if field is None:
            # Check if any justification field has focus
            for justification_field in self.justification_fields:
                if justification_field.hasFocus():
                    field = justification_field
                    break
            
            # If no justification field has focus, check edit fields
            if field is None:
                for edit_field in self.edit_fields:
                    if edit_field.hasFocus():
                        field = edit_field
                        break
            
            # Palette clicks steal focus; use last statement field if it is still a valid target
            if field is None and self.last_focused_field is not None:
                lf = self.last_focused_field
                if lf in self.edit_fields or lf in self.premise_fields:
                    field = lf
                elif hasattr(self, "goal_field") and lf is self.goal_field:
                    field = lf
            
            # If still no field has focus, use the first edit field
            if field is None and self.edit_fields:
                field = self.edit_fields[0]
        
        if field:
            # Store current cursor position
            cursor_pos = field.cursorPosition()
            current_text = field.text()
            
            # Insert the text
            new_text = current_text[:cursor_pos] + text + current_text[cursor_pos:]
            field.setText(new_text)
            
            # Move cursor to end of inserted text
            new_cursor_pos = cursor_pos + len(text)
            field.setCursorPosition(new_cursor_pos)
            
            # Set focus back to the input field
            field.setFocus()

    def _populate_recent_proofs_menu(self):
        """Rebuild Load Recent submenu from persisted MRU list."""
        self._recent_proofs_menu.clear()
        paths = self.recent_proofs.list_recent()
        if not paths:
            empty = QAction("(No recent proofs)", self)
            empty.setEnabled(False)
            self._recent_proofs_menu.addAction(empty)
            return
        for path in paths:
            label = self.recent_proofs.display_name(path)
            if not os.path.isfile(path):
                label = f"{label} (missing)"
            action = QAction(label, self)
            action.setToolTip(path)
            action.triggered.connect(
                lambda checked=False, p=path: self.load_proof_from_path(p)
            )
            self._recent_proofs_menu.addAction(action)

    def save_proof(self):
        """Save premises, inferred lines (with justifications), subproof structure, and goal."""
        filename, _ = QFileDialog.getSaveFileName(
            self, 
            "Save Proof", 
            "", 
            "Proof Files (*.proof);;JSON Files (*.json);;All Files (*)"
        )
        
        if filename:
            if not filename.endswith('.proof') and not filename.endswith('.json'):
                filename += '.proof'
            
            if self._write_proof_to_file(filename):
                self.recent_proofs.add(filename)

    def _write_proof_to_file(self, filename: str) -> bool:
        try:
            self.sync_proof_with_ui()
            proof_data = self.proof.export_to_json()
            proof_data["goal"] = {
                "statement": (
                    self.goal_field.text().strip()
                    if hasattr(self, "goal_field") and self.goal_field is not None
                    else ""
                ),
            }
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(proof_data, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            QMessageBox.warning(
                self,
                "Save Proof",
                config.ERROR_MESSAGES["save_failed"].format(filename),
            )
            return False

    def load_proof(self):
        """Load proof from JSON (full structure) or legacy line1, line2, … format."""
        filename, _ = QFileDialog.getOpenFileName(
            self, 
            "Load Proof", 
            "", 
            "Proof Files (*.proof);;JSON Files (*.json);;All Files (*)"
        )
        if filename:
            self.load_proof_from_path(filename)

    def load_proof_from_path(self, filename: str):
        """Load a proof from a path (file dialog or Load Recent menu)."""
        if not os.path.isfile(filename):
            QMessageBox.warning(
                self,
                "Load Proof",
                config.ERROR_MESSAGES["file_not_found"].format(filename),
            )
            self.recent_proofs.remove(filename)
            return

        try:
            with open(filename, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            QMessageBox.warning(
                self,
                "Load Proof",
                config.ERROR_MESSAGES["load_failed"].format(filename),
            )
            return

        if _is_legacy_flat_proof_json(data):
            try:
                self.clear_edit_fields()
                keys = sorted(
                    (k for k in data if isinstance(k, str) and k.startswith("line") and k[4:].isdigit()),
                    key=lambda x: int(x[4:]),
                )
                n_lines = len(keys)
                for i in range(n_lines):
                    self.add_edit_field_new(focus_new=(n_lines > 0 and i == n_lines - 1))
                    if i < len(self.edit_fields):
                        self.edit_fields[i].setText(str(data.get(keys[i], "") or ""))
                self._reset_check_proof_button_style()
                self.recent_proofs.add(filename)
            except Exception:
                QMessageBox.warning(
                    self,
                    "Load Proof",
                    config.ERROR_MESSAGES["load_failed"].format(filename),
                )
            return

        try:
            self.clear_edit_fields()
            self.proof.import_from_json(data)
            for i, premise in enumerate(self.proof.premises):
                self.create_ui_for_proof_line(premise, insert_position=i)
                ui = self._get_line_ui(premise)
                fld = ui.get("field")
                if fld is not None:
                    fld.setText(premise.statement or "")
            for i, pline in enumerate(self.proof.lines):
                self.create_ui_for_proof_line(
                    pline, insert_position=i, defer_inferred_row_layout=True
                )
                ui = self._get_line_ui(pline)
                fld = ui.get("field")
                if fld is not None:
                    fld.setText(pline.statement or "")
                jf = ui.get("justification_field")
                if jf is not None:
                    jf.setText(pline.justification or "")
            self.refresh_inferred_section_layout()
            self.update_all_ui_line_numbers()
            if hasattr(self, "add_field_button"):
                self.update_subproof_buttons()
            self.update_tab_order()
            self.update_add_button_state()
            g = data.get("goal") if isinstance(data, dict) else None
            if isinstance(g, dict):
                if hasattr(self, "goal_field") and self.goal_field is not None:
                    self.goal_field.setText(g.get("statement", "") or "")
            self._reset_check_proof_button_style()
            self.recent_proofs.add(filename)
        except Exception:
            QMessageBox.warning(
                self,
                "Load Proof",
                config.ERROR_MESSAGES["load_failed"].format(filename),
            )

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Tab:
            # Tab navigation is handled by Qt's tab order system
            super().keyPressEvent(event)
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            # Check if any edit field or check proof button has focus
            focused_widget = self.focusWidget()
            if focused_widget in self.edit_fields or focused_widget == self.check_proof_button:
                self.check_proof()
        else:
            super().keyPressEvent(event)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    main_window = MainWindow()
    main_window.show()
    sys.exit(app.exec_()) 