# Fitch Proof Checker - Modular Architecture

## Overview

The Fitch Proof Checker has been refactored into a modular architecture with clear separation of concerns. This document outlines the complete file structure and the responsibilities of each module.

## File Structure

```
FitchProofChecker/
├── FitchProofChecker.py          # Main application entry point and UI orchestration
├── proof_structure.py            # Core proof data structures and logic
├── ui_components.py              # Reusable UI components and widgets
├── file_operations.py            # File I/O and serialization
├── text_processing.py            # Text processing and input handling
├── config.py                     # Application configuration and constants
├── predicate_parser.py           # Predicate logic parsing (existing)
├── predicate_evaluator.py        # Predicate logic evaluation (existing)
├── predicate_registry.py         # Predicate registry (existing)
├── rule_validator.py             # Rule validation (existing)
├── test_proof_structure.py       # Test suite for proof structure
├── simple_test.py                # Simple test examples
└── ARCHITECTURE.md               # This file
```

## Module Responsibilities

### 1. **FitchProofChecker.py** - Main Application
**Purpose**: Application entry point and UI orchestration

**Responsibilities**:
- Main window setup and layout
- UI event handling and coordination
- Integration between UI and proof structure
- Application lifecycle management

**Key Classes**:
- `MainWindow`: Main application window
- `FitchProofChecker`: Legacy widget (can be removed)

**Dependencies**:
- All other modules

### 2. **proof_structure.py** - Core Proof Logic
**Purpose**: Core data structures for representing proofs

**Responsibilities**:
- Proof data model
- Subproof management
- Line numbering and organization
- Rule validation logic
- Proof analysis and querying

**Key Classes**:
- `ProofLine`: Individual proof lines
- `Subproof`: Subproof containers
- `Proof`: Main proof structure

**Dependencies**:
- None (pure logic)

### 3. **ui_components.py** - UI Components
**Purpose**: Reusable UI components and widgets

**Responsibilities**:
- Custom widgets for proof lines
- Focus tracking components
- Styled UI elements
- Indentation and layout helpers

**Key Classes**:
- `FocusTrackingLineEdit`: Custom QLineEdit with focus tracking
- `ProofLineWidget`: Complete proof line widget
- `IndentationSpacer`: Subproof indentation
- `LogicPaletteButton`: Styled logic buttons

**Dependencies**:
- PyQt5

### 4. **file_operations.py** - File I/O
**Purpose**: File operations and serialization

**Responsibilities**:
- Save/load proof files
- JSON serialization/deserialization
- File format validation
- Proof metadata management

**Key Classes**:
- `ProofFileManager`: File operation manager

**Dependencies**:
- `proof_structure.py`
- Standard library (json, os)

### 5. **text_processing.py** - Text Processing
**Purpose**: Text processing and input handling

**Responsibilities**:
- Logical symbol conversion
- Text insertion and manipulation
- Justification parsing
- Input validation

**Key Classes**:
- `TextProcessor`: Text processing utilities

**Dependencies**:
- PyQt5.QtWidgets

### 6. **config.py** - Configuration
**Purpose**: Application configuration and constants

**Responsibilities**:
- Application settings
- UI styling and colors
- Constants and limits
- Error messages

**Key Content**:
- Color schemes
- Styling templates
- Configuration constants
- Error/success messages

**Dependencies**:
- None (pure configuration)

## Benefits of This Architecture

### 1. **Separation of Concerns**
- Each module has a single, well-defined responsibility
- UI logic is separate from business logic
- File operations are isolated from UI components

### 2. **Reusability**
- `proof_structure.py` can be used in other applications
- `ui_components.py` provides reusable widgets
- `text_processing.py` can be used for other text-based applications

### 3. **Testability**
- Each module can be tested independently
- No UI dependencies for core logic testing
- Clear interfaces between modules

### 4. **Maintainability**
- Changes to one module don't affect others
- Easy to locate and fix issues
- Clear dependency relationships

### 5. **Extensibility**
- Easy to add new features to specific modules
- New UI components can be added without affecting logic
- New file formats can be added to file_operations.py

## Module Dependencies

```
FitchProofChecker.py
├── proof_structure.py
├── ui_components.py
├── file_operations.py
├── text_processing.py
├── config.py
└── [existing modules]

proof_structure.py
└── (no dependencies)

ui_components.py
└── PyQt5

file_operations.py
├── proof_structure.py
└── standard library

text_processing.py
└── PyQt5.QtWidgets

config.py
└── (no dependencies)
```

## Usage Examples

### Using Proof Structure Independently
```python
from proof_structure import Proof

# Create and manipulate proofs without UI
proof = Proof()
proof.add_premise("P")
proof.add_premise("P → Q")
proof.add_line("Q", "→E 1,2")

# Validate rules
is_valid, message = proof.validate_implication_elimination(3, 1, 2)
```

### Using File Operations
```python
from file_operations import ProofFileManager
from proof_structure import Proof

manager = ProofFileManager()
proof = Proof()
# ... add lines to proof ...

# Save and load
manager.save_proof_to_file(proof, "my_proof.proof")
loaded_proof = manager.load_proof_from_file("my_proof.proof")
```

### Using Text Processing
```python
from text_processing import TextProcessor

processor = TextProcessor()
converted = processor.convert_logical_symbols("P & Q -> R")
# Result: "P ∧ Q → R"

rule, lines = processor.parse_justification("→E 1,2")
# Result: ("→E", [1, 2])
```

### Using UI Components
```python
from ui_components import ProofLineWidget

# Create a proof line widget
line_widget = ProofLineWidget(1, "inferred")
line_widget.set_statement("P ∧ Q")
line_widget.set_justification("∧I 1,2")
```

## Future Extensions

### 1. **Additional File Formats**
- Add LaTeX export to `file_operations.py`
- Add PDF generation capabilities
- Support for other proof formats

### 2. **Enhanced UI Components**
- Add drag-and-drop functionality
- Create proof templates
- Add proof visualization components

### 3. **Advanced Text Processing**
- Add syntax highlighting
- Implement auto-completion
- Add proof suggestion features

### 4. **Extended Proof Structure**
- Add support for more logical systems
- Implement proof templates
- Add proof statistics and analysis

### 5. **Configuration Management**
- Add user preferences
- Implement themes
- Add localization support

## Testing Strategy

### Unit Tests
- Each module has its own test suite
- Core logic is tested without UI dependencies
- File operations are tested with mock files

### Integration Tests
- Test module interactions
- Test complete proof workflows
- Test UI integration

### End-to-End Tests
- Test complete application functionality
- Test user workflows
- Test file save/load cycles

## Conclusion

This modular architecture provides a solid foundation for the Fitch Proof Checker application. It separates concerns effectively, makes the codebase maintainable and testable, and provides clear paths for future enhancements. Each module has a well-defined responsibility and can be developed, tested, and maintained independently. 