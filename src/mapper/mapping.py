"""Declarative source-to-canonical mappings."""

from collections.abc import Callable
from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class FieldMapping:
    """Map one source column onto one canonical field, via a transform."""

    source: str
    target: str
    transform: Callable[[pd.Series], pd.Series] | None = None


@dataclass(frozen=True)
class SourceMapping:
    """A named platform/source and how its columns map to the canonical model."""

    name: str
    field_mappings: tuple[FieldMapping, ...]
