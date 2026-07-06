import json

import pandas as pd

from mapper.readers import read_csv, read_json, read_parquet


def test_read_csv(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("a,b\n1,2\n", encoding="utf-8")
    df = read_csv(p)
    assert list(df.columns) == ["a", "b"]
    assert df.iloc[0]["a"] == "1"


def test_read_json(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps([{"a": 1}, {"a": 2}]), encoding="utf-8")
    df = read_json(p)
    assert df["a"].tolist() == [1, 2]


def test_read_parquet_roundtrip(tmp_path):
    p = tmp_path / "x.parquet"
    pd.DataFrame({"a": [1, 2]}).to_parquet(p, index=False)
    df = read_parquet(p)
    assert df["a"].tolist() == [1, 2]
