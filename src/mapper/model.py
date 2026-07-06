"""The canonical model — the single target schema every source maps into."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CanonicalField:
    name: str
    dtype: str  # "string" | "float" | "int" | "date"
    description: str = ""


# Canonical insurance-policy model. Every source, regardless of platform or
# format, is mapped onto exactly these fields before any rule runs.
POLICY_MODEL: list[CanonicalField] = [
    CanonicalField("policy_id", "string", "Unique policy identifier"),
    CanonicalField("holder", "string", "Policy holder name"),
    CanonicalField("country", "string", "ISO-3166 alpha-2 country code"),
    CanonicalField("premium", "float", "Gross premium in the source currency"),
    CanonicalField("currency", "string", "ISO-4217 currency code"),
    CanonicalField("start_date", "date", "Policy inception date"),
    CanonicalField("term_months", "int", "Policy term in months"),
]

CANONICAL_COLUMNS: list[str] = [f.name for f in POLICY_MODEL]
