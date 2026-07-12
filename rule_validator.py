# rule_validator.py

from typing import List, Dict, Tuple, Optional, Union
from fitch_core.predicate_parser import PredicateParser

class RuleValidator:
    def __init__(self):
        self.parser = PredicateParser()
        
    def validate_rule(self, rule: str, conclusion: str, premises: List[str], 
                     justification: str, line_numbers: List[int]) -> Tuple[bool, str]:
        """
        Validate a rule application.
        
        Args:
            rule: The rule being applied (e.g., "&E", "&I", etc.)
            conclusion: The conclusion statement
            premises: List of premise statements
            justification: The justification text (e.g., "&E 1" means apply &E to line 1)
            line_numbers: List of line numbers referenced in justification
            
        Returns:
            Tuple of (is_valid: bool, error_message: str)
        """
        # Handle both Unicode and ASCII symbols for rules
        if rule in ["&E", "∧E"]:
            return self._validate_conjunction_elimination(conclusion, premises, justification, line_numbers)
        elif rule in ["&I", "∧I"]:
            return self._validate_conjunction_introduction(conclusion, premises, justification, line_numbers)
        elif rule in ["|I", "∨I"]:
            return self._validate_disjunction_introduction(conclusion, premises, justification, line_numbers)
        elif rule in ["|E", "∨E"]:
            return self._validate_disjunction_elimination(conclusion, premises, justification, line_numbers)
        # Add more rules here as needed
        else:
            return False, f"Unknown rule: {rule}"
    
    def _validate_conjunction_elimination(self, conclusion: str, premises: List[str], 
                                        justification: str, line_numbers: List[int]) -> Tuple[bool, str]:
        """
        Validate &E (conjunction elimination) rule.
        
        &E allows you to derive either conjunct from a conjunction.
        If you have A&B, you can derive A or B.
        """
        if not line_numbers:
            return False, "&E requires a line number reference"
        
        if len(line_numbers) != 1:
            return False, "&E requires exactly one line number reference"
        
        # Get the premise line (the conjunction)
        premise_line = line_numbers[0] - 1  # Convert to 0-based index
        if premise_line >= len(premises):
            return False, f"Line {line_numbers[0]} does not exist"
        
        conjunction_statement = premises[premise_line]
        
        try:
            # Parse the conjunction
            parsed_conjunction = self.parser.parse(conjunction_statement)
            
            # Check if it's actually a conjunction
            if not self._is_conjunction(parsed_conjunction):
                return False, f"Line {line_numbers[0]} is not a conjunction"
            
            # Parse the conclusion
            parsed_conclusion = self.parser.parse(conclusion)
            
            if len(parsed_conjunction) < 3:
                return False, f"Invalid conjunction structure: {conjunction_statement}"
            flat_conjuncts = self._parsed_flat_conjuncts(parsed_conjunction)

            for part in flat_conjuncts:
                if self._expressions_equal(parsed_conclusion, part):
                    return True, "Valid &E application"
            return False, f"Conclusion is not a conjunct of {conjunction_statement}"
                
        except Exception as e:
            return False, f"Error parsing statements: {str(e)}"
    
    def _validate_conjunction_introduction(self, conclusion: str, premises: List[str], 
                                         justification: str, line_numbers: List[int]) -> Tuple[bool, str]:
        """
        Validate &I (conjunction introduction) rule.
        
        &I allows you to combine two statements into a conjunction.
        If you have A and B, you can derive A&B.
        """
        if len(line_numbers) != 2:
            return False, "&I requires exactly two line number references"
        
        # Get the two premise lines
        line1 = line_numbers[0] - 1
        line2 = line_numbers[1] - 1
        
        if line1 >= len(premises) or line2 >= len(premises):
            return False, "Referenced line does not exist"
        
        statement1 = premises[line1]
        statement2 = premises[line2]
        
        try:
            # Parse the conclusion
            parsed_conclusion = self.parser.parse(conclusion)
            
            # Check if conclusion is a conjunction
            if not self._is_conjunction(parsed_conclusion):
                return False, "Conclusion is not a conjunction"
            
            # Parse the premises
            parsed_statement1 = self.parser.parse(statement1)
            parsed_statement2 = self.parser.parse(statement2)
            
            # Check if the conjuncts match the premises (in either order)
            if len(parsed_conclusion) < 3:
                return False, "Invalid conjunction structure in conclusion"
            left_conjunct = parsed_conclusion[1]
            right_conjunct = parsed_conclusion[2]
            
            if ((self._expressions_equal(parsed_statement1, left_conjunct) and 
                 self._expressions_equal(parsed_statement2, right_conjunct)) or
                (self._expressions_equal(parsed_statement1, right_conjunct) and 
                 self._expressions_equal(parsed_statement2, left_conjunct))):
                return True, "Valid &I application"
            else:
                return False, "Conclusion does not match the conjunction of the referenced lines"
                
        except Exception as e:
            return False, f"Error parsing statements: {str(e)}"
    
    def _validate_disjunction_introduction(self, conclusion: str, premises: List[str], 
                                         justification: str, line_numbers: List[int]) -> Tuple[bool, str]:
        """
        Validate ∨I (disjunction introduction) rule.
        
        ∨I allows you to derive a disjunction from either disjunct.
        If you have A, you can derive A∨B for any B.
        If you have B, you can derive A∨B for any A.
        """
        if not line_numbers:
            return False, "∨I requires a line number reference"
        
        if len(line_numbers) != 1:
            return False, "∨I requires exactly one line number reference"
        
        # Get the premise line (the disjunct)
        premise_line = line_numbers[0] - 1  # Convert to 0-based index
        if premise_line >= len(premises):
            return False, f"Line {line_numbers[0]} does not exist"
        
        disjunct_statement = premises[premise_line]
        
        try:
            # Parse the conclusion
            parsed_conclusion = self.parser.parse(conclusion)
            
            # Check if conclusion is a disjunction
            if not self._is_disjunction(parsed_conclusion):
                return False, "Conclusion is not a disjunction"
            
            # Parse the premise
            parsed_disjunct = self.parser.parse(disjunct_statement)
            
            # Check if the premise is one of the disjuncts
            if len(parsed_conclusion) < 3:
                return False, "Invalid disjunction structure in conclusion"
            left_disjunct = parsed_conclusion[1]
            right_disjunct = parsed_conclusion[2]
            
            if self._expressions_equal(parsed_disjunct, left_disjunct):
                return True, "Valid ∨I application (left disjunct)"
            elif self._expressions_equal(parsed_disjunct, right_disjunct):
                return True, "Valid ∨I application (right disjunct)"
            else:
                return False, f"Premise is not a disjunct of {conclusion}"
                
        except Exception as e:
            return False, f"Error parsing statements: {str(e)}"
    
    def _validate_disjunction_elimination(self, conclusion: str, premises: List[str], 
                                        justification: str, line_numbers: List[int]) -> Tuple[bool, str]:
        """
        Validate ∨E (disjunction elimination) rule.
        
        ∨E allows you to derive a conclusion from a disjunction using proof by cases.
        This is a complex rule that requires subproofs, so for now we'll return a placeholder.
        """
        return False, "∨E rule not yet implemented (requires subproof support)"
    
    def _is_conjunction(self, parsed_expression) -> bool:
        """Check if a parsed expression is a conjunction (A&B or A∧B)."""
        return (isinstance(parsed_expression, list) and 
                len(parsed_expression) == 3 and 
                parsed_expression[0] in ['&', '∧'])

    def _parsed_flat_conjuncts(self, parsed_expression):
        """Operands of a (possibly nested) ∧-tree, left-to-right; None if not a conjunction."""
        if not self._is_conjunction(parsed_expression):
            return None

        def fragments(expr):
            if self._is_conjunction(expr):
                return fragments(expr[1]) + fragments(expr[2])
            return [expr]

        return fragments(parsed_expression[1]) + fragments(parsed_expression[2])
    
    def _is_disjunction(self, parsed_expression) -> bool:
        """Check if a parsed expression is a disjunction (A|B or A∨B)."""
        return (isinstance(parsed_expression, list) and 
                len(parsed_expression) == 3 and 
                parsed_expression[0] in ['|', '∨'])
    
    def _expressions_equal(self, expr1, expr2) -> bool:
        """Check if two parsed expressions are equal."""
        if type(expr1) != type(expr2):
            return False
        
        if isinstance(expr1, str):
            return expr1 == expr2
        elif isinstance(expr1, tuple):
            return expr1 == expr2
        elif isinstance(expr1, list):
            if len(expr1) != len(expr2):
                return False
            return all(self._expressions_equal(e1, e2) for e1, e2 in zip(expr1, expr2))
        
        return False
    
    def parse_justification(self, justification: str) -> Tuple[str, List[int]]:
        """
        Parse a justification string to extract the rule and line numbers.
        
        Examples:
            "&E 1" -> ("&E", [1])
            "&I 1,2" -> ("&I", [1, 2])
            "∧E 1" -> ("∧E", [1])
            "∧I 1,2" -> ("∧I", [1, 2])
            "∨I1" -> ("∨I", [1])
            "∨I 1" -> ("∨I", [1])
            "&E1,2" -> ("&E", [1, 2])
        """
        justification = justification.strip()
        if not justification:
            return "", []
        
        # Define the rules we support (both Unicode and ASCII versions)
        rules = ["&E", "&I", "∧E", "∧I", "∨E", "∨I", "|E", "|I", "→E", "→I", "->E", "->I", "¬E", "¬I", "!E", "!I", "∀E", "∀I", "@E", "@I", "∃E", "∃I", "€E", "€I"]
        
        # Find the rule at the beginning of the string
        rule = ""
        remaining_text = justification
        
        for r in rules:
            if justification.startswith(r):
                rule = r
                remaining_text = justification[len(r):].strip()
                break
        
        if not rule:
            return "", []
        
        line_numbers = []
        
        if remaining_text:
            # Parse line numbers (can be comma-separated)
            line_parts = remaining_text.split(',')
            for part in line_parts:
                try:
                    line_numbers.append(int(part.strip()))
                except ValueError:
                    # If we can't parse a number, ignore it
                    pass
        
        return rule, line_numbers 