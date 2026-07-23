import pandas as pd

from mapper.engine import detect_key_conflicts, run, write_rejects
from mapper.policy_rules import PolicyRules


def _canonical(rows):
    cols = ["policy_id", "holder", "country", "premium",
            "currency", "start_date", "term_months"]
    return pd.DataFrame(rows, columns=cols)


def test_computation_rules_add_derived_fields():
    df = _canonical([("P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12)])
    result = run(df, PolicyRules())
    row = result.valid.iloc[0]
    assert row["premium_eur"] == 117.0            # 100 * 1.17
    assert row["annualized_premium_eur"] == 117.0  # 12-month term
    assert row["policy_year"] == 2025


def test_validation_splits_valid_and_rejected():
    df = _canonical(
        [
            ("P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12),   # valid
            (None, "B", "FR", 50.0, "EUR", "2025-01-01", 12),    # no id
            ("P3", "C", "US", -5.0, "USD", "2025-01-01", 12),    # negative
            ("P4", "D", "DE", 10.0, "JPY", "2025-01-01", 12),    # bad currency
            ("P5", "E", "US", 10.0, "USD", "2025-01-01", 72),    # term too long
        ]
    )
    result = run(df, PolicyRules())

    assert result.report["valid_rows"] == 1
    assert result.report["rejected_rows"] == 4
    reasons = set(result.rejected["rejected_by"])
    assert reasons == {
        "policy_id_present",
        "premium_positive",
        "currency_accepted",
        "term_in_range",
    }


def test_report_counts_failures_per_rule():
    df = _canonical(
        [
            ("P1", "A", "GB", -1.0, "GBP", "2025-01-01", 12),
            ("P2", "B", "GB", -2.0, "GBP", "2025-01-01", 12),
        ]
    )
    result = run(df, PolicyRules())
    assert result.report["failures_by_rule"]["premium_positive"] == 2


def test_rejected_by_lists_every_violated_rule():
    # One row, three violations: negative premium, unknown currency, term
    # out of range. The error report must name all three (in rule order),
    # so the sender can fix the whole row in one pass.
    df = _canonical([("P1", "A", "GB", -5.0, "JPY", "2025-01-01", 72)])
    result = run(df, PolicyRules())

    assert result.rejected.iloc[0]["rejected_by"] == (
        "premium_positive; currency_accepted; term_in_range"
    )


def test_single_violation_stays_a_single_name():
    df = _canonical([("P1", "A", "GB", -5.0, "GBP", "2025-01-01", 12)])
    result = run(df, PolicyRules())
    assert result.rejected.iloc[0]["rejected_by"] == "premium_positive"


def test_report_breaks_down_acceptance_by_source():
    # Two sources: one clean, one sending a negative premium. The global rate
    # would say "75% fine"; the breakdown names the broken integration.
    cols = ["source", "policy_id", "holder", "country", "premium",
            "currency", "start_date", "term_months"]
    df = pd.DataFrame(
        [
            ("broker_csv", "P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12),
            ("broker_csv", "P2", "B", "GB", 200.0, "GBP", "2025-01-01", 12),
            ("legacy_json", "P3", "C", "FR", 50.0, "EUR", "2025-01-01", 12),
            ("legacy_json", "P4", "D", "FR", -5.0, "EUR", "2025-01-01", 12),
        ],
        columns=cols,
    )

    by_source = run(df, PolicyRules()).report["by_source"]

    assert by_source["broker_csv"]["acceptance_pct"] == 100.0
    assert by_source["legacy_json"] == {
        "input_rows": 2,
        "valid_rows": 1,
        "rejected_rows": 1,
        "acceptance_pct": 50.0,
    }


def test_report_without_a_source_column_is_empty_not_missing():
    df = _canonical([("P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12)])
    assert run(df, PolicyRules()).report["by_source"] == {}


def test_detects_a_policy_id_from_two_sources():
    canonical = pd.DataFrame(
        [
            ("broker_csv",  "P1", 100.0),
            ("legacy_json", "P1", 105.0),   # same policy, second source -> conflict
            ("broker_csv",  "P2", 50.0),    # single source -> fine
        ],
        columns=["source", "policy_id", "premium"],
    )

    conflicts = detect_key_conflicts(canonical)

    assert list(conflicts["policy_id"]) == ["P1"]
    row = conflicts.iloc[0]
    assert row["sources"] == ["broker_csv", "legacy_json"]
    assert row["source_count"] == 2
    assert row["row_count"] == 2


def test_no_conflicts_when_keys_are_source_unique():
    canonical = pd.DataFrame(
        [("broker_csv", "P1", 100.0), ("legacy_json", "P2", 50.0)],
        columns=["source", "policy_id", "premium"],
    )
    assert detect_key_conflicts(canonical).empty


def test_report_counts_key_conflicts():
    # P9 arrives from two sources; the report surfaces the count.
    df = pd.DataFrame(
        [
            ("broker_csv",  "P9", "A", "GB", 100.0, "GBP", "2025-01-01", 12),
            ("legacy_json", "P9", "A", "FR", 100.0, "EUR", "2025-01-01", 12),
        ],
        columns=["source", "policy_id", "holder", "country", "premium",
                 "currency", "start_date", "term_months"],
    )
    assert run(df, PolicyRules()).report["key_conflicts"] == 1


def test_write_rejects_roundtrips_with_reasons(tmp_path):
    df = _canonical(
        [
            ("P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12),   # valid
            ("P2", "B", "GB", -5.0, "JPY", "2025-01-01", 12),    # 2 violations
        ]
    )
    result = run(df, PolicyRules())
    path = tmp_path / "out" / "rejects.csv"  # parent dir created by the writer

    written = write_rejects(result.rejected, str(path))

    assert written == 1
    back = pd.read_csv(path)
    assert len(back) == 1
    assert back.iloc[0]["policy_id"] == "P2"
    assert back.iloc[0]["rejected_by"] == "premium_positive; currency_accepted"


def test_write_rejects_empty_still_writes_a_file(tmp_path):
    df = _canonical([("P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12)])
    result = run(df, PolicyRules())
    path = tmp_path / "rejects.csv"

    written = write_rejects(result.rejected, str(path))

    # Present-but-empty says "all accepted"; a missing file says nothing.
    assert written == 0
    assert path.exists()
    assert len(pd.read_csv(path)) == 0


def test_every_input_row_lands_in_valid_or_rejected():
    # Conservation across the split: nothing dropped, nothing duplicated.
    df = _canonical(
        [
            ("P1", "A", "GB", 100.0, "GBP", "2025-01-01", 12),
            (None, "B", "FR", 50.0, "EUR", "2025-01-01", 12),
            ("P3", "C", "US", -5.0, "JPY", "2025-01-01", 99),
        ]
    )
    result = run(df, PolicyRules())

    assert len(result.valid) + len(result.rejected) == len(df)
    assert result.report["valid_rows"] + result.report["rejected_rows"] == len(df)
