"""Concrete business rules for the canonical Policy model.

One class = one integration's rule set, the way a real framework organizes them.
"""

import pandas as pd

from mapper.engine import BusinessRules
from mapper.rules import ComputationRule, ValidationRule

# Simplified FX table (to EUR). Real systems source this from a rate service.
FX_TO_EUR = {"EUR": 1.0, "GBP": 1.17, "USD": 0.92}
ACCEPTED_CURRENCIES = set(FX_TO_EUR)


class PolicyRules(BusinessRules):
    name = "policy"

    def get_computation_rules(self) -> list[ComputationRule]:
        return [
            ComputationRule(
                "premium_eur",
                lambda df: (df["premium"] * df["currency"].map(FX_TO_EUR)).round(2),
                "Premium converted to EUR",
            ),
            ComputationRule(
                "annualized_premium_eur",
                lambda df: (
                    df["premium"]
                    * df["currency"].map(FX_TO_EUR)
                    * (12 / df["term_months"])
                ).round(2),
                "EUR premium scaled to a 12-month equivalent",
            ),
            ComputationRule(
                "policy_year",
                lambda df: pd.to_datetime(df["start_date"], errors="coerce").dt.year,
                "Calendar year of inception",
            ),
        ]

    def get_validation_rules(self) -> list[ValidationRule]:
        return [
            ValidationRule(
                "policy_id_present",
                lambda df: df["policy_id"].notna()
                & (df["policy_id"].astype("string").str.len() > 0),
                "policy_id must be present",
            ),
            ValidationRule(
                "premium_positive",
                lambda df: df["premium"] > 0,
                "premium must be greater than zero",
            ),
            ValidationRule(
                "currency_accepted",
                lambda df: df["currency"].isin(ACCEPTED_CURRENCIES),
                "currency must be one of EUR/GBP/USD",
            ),
            ValidationRule(
                "country_iso2",
                lambda df: df["country"].astype("string").str.len() == 2,
                "country must be a 2-letter ISO code",
            ),
            ValidationRule(
                "term_in_range",
                lambda df: df["term_months"].between(1, 60),
                "term must be between 1 and 60 months",
            ),
        ]
