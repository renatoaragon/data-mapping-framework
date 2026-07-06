import pandas as pd

from mapper.engine import map_to_canonical
from mapper.mapping import FieldMapping, SourceMapping
from mapper.model import CANONICAL_COLUMNS
from mapper.sources import BROKER_CSV, LEGACY_JSON
from mapper.transforms import to_float, upper


def test_maps_broker_csv_to_canonical():
    raw = pd.DataFrame(
        {
            "PolicyNo": ["BRK-1"],
            "Client": ["Acme"],
            "Ctry": ["gb"],
            "GrossPremium": ["1200.00"],
            "Ccy": ["gbp"],
            "InceptionDate": ["2025-01-15"],
            "TermMonths": ["12"],
        }
    )
    out = map_to_canonical(raw, BROKER_CSV)

    assert list(out.columns) == ["source", *CANONICAL_COLUMNS]
    row = out.iloc[0]
    assert row["policy_id"] == "BRK-1"
    assert row["country"] == "GB"      # upper transform
    assert row["currency"] == "GBP"    # upper transform
    assert row["premium"] == 1200.0    # to_float transform
    assert row["source"] == "broker_csv"


def test_different_source_maps_to_same_schema():
    raw = pd.DataFrame(
        {
            "id": ["LEG-1"],
            "holder_name": ["Umbrella"],
            "country_code": ["fr"],
            "premium_amount": ["890"],
            "currency": ["eur"],
            "start": ["2025-01-05"],
            "duration_months": ["12"],
        }
    )
    out = map_to_canonical(raw, LEGACY_JSON)
    assert list(out.columns) == ["source", *CANONICAL_COLUMNS]
    assert out.iloc[0]["country"] == "FR"


def test_missing_source_column_raises():
    raw = pd.DataFrame({"wrong_col": [1]})
    mapping = SourceMapping(
        name="broken",
        field_mappings=(FieldMapping("PolicyNo", "policy_id"),),
    )
    try:
        map_to_canonical(raw, mapping)
        raised = False
    except KeyError:
        raised = True
    assert raised


def test_transforms_coerce_bad_values_to_na():
    s = pd.Series(["1200", "abc", None])
    assert to_float(s).isna().tolist() == [False, True, True]
    assert upper(pd.Series(["gb", "  us "])).tolist() == ["GB", "US"]
