"""Reusable, composable column transforms used inside field mappings.

Each takes a pandas Series and returns a normalized Series. They coerce rather
than raise — bad values become NA/NaN so the validation layer can reject them
with a clear reason instead of the pipeline crashing.
"""

import pandas as pd


def identity(s: pd.Series) -> pd.Series:
    return s


def as_string(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip()


def upper(s: pd.Series) -> pd.Series:
    return s.astype("string").str.strip().str.upper()


def to_float(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce")


def to_int(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s, errors="coerce").astype("Int64")


def parse_date(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s, errors="coerce", format="mixed").dt.date
