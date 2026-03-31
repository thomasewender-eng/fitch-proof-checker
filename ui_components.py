"""
UI Components for Fitch Proof Checker
====================================

This module contains reusable UI components and widgets for the Fitch Proof Checker.

Classes:
    - ClickableResultLabel: QLabel that emits clicked for per-line proof check
    - FocusTrackingLineEdit: Custom QLineEdit with focus tracking
    - ProofLineWidget: Widget for displaying a single proof line
    - SubproofWidget: Widget for displaying subproofs

Author: [Your Name]
Date: [Current Date]
Version: 1.0
"""

from PyQt5.QtWidgets import QLineEdit, QWidget, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont


class ClickableResultLabel(QLabel):
    """Status indicator that runs linewise check when clicked."""

    clicked = pyqtSignal()

    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.PointingHandCursor)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class FocusTrackingLineEdit(QLineEdit):
    """Custom QLineEdit that tracks focus events"""
    def __init__(self, parent=None, focus_callback=None):
        super().__init__(parent)
        self.focus_callback = focus_callback

    def focusInEvent(self, event):
        if self.focus_callback:
            self.focus_callback(self, event)
        super().focusInEvent(event)


class ProofLineWidget(QWidget):
    """Widget for displaying a single proof line with all its components"""
    def __init__(self, line_number, line_type="inferred", parent=None):
        super().__init__(parent)
        self.line_number = line_number
        self.line_type = line_type
        self.init_ui()
    
    def init_ui(self):
        """Initialize the UI components for this proof line"""
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        
        # Line number label
        self.line_label = QLabel(f"{self.line_number}.")
        self.line_label.setFixedSize(40, 32)
        self.line_label.setAlignment(Qt.Alignment(0x0004))
        
        # Set style based on line type
        if self.line_type == "subproof_start":
            self.line_label.setStyleSheet("""
                background-color: #6f42c1;
                color: #fff;
                border: 1.5px solid #5a32a3;
                font-weight: bold;
                font-size: 16px;
                padding: 4px 8px;
                border-radius: 8px;
            """)
        else:
            self.line_label.setStyleSheet("""
                background-color: #343a40;
                color: #fff;
                border: 1.5px solid #495057;
                font-weight: bold;
                font-size: 16px;
                padding: 4px 8px;
                border-radius: 8px;
            """)
        
        layout.addWidget(self.line_label)
        
        # Statement field
        self.statement_field = FocusTrackingLineEdit()
        if self.line_type == "premise":
            self.statement_field.setPlaceholderText(f"Line {self.line_number}: Enter premise")
        else:
            self.statement_field.setPlaceholderText(f"Line {self.line_number}: Enter statement")
        layout.addWidget(self.statement_field)
        
        # Justification field (only for inferred lines; subproof assumptions need none)
        self.justification_field = None
        if self.line_type == "inferred":
            self.justification_field = FocusTrackingLineEdit()
            self.justification_field.setFixedWidth(80)
            self.justification_field.setPlaceholderText("Rule")
            self.justification_field.setStyleSheet("""
                QLineEdit {
                    background-color: #f8f9fa;
                    border: 1px solid #ced4da;
                    border-radius: 4px;
                    padding: 4px;
                    font-size: 11px;
                }
                QLineEdit:focus {
                    border: 1px solid #007bff;
                }
            """)
            layout.addWidget(self.justification_field)
        
        # Clear button
        self.clear_button = QPushButton("X")
        self.clear_button.setFixedSize(35, 35)
        self.clear_button.setStyleSheet("""
            QPushButton {
                background-color: grey;
                color: #000000;
                border: none;
                border-radius: 16px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        layout.addWidget(self.clear_button)
        
        # Result label (only for inferred lines; assumptions are always valid)
        self.result_label = None
        if self.line_type == "inferred":
            self.result_label = QLabel("⏳")
            self.result_label.setFixedSize(25, 25)
            self.result_label.setAlignment(Qt.Alignment(0x0004))
            self.result_label.setStyleSheet("background-color: #f8f9fa; color: #6c757d; border: 1px solid #ced4da; font-weight: bold; font-size: 12px;")
            layout.addWidget(self.result_label)
        
        self.setLayout(layout)
    
    def set_line_number(self, number):
        """Update the line number display"""
        self.line_number = number
        self.line_label.setText(f"{number}.")
        if self.line_type == "premise":
            self.statement_field.setPlaceholderText(f"Line {number}: Enter premise")
        else:
            self.statement_field.setPlaceholderText(f"Line {number}: Enter statement")
    
    def get_statement(self):
        """Get the current statement text"""
        return self.statement_field.text().strip()
    
    def set_statement(self, text):
        """Set the statement text"""
        self.statement_field.setText(text)
    
    def get_justification(self):
        """Get the current justification text"""
        if self.justification_field:
            return self.justification_field.text().strip()
        return ""
    
    def set_justification(self, text):
        """Set the justification text"""
        if self.justification_field:
            self.justification_field.setText(text)
    
    def set_result(self, result, is_error=False):
        """Set the result indicator"""
        if self.result_label:
            if is_error:
                self.result_label.setText("❌")
                self.result_label.setStyleSheet("background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; font-weight: bold; font-size: 12px;")
            elif result is True:
                self.result_label.setText("✅")
                self.result_label.setStyleSheet("background-color: #d4edda; color: #155724; border: 1px solid #c3e6cb; font-weight: bold; font-size: 12px;")
            elif result is False:
                self.result_label.setText("❌")
                self.result_label.setStyleSheet("background-color: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; font-weight: bold; font-size: 12px;")
            else:
                self.result_label.setText("⏳")
                self.result_label.setStyleSheet("background-color: #f8f9fa; color: #6c757d; border: 1px solid #ced4da; font-weight: bold; font-size: 12px;")


class IndentationSpacer(QWidget):
    """Widget for creating indentation in subproofs"""
    def __init__(self, level, parent=None):
        super().__init__(parent)
        self.setFixedWidth(20 * level)
        self.setStyleSheet("background-color: transparent;")


class LogicPaletteButton(QPushButton):
    """Custom button for logic palette with consistent styling"""
    def __init__(self, text, color="#6c757d", hover_color="#545b62", parent=None):
        super().__init__(text, parent)
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: {color};
                color: white;
                border: none;
                padding: 8px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {hover_color};
            }}
        """) 