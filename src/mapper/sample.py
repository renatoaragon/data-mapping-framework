"""Load the four sample sources — one per platform/format — as raw DataFrames.

CSV and JSON are committed files; the warehouse (DuckDB) and lakehouse (Parquet)
are built at runtime so the repo runs with no external services.
"""

import tempfile
from pathlib import Path

import duckdb
import pandas as pd

from mapper.readers import read_csv, read_json, read_parquet, read_sql
from mapper.sources import (
    BROKER_CSV,
    LAKEHOUSE_PARQUET,
    LEGACY_JSON,
    WAREHOUSE_SQL,
)

DATA_DIR = Path(__file__).resolve().parents[2] / "data"

_WAREHOUSE_ROWS = [
    ("WH-500", "Stark Industries", "US", 5400.00, "USD", "2025-01-08", 24),
    ("WH-501", "Wayne Ent", "GB", 7200.00, "GBP", "2025-02-20", 12),
    ("WH-502", "Cyberdyne", "US", 1000.00, "USD", "2025-03-15", 72),
]

_LAKEHOUSE_ROWS = [
    ("LK-900", "Tyrell Corp", "FR", 1500.00, "EUR", "2025-01-25", 12),
    ("LK-901", "Oscorp", "GB", 2600.00, "GBP", "2025-02-18", 18),
]

_COLUMNS = [
    "policy_id", "holder", "country", "premium",
    "currency", "start_date", "term_months",
]


def _build_warehouse() -> pd.DataFrame:
    conn = duckdb.connect(":memory:")
    conn.execute(
        """
        create table policies (
            policy_id varchar, holder varchar, country varchar,
            premium double, currency varchar, start_date varchar, term_months integer
        )
        """
    )
    conn.executemany("insert into policies values (?,?,?,?,?,?,?)", _WAREHOUSE_ROWS)
    return read_sql(conn, "select * from policies")


def _build_lakehouse() -> pd.DataFrame:
    df = pd.DataFrame(_LAKEHOUSE_ROWS, columns=_COLUMNS)
    path = Path(tempfile.gettempdir()) / "lakehouse_policies.parquet"
    df.to_parquet(path, index=False)
    return read_parquet(path)


def load_sources() -> list[tuple]:
    """Return [(SourceMapping, raw_df), ...] for all four platforms."""
    return [
        (BROKER_CSV, read_csv(DATA_DIR / "broker_policies.csv")),
        (LEGACY_JSON, read_json(DATA_DIR / "legacy_policies.json")),
        (WAREHOUSE_SQL, _build_warehouse()),
        (LAKEHOUSE_PARQUET, _build_lakehouse()),
    ]
