"""Source mappings for four different platforms feeding the same canonical model.

Each source has different column names, casing, and formats; the mapping is the
single place that reconciles them.
"""

from mapper.mapping import FieldMapping, SourceMapping
from mapper.transforms import as_string, parse_date, to_float, to_int, upper

# Broker CSV export — PascalCase headers, abbreviated names.
BROKER_CSV = SourceMapping(
    name="broker_csv",
    field_mappings=(
        FieldMapping("PolicyNo", "policy_id", as_string),
        FieldMapping("Client", "holder", as_string),
        FieldMapping("Ctry", "country", upper),
        FieldMapping("GrossPremium", "premium", to_float),
        FieldMapping("Ccy", "currency", upper),
        FieldMapping("InceptionDate", "start_date", parse_date),
        FieldMapping("TermMonths", "term_months", to_int),
    ),
)

# Legacy JSON API — snake_case, everything as strings.
LEGACY_JSON = SourceMapping(
    name="legacy_json",
    field_mappings=(
        FieldMapping("id", "policy_id", as_string),
        FieldMapping("holder_name", "holder", as_string),
        FieldMapping("country_code", "country", upper),
        FieldMapping("premium_amount", "premium", to_float),
        FieldMapping("currency", "currency", upper),
        FieldMapping("start", "start_date", parse_date),
        FieldMapping("duration_months", "term_months", to_int),
    ),
)

# Warehouse SQL — already close to canonical, still needs type normalization.
WAREHOUSE_SQL = SourceMapping(
    name="warehouse_sql",
    field_mappings=(
        FieldMapping("policy_id", "policy_id", as_string),
        FieldMapping("holder", "holder", as_string),
        FieldMapping("country", "country", upper),
        FieldMapping("premium", "premium", to_float),
        FieldMapping("currency", "currency", upper),
        FieldMapping("start_date", "start_date", parse_date),
        FieldMapping("term_months", "term_months", to_int),
    ),
)

# Lakehouse Parquet — same physical schema as the warehouse.
LAKEHOUSE_PARQUET = SourceMapping(
    name="lakehouse_parquet",
    field_mappings=WAREHOUSE_SQL.field_mappings,
)
