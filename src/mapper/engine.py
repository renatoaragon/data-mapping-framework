"""The engine: map sources to canonical, then apply business rules."""

from abc import ABC, abstractmethod
from dataclasses import dataclass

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
    }
    return ResultData(valid=valid, rejected=rejected, report=report)
