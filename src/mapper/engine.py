"""The engine: map sources to canonical, then apply business rules."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from mapper.mapping import SourceMapping
from mapper.model import CANONICAL_COLUMNS
from mapper.rules import ComputationRule, ValidationRule
from mapper.transforms import identity


def map_to_canonical(df: pd.DataFrame, mapping: SourceMapping) -> pd.DataFrame:
    """Apply a SourceMapping, returning a DataFrame with the canonical columns."""
    out = pd.DataFrame(index=df.index)
    for fm in mapping.field_mappings:
        if fm.source not in df.columns:
            raise KeyError(
                f"{mapping.name}: source column '{fm.source}' not found "
                f"(available: {list(df.columns)})"
            )
        transform = fm.transform or identity
        out[fm.target] = transform(df[fm.source])

    missing = [c for c in CANONICAL_COLUMNS if c not in out.columns]
    if missing:
        raise ValueError(f"{mapping.name}: unmapped canonical fields {missing}")

    out["source"] = mapping.name
    return out[["source", *CANONICAL_COLUMNS]]


class BusinessRules(ABC):
    """Base class for a set of rules. One subclass per integration/domain."""

    name: str = "business_rules"

    @abstractmethod
    def get_computation_rules(self) -> list[ComputationRule]: ...

    @abstractmethod
    def get_validation_rules(self) -> list[ValidationRule]: ...


@dataclass
class ResultData:
    valid: pd.DataFrame
    rejected: pd.DataFrame
    report: dict


def run(df: pd.DataFrame, rules: BusinessRules) -> ResultData:
    """Apply computation rules, then validation rules, splitting valid/rejected.

    ``rejected_by`` names **every** rule the row violated ("; "-separated, in
    rule order), not just the first: an error report that only names the first
    violation forces a fix-resubmit-fail-again cycle per rule, while naming all
    of them lets the sender fix the whole row in one pass.
    """
    out = df.copy()

    for cr in rules.get_computation_rules():
        out[cr.target] = cr.compute(out)

    passes = pd.Series(True, index=out.index)
    reason = pd.Series("", index=out.index, dtype="object")
    failures_by_rule: dict[str, int] = {}

    for vr in rules.get_validation_rules():
        ok = vr.check(out).fillna(False).astype(bool)
        failed = ~ok
        failures_by_rule[vr.name] = int(failed.sum())
        # Append this rule to the row's reasons ("" -> name, "a" -> "a; name").
        prefixed = reason.where(reason == "", reason + "; ")
        reason = reason.mask(failed, prefixed + vr.name)
        passes &= ok

    valid = out[passes].reset_index(drop=True)
    rejected = out[~passes].copy()
    rejected["rejected_by"] = reason[~passes].to_numpy()
    rejected = rejected.reset_index(drop=True)

    report = {
        "input_rows": int(len(df)),
        "valid_rows": int(len(valid)),
        "rejected_rows": int(len(rejected)),
        "failures_by_rule": failures_by_rule,
        "by_source": _summarize_by_source(out, passes),
        "key_conflicts": int(len(detect_key_conflicts(out))),
    }
    return ResultData(valid=valid, rejected=rejected, report=report)


def detect_key_conflicts(canonical: pd.DataFrame, key: str = "policy_id") -> pd.DataFrame:
    """Keys that arrive from more than one source.

    The same ``policy_id`` ingested from two platforms is a real multi-source
    hazard -- which record wins? -- and it is invisible in a per-source view,
    because each source looks fine on its own. Returns one row per conflicting
    key with the sources it came from and how many rows, so the collision can
    be resolved deliberately instead of by whichever row happened to land last.
    """
    cols = [key, "sources", "source_count", "row_count"]
    if key not in canonical.columns or "source" not in canonical.columns:
        return pd.DataFrame(columns=cols)

    grouped = (
        canonical.groupby(key)
        .agg(
            sources=("source", lambda s: sorted(set(s))),
            source_count=("source", "nunique"),
            row_count=("source", "size"),
        )
        .reset_index()
    )
    return grouped[grouped["source_count"] > 1].reset_index(drop=True)


def _summarize_by_source(rows: pd.DataFrame, passes: pd.Series) -> dict:
    """Per-source acceptance, so a failing integration is visible at a glance.

    A global rejection rate hides the case that matters: one source broken
    while the rest are fine. Sources are reported even at 100% acceptance,
    because a source that suddenly stops sending is itself the signal.
    """
    if "source" not in rows.columns:
        return {}

    summary = {}
    for source, group in rows.groupby("source", sort=True):
        total = int(len(group))
        accepted = int(passes.loc[group.index].sum())
        summary[str(source)] = {
            "input_rows": total,
            "valid_rows": accepted,
            "rejected_rows": total - accepted,
            "acceptance_pct": round(100.0 * accepted / total, 1) if total else 0.0,
        }
    return summary


def write_rejects(rejected: pd.DataFrame, path: str) -> int:
    """Write the rejection report to CSV; return the number of rows written.

    This is the error file that goes back to whoever sent the data: every
    rejected row with its full content and the complete list of rules it
    violated (``rejected_by``), so the sender can fix everything in one pass.
    Written even when empty — a present-but-empty file says "all accepted",
    while a missing file says nothing at all.
    """
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    rejected.to_csv(p, index=False)
    return int(len(rejected))
