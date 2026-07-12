# predicate_registry.py

class PredicateRegistry:
    """Central registry for predicates (Tarski's World + generic FOL scheme letters)."""

    def __init__(self):
        # Define all predicates with their arity (number of arguments)
        self._predicates = {
            # Generic unary predicates (proof checking; not interpreted in Tarski worlds)
            'P': 1,
            'Q': 1,
            'R': 1,
            'A': 1,
            'B': 1,
            'C': 1,
            'D': 1,
            'Boy': 1,
            'Girl': 1,
            'Likes': 2,
            'Cube': 1, 'Tet': 1, 'Dodec': 1,
            'Small': 1, 'Medium': 1, 'Large': 1,
            'LeftOf': 2, 'RightOf': 2, 'FrontOf': 2, 'BackOf': 2,
            'SameCol': 2, 'SameRow': 2, 'Between': 3, 'Adjoins': 2,
            'Smaller': 2, 'SameSize': 2, 'Larger': 2
        }
        # Predicates allowed in formulas but intentionally hidden from the UI palette.
        self._hidden_predicates = {'P', 'Q', 'R', 'A', 'B', 'C', 'D', 'Boy', 'Girl', 'Likes'}
        # Generic scheme letters with flexible arity: they may be used as bare
        # 0-ary atoms (e.g. `Q`) or as predicates of any arity (`P(x)`, `P(x,y)`,
        # ...), unlike the Tarski predicates above which have a fixed arity.
        self._sentence_letters = {'P', 'Q', 'R', 'A', 'B', 'C', 'D'}
    
    def get_predicates(self):
        """Get all predicates as a dictionary {name: arity}"""
        return self._predicates.copy()

    def get_sentence_letters(self):
        """Scheme letters usable as bare 0-ary atomic sentences."""
        return set(self._sentence_letters)

    def is_sentence_letter(self, name):
        """True if `name` may be used as a bare 0-ary atomic sentence."""
        return name in self._sentence_letters

    def get_palette_predicates(self):
        """Get predicates shown in the UI palette (excludes hidden scheme predicates)."""
        return {
            name: arity
            for name, arity in self._predicates.items()
            if name not in self._hidden_predicates
        }
    
    def get_predicate_names(self):
        """Get list of all predicate names"""
        return list(self._predicates.keys())
    
    def get_predicate_arity(self, predicate_name):
        """Get the arity (number of arguments) for a predicate"""
        return self._predicates.get(predicate_name)
    
    def is_valid_predicate(self, predicate_name):
        """Check if a predicate name is valid"""
        return predicate_name in self._predicates
    
    def get_predicates_by_arity(self, arity):
        """Get all predicates with a specific arity"""
        return {name: arity for name, pred_arity in self._predicates.items() if pred_arity == arity}
    
    def get_unary_predicates(self):
        """Get all unary predicates (arity 1)"""
        return self.get_predicates_by_arity(1)
    
    def get_binary_predicates(self):
        """Get all binary predicates (arity 2)"""
        return self.get_predicates_by_arity(2)

# Global instance
predicate_registry = PredicateRegistry() 