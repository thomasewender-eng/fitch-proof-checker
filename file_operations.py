"""
File Operations for Fitch Proof Checker
======================================

This module handles file operations including saving, loading, and serialization
of proofs in various formats.

Functions:
    - save_proof_to_file: Save proof to file
    - load_proof_from_file: Load proof from file
    - export_proof_to_json: Export proof to JSON format
    - import_proof_from_json: Import proof from JSON format

Author: [Your Name]
Date: [Current Date]
Version: 1.0
"""

import json
import os
from typing import Dict, Any, Optional
from proof_structure import Proof


class ProofFileManager:
    """Manages file operations for proofs"""
    
    def __init__(self):
        self.default_extension = ".proof"
        self.supported_formats = [".proof", ".json"]
    
    def save_proof_to_file(self, proof: Proof, filepath: str) -> bool:
        """
        Save a proof to a file
        
        Args:
            proof: The proof object to save
            filepath: Path where to save the file
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            # Ensure proper file extension
            if not any(filepath.endswith(ext) for ext in self.supported_formats):
                filepath += self.default_extension
            
            # Export proof to JSON
            proof_data = proof.export_to_json()
            
            # Add metadata
            proof_data["metadata"] = {
                "version": "1.0",
                "format": "fitch_proof",
                "created_by": "Fitch Proof Checker"
            }
            
            # Write to file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(proof_data, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            print(f"Error saving proof: {e}")
            return False
    
    def load_proof_from_file(self, filepath: str) -> Optional[Proof]:
        """
        Load a proof from a file
        
        Args:
            filepath: Path to the file to load
            
        Returns:
            Proof: The loaded proof object, or None if failed
        """
        try:
            if not os.path.exists(filepath):
                print(f"File not found: {filepath}")
                return None
            
            # Read file
            with open(filepath, 'r', encoding='utf-8') as f:
                proof_data = json.load(f)
            
            # Create new proof and import data
            proof = Proof()
            proof.import_from_json(proof_data)
            
            return proof
            
        except Exception as e:
            print(f"Error loading proof: {e}")
            return None
    
    def export_proof_to_json(self, proof: Proof) -> Dict[str, Any]:
        """
        Export proof to JSON format
        
        Args:
            proof: The proof object to export
            
        Returns:
            Dict: JSON representation of the proof
        """
        return proof.export_to_json()
    
    def import_proof_from_json(self, proof_data: Dict[str, Any]) -> Optional[Proof]:
        """
        Import proof from JSON format
        
        Args:
            proof_data: JSON data representing the proof
            
        Returns:
            Proof: The imported proof object, or None if failed
        """
        try:
            proof = Proof()
            proof.import_from_json(proof_data)
            return proof
        except Exception as e:
            print(f"Error importing proof from JSON: {e}")
            return None
    
    def validate_proof_file(self, filepath: str) -> bool:
        """
        Validate that a file contains a valid proof
        
        Args:
            filepath: Path to the file to validate
            
        Returns:
            bool: True if valid, False otherwise
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Check required fields
            required_fields = ["premises", "lines"]
            for field in required_fields:
                if field not in data:
                    return False
            
            return True
            
        except Exception:
            return False
    
    def get_proof_info(self, filepath: str) -> Optional[Dict[str, Any]]:
        """
        Get basic information about a proof file
        
        Args:
            filepath: Path to the proof file
            
        Returns:
            Dict: Information about the proof, or None if failed
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            info = {
                "premises_count": len(data.get("premises", [])),
                "lines_count": len(data.get("lines", [])),
                "subproofs_count": len(data.get("subproofs", [])),
                "metadata": data.get("metadata", {})
            }
            
            return info
            
        except Exception as e:
            print(f"Error getting proof info: {e}")
            return None


# Convenience functions for backward compatibility
def save_proof_to_file(proof: Proof, filepath: str) -> bool:
    """Save proof to file (convenience function)"""
    manager = ProofFileManager()
    return manager.save_proof_to_file(proof, filepath)


def load_proof_from_file(filepath: str) -> Optional[Proof]:
    """Load proof from file (convenience function)"""
    manager = ProofFileManager()
    return manager.load_proof_from_file(filepath)


def export_proof_to_json(proof: Proof) -> Dict[str, Any]:
    """Export proof to JSON (convenience function)"""
    manager = ProofFileManager()
    return manager.export_proof_to_json(proof)


def import_proof_from_json(proof_data: Dict[str, Any]) -> Optional[Proof]:
    """Import proof from JSON (convenience function)"""
    manager = ProofFileManager()
    return manager.import_proof_from_json(proof_data) 