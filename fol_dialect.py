"""
First-order vocabulary for this checker (Barwise & Etchemendy–style).

Variables: t, u, v, w, x, y, z, optionally with numeric subscripts (one token: u23, z6).
Names (individual constants): a–f, or n followed by one or more digits (n1, n2, ...).
"""

import re
from typing import Iterator

# Quantified variables: one of t–z, optional digits (subscript).
FOL_VARIABLE_RE = re.compile(r"^[tuvwxyz]\d*$")

# Individual constants: single letter a–f, or n + digits.
FOL_NAME_RE = re.compile(r"^([abcdef]|n\d+)$")


def is_fol_variable(s: str) -> bool:
    return bool(s and FOL_VARIABLE_RE.match(s))


def is_fol_name(s: str) -> bool:
    return bool(s and FOL_NAME_RE.match(s))


def is_fol_atomic_term(s: str) -> bool:
    """A predicate argument or identity side may be a variable or a name."""
    return is_fol_variable(s) or is_fol_name(s)


def iter_dialect_names() -> Iterator[str]:
    """Finite universe of names to try for vacuous ∀ (e.g. ∀x P(a) with x not free)."""
    for c in "abcdef":
        yield c
    for i in range(1, 100):
        yield f"n{i}"


def validate_quantifier_variable(name: str, *, context: str = "quantifier") -> None:
    if not is_fol_variable(name):
        raise ValueError(
            f"Invalid {context} variable '{name}': in this dialect variables are "
            "t, u, v, w, x, y, z, optionally with numeric subscripts (e.g. x, u23, z6)"
        )


def validate_predicate_argument(name: str) -> None:
    if not is_fol_atomic_term(name):
        raise ValueError(
            f"Invalid predicate argument '{name}': use a variable (t-z, optional digits) "
            "or a name (a-f, or n followed by digits, e.g. n1)"
        )
