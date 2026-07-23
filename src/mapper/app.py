"""Demo: ingest four platforms, map to canonical, apply rules, print the result."""

import argparse

import pandas as pd

from mapper.engine import detect_key_conflicts, map_to_canonical, run, write_rejects
from mapper.policy_rules import PolicyRules
from mapper.sample import load_sources


def build_canonical() -> pd.DataFrame:
    """Map every source into the canonical model and stack them."""
    frames = [map_to_canonical(raw, mapping) for mapping, raw in load_sources()]
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Map sources to canonical and apply rules.")
    parser.add_argument(
        "--rejects-out",
        default=None,
        help="write the rejection report (every rejected row + rejected_by) to this CSV",
    )
    args = parser.parse_args()

    canonical = build_canonical()
    result = run(canonical, PolicyRules())

    if args.rejects_out:
        written = write_rejects(result.rejected, args.rejects_out)
        print(f"Rejection report: {written} row(s) -> {args.rejects_out}")

    print(f"\n=== Canonical rows ingested: {len(canonical)} ===")
    print(canonical.to_string(index=False))

    print(f"\n=== Valid: {result.report['valid_rows']} ===")
    print(result.valid.to_string(index=False))

    print(f"\n=== Rejected: {result.report['rejected_rows']} ===")
    if not result.rejected.empty:
        cols = ["source", "policy_id", "rejected_by"]
        print(result.rejected[cols].to_string(index=False))

    conflicts = detect_key_conflicts(canonical)
    if not conflicts.empty:
        print(f"\n=== Cross-source key conflicts: {len(conflicts)} ===")
        print(conflicts.to_string(index=False))

    print(f"\n=== Report ===\n{result.report}")


if __name__ == "__main__":
    main()
