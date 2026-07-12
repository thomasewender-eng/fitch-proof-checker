#!/usr/bin/env python3
"""
Test Script for Proof Structure
===============================

This script demonstrates the benefits of having the proof structure
separated from the UI. It shows how the proof classes can be used
independently for testing, validation, and other applications.

Author: [Your Name]
Date: [Current Date]
"""

from fitch_core.proof_model import Proof, ProofLine, Subproof
import json

def test_basic_proof_creation():
    """Test basic proof creation and line management"""
    print("=== Testing Basic Proof Creation ===")
    
    # Create a new proof
    proof = Proof()
    
    # Add premises
    premise1 = proof.add_premise("P")
    premise2 = proof.add_premise("P → Q")
    
    print(f"Premises: {[p.statement for p in proof.premises]}")
    print(f"Premise line numbers: {[p.line_number for p in proof.premises]}")
    
    # Add inferred lines
    line1 = proof.add_line("Q", "→E 1,2")
    
    print(f"Inferred lines: {[l.statement for l in proof.lines]}")
    print(f"Line numbers: {[l.line_number for l in proof.lines]}")
    
    # Test line retrieval
    retrieved_line = proof.get_line_by_number(3)
    print(f"Retrieved line 3: {retrieved_line}")
    
    return proof

def test_subproof_creation():
    """Test subproof creation and nesting"""
    print("\n=== Testing Subproof Creation ===")
    
    proof = Proof()
    
    # Add a premise
    proof.add_premise("A")
    
    # Start a subproof
    subproof_line, subproof = proof.start_subproof("B", "Assumption")
    
    # Add lines within the subproof
    line1 = proof.add_line("B ∧ B", "∧I 2,2")
    line2 = proof.add_line("B", "∧E 3")
    
    # End the subproof and add conclusion
    proof.end_current_subproof()
    conclusion = proof.add_line("A → B", "→I 2-4")
    
    print(f"All lines: {[l.statement for l in proof.get_all_lines()]}")
    print(f"Subproofs: {len(proof.subproofs)}")
    
    # Test subproof validation
    is_valid, message = proof.validate_implication_introduction(5)
    print(f"→I validation: {is_valid} - {message}")
    
    return proof

def test_nested_subproofs():
    """Test nested subproofs"""
    print("\n=== Testing Nested Subproofs ===")
    
    proof = Proof()
    
    # Add premise
    proof.add_premise("P")
    
    # Start outer subproof
    outer_line, outer_subproof = proof.start_subproof("Q", "Assumption")
    
    # Start nested subproof
    nested_line, nested_subproof = proof.start_subproof("R", "Assumption")
    
    # Add line in nested subproof
    proof.add_line("R ∧ R", "∧I 3,3")
    
    # End nested subproof
    proof.end_current_subproof()
    
    # Add line in outer subproof
    proof.add_line("Q → R", "→I 3-5")
    
    # End outer subproof
    proof.end_current_subproof()
    
    # Add conclusion
    proof.add_line("P → (Q → R)", "→I 2-6")
    
    print(f"All lines: {[l.statement for l in proof.get_all_lines()]}")
    print(f"Subproof depths: {[s.get_depth() for s in proof.subproofs]}")
    
    return proof

def test_rule_validation():
    """Test various rule validations"""
    print("\n=== Testing Rule Validation ===")
    
    proof = Proof()
    
    # Test →E (modus ponens)
    premise1 = proof.add_premise("A → B")
    premise2 = proof.add_premise("A")
    conclusion = proof.add_line("B", "→E 1,2")
    
    is_valid, message = proof.validate_implication_elimination(conclusion.line_number, premise1.line_number, premise2.line_number)
    print(f"→E validation: {is_valid} - {message}")
    
    # Test ∧I
    premise3 = proof.add_premise("C")
    premise4 = proof.add_premise("D")
    conjunction = proof.add_line("C ∧ D", "∧I 3,4")
    
    is_valid, message = proof.validate_conjunction_introduction(conjunction.line_number, premise3.line_number, premise4.line_number)
    print(f"∧I validation: {is_valid} - {message}")

    # Test ∧E
    elimination = proof.add_line("C", "∧E 6")
    is_valid, message = proof.validate_conjunction_elimination(elimination.line_number, conjunction.line_number)
    print(f"∧E validation: {is_valid} - {message}")

    # Test line-level validation dispatch
    is_valid, message = proof.validate_line(conjunction.line_number)
    print(f"Line {conjunction.line_number} validation: {is_valid} - {message}")
    is_valid, message = proof.validate_line(elimination.line_number)
    print(f"Line {elimination.line_number} validation: {is_valid} - {message}")
    
    return proof

def test_json_export_import():
    """Test JSON export and import functionality"""
    print("\n=== Testing JSON Export/Import ===")
    
    # Create a proof
    original_proof = Proof()
    original_proof.add_premise("P")
    original_proof.add_premise("P → Q")
    original_proof.add_line("Q", "→E 1,2")
    
    # Export to JSON
    json_data = original_proof.export_to_json()
    print(f"Exported JSON: {json.dumps(json_data, indent=2)}")
    
    # Import to new proof
    new_proof = Proof()
    new_proof.import_from_json(json_data)
    
    print(f"Original premises: {[p.statement for p in original_proof.premises]}")
    print(f"Imported premises: {[p.statement for p in new_proof.premises]}")
    print(f"Original lines: {[l.statement for l in original_proof.lines]}")
    print(f"Imported lines: {[l.statement for l in new_proof.lines]}")
    
    return original_proof, new_proof

def test_proof_analysis():
    """Test proof analysis capabilities"""
    print("\n=== Testing Proof Analysis ===")
    
    proof = Proof()
    
    # Create a complex proof
    proof.add_premise("A")
    proof.add_premise("B")
    
    # Start subproof
    subproof_line, subproof = proof.start_subproof("C", "Assumption")
    proof.add_line("C ∧ C", "∧I 3,3")
    proof.add_line("C", "∧E 4")
    proof.end_current_subproof()
    
    # Add conclusion
    conclusion = proof.add_line("A → C", "→I 3-5")
    
    # Analyze the proof
    print(f"Total lines: {len(proof.get_all_lines())}")
    print(f"Premises: {len(proof.premises)}")
    print(f"Inferred lines: {len(proof.lines)}")
    print(f"Subproofs: {len(proof.subproofs)}")
    
    # Find subproof containing line 4
    subproof_4 = proof.get_subproof_containing_line(4)
    if subproof_4:
        print(f"Line 4 is in subproof starting at line {subproof_4.start_line.line_number}")
    
    # Get subproof range
    start, end = proof.get_subproof_range(subproof)
    print(f"Subproof range: {start} - {end}")
    
    return proof

def main():
    """Run all tests"""
    print("Proof Structure Test Suite")
    print("=" * 50)
    
    # Run all tests
    test_basic_proof_creation()
    test_subproof_creation()
    test_nested_subproofs()
    test_rule_validation()
    test_json_export_import()
    test_proof_analysis()
    
    print("\n" + "=" * 50)
    print("All tests completed successfully!")
    print("\nBenefits of separated proof structure:")
    print("1. Can be used independently of UI")
    print("2. Easy to test and validate")
    print("3. Can be serialized/deserialized")
    print("4. Supports complex proof analysis")
    print("5. Modular and reusable")

if __name__ == "__main__":
    main() 