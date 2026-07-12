from fitch_core.proof_model import Proof

def main():
    print("Simple Proof Structure Test")
    print("=" * 30)
    
    # Create a proof
    proof = Proof()
    
    # Add premises
    proof.add_premise("P")
    proof.add_premise("P → Q")
    
    print(f"Premises: {[p.statement for p in proof.premises]}")
    
    # Add inferred line
    proof.add_line("Q", "→E 1,2")
    
    print(f"Inferred lines: {[l.statement for l in proof.lines]}")
    
    # Test line retrieval
    line3 = proof.get_line_by_number(3)
    print(f"Line 3: {line3}")
    
    print("Test completed successfully!")

if __name__ == "__main__":
    main() 