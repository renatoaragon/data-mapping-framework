"""Business-rule primitives applied to the canonical model.

Mirrors the shape of a real rules framework: computation rules derive new
fields, validation rules decide whether a row is accepted.
"""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class ComputationRule:
    """Derive a canonical column from the others."""

    target: str
    compute: Callable[[pd.DataFrame], pd.Series]
    description: str = ""


@dataclass(frozen=True)
class ValidationRule:
    """Return a boolean Series: True where the row passes the rule."""

    name: str
    check: Callable[[pd.DataFrame], pd.Series]
    description: str = ""
