from mapper.app import build_canonical
from mapper.engine import run
from mapper.model import CANONICAL_COLUMNS
from mapper.policy_rules import PolicyRules


def test_all_four_sources_map_and_run():
    canonical = build_canonical()

    # Every source landed in the same schema.
    assert set(CANONICAL_COLUMNS).issubset(canonical.columns)
    assert set(canonical["source"]) == {
        "broker_csv",
        "legacy_json",
        "warehouse_sql",
        "lakehouse_parquet",
    }

    result = run(canonical, PolicyRules())
    # Some rows are deliberately dirty across the sources.
    assert result.report["valid_rows"] > 0
    assert result.report["rejected_rows"] > 0
    assert (
        result.report["valid_rows"] + result.report["rejected_rows"]
        == result.report["input_rows"]
    )
