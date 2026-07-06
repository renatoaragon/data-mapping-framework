"""Readers for the different input platforms/formats, each returning a DataFrame.

The rest of the framework is format-agnostic: once data is a DataFrame, the same
mapping and rules apply whether it came from a CSV, a JSON API, a warehouse
query, or a Parquet lakehouse file.
"""

import json
from pathlib import Path

import duckdb
import pandas as pd


def read_csv(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False, na_values=[""])


def read_json(path: str | Path) -> pd.DataFrame:
    with open(path, encoding="utf-8") as f:
        records = json.load(f)
    return pd.DataFrame(records)


def read_parquet(path: str | Path) -> pd.DataFrame:
    return pd.read_parquet(path)


def read_sql(conn: duckdb.DuckDBPyConnection, query: str) -> pd.DataFrame:
    return conn.execute(query).df()
