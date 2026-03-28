#!/usr/bin/env python3
"""
Test script for rule validation functionality.
Demonstrates the &E (conjunction elimination) rule validation.
"""

from rule_validator import RuleValidator

def test_conjunction_elimination():
    """Test the &E rule validation with various cases."""
    rv = RuleValidator()
    
    print("=== Testing &E (Conjunction Elimination) Rule ===\n")
    
    # Test case 1: Valid left conjunct extraction
    print("Test 1: Valid left conjunct extraction")
    premises = ["Cube(a)&Tet(b)"]
    conclusion = "Cube(a)"
    justification = "&E 1"
    result = rv.validate_rule("&E", conclusion, premises, justification, [1])
    print(f"Premise: {premises[0]}")
    print(f"Conclusion: {conclusion}")
    print(f"Justification: {justification}")
    print(f"Result: {result[0]} - {result[1]}")
    print()
    
    # Test case 2: Valid right conjunct extraction
    print("Test 2: Valid right conjunct extraction")
    premises = ["Cube(a)&Tet(b)"]
    conclusion = "Tet(b)"
    justification = "&E 1"
    result = rv.validate_rule("&E", conclusion, premises, justification, [1])
    print(f"Premise: {premises[0]}")
    print(f"Conclusion: {conclusion}")
    print(f"Justification: {justification}")
    print(f"Result: {result[0]} - {result[1]}")
    print()
    
    # Test case 3: Invalid conclusion (not a conjunct)
    print("Test 3: Invalid conclusion (not a conjunct)")
    premises = ["Cube(a)&Tet(b)"]
    conclusion = "Dodec(c)"
    justification = "&E 1"
    result = rv.validate_rule("&E", conclusion, premises, justification, [1])
    print(f"Premise: {premises[0]}")
    print(f"Conclusion: {conclusion}")
    print(f"Justification: {justification}")
    print(f"Result: {result[0]} - {result[1]}")
    print()
    
    # Test case 4: Invalid premise (not a conjunction)
    print("Test 4: Invalid premise (not a conjunction)")
    premises = ["Cube(a)"]
    conclusion = "Cube(a)"
    justification = "&E 1"
    result = rv.validate_rule("&E", conclusion, premises, justification, [1])
    print(f"Premise: {premises[0]}")
    print(f"Conclusion: {conclusion}")
    print(f"Justification: {justification}")
    print(f"Result: {result[0]} - {result[1]}")
    print()
    
    # Test case 5: Missing line number reference
    print("Test 5: Missing line number reference")
    premises = ["Cube(a)&Tet(b)"]
    conclusion = "Cube(a)"
    justification = "&E"
    result = rv.validate_rule("&E", conclusion, premises, justification, [])
    print(f"Premise: {premises[0]}")
    print(f"Conclusion: {conclusion}")
    print(f"Justification: {justification}")
    print(f"Result: {result[0]} - {result[1]}")
    print()
    
    # Test case 6: Complex conjunction
    print("Test 6: Complex conjunction")
    premises = ["(Cube(a)&Tet(b))&Dodec(c)"]
    conclusion = "Cube(a)&Tet(b)"
    justification = "&E 1"
    result = rv.validate_rule("&E", conclusion, premises, justification, [1])
    print(f"Premise: {premises[0]}")
    print(f"Conclusion: {conclusion}")
    print(f"Justification: {justification}")
    print(f"Result: {result[0]} - {result[1]}")
    print()

def test_justification_parsing():
    """Test the justification parsing functionality."""
    rv = RuleValidator()
    
    print("=== Testing Justification Parsing ===\n")
    
    test_cases = [
        "&E 1",
        "&I 1,2",
        "&E 1,3",
        "&E",
        "&I 1, 2",
        "&E 1, 2, 3"
    ]
    
    for justification in test_cases:
        rule, line_numbers = rv.parse_justification(justification)
        print(f"Justification: '{justification}'")
        print(f"  -> Rule: '{rule}'")
        print(f"  -> Line numbers: {line_numbers}")
        print()

if __name__ == "__main__":
    test_conjunction_elimination()
    test_justification_parsing()
    print("=== Rule Validation Framework Ready ===")
    print("The framework is now ready to validate &E rule applications in the Fitch Proof Checker!") 