"""Build typed temporary relations from a single immutable staging run.

All SQL identifiers and expressions below come from the source contract, never CLI input.
"""

from .extract import SOURCES

TYPES = {
    "integer": "integer",
    "money": "numeric(14,2)",
    "timestamp": "timestamp",
    "float": "double precision",
}
RULES = {
    "items": [
        ("order_item_id <= 0", "invalid_item_sequence"),
        ("price <= 0", "nonpositive_price"),
        ("freight_value < 0", "negative_freight"),
    ],
    "payments": [
        ("payment_sequential <= 0", "invalid_payment_sequence"),
        ("payment_value < 0", "negative_payment"),
        ("payment_installments < 0", "negative_installments"),
    ],
    "products": [
        ("product_photos_qty < 0", "negative_photo_count"),
        (
            "least(product_weight_g,product_length_cm,product_height_cm,product_width_cm) < 0",
            "negative_measurement",
        ),
    ],
    "reviews": [("review_score NOT BETWEEN 1 AND 5", "invalid_review_score")],
    "geolocation": [
        (
            "geolocation_lat NOT BETWEEN -90 AND 90 OR geolocation_lng NOT BETWEEN -180 AND 180",
            "invalid_coordinates",
        ),
        ("duplicate_number > 1", "exact_duplicate"),
    ],
}

GEO_ROLLUP = """
    SELECT lpad(geolocation_zip_code_prefix,5,'0') AS zip_prefix,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY geolocation_lat) AS latitude,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY geolocation_lng) AS longitude,
           count(*)::integer AS observations,
           count(DISTINCT geolocation_state)::integer AS state_count,
           count(DISTINCT geolocation_city)::integer AS city_count
    FROM typed_geolocation WHERE reason IS NULL GROUP BY 1
"""


def expression(col: str, kind: str) -> str:
    base = f"NULLIF(btrim({col}),'')"
    if kind in TYPES:
        return f"{base}::{TYPES[kind]}"
    if kind == "zip":
        return f"lpad({base},5,'0')"
    if kind == "state":
        return f"upper({base})"
    if col in ("order_status", "payment_type"):
        return f"lower({base})"
    return base


def transform(conn, name: str, run_id) -> int:
    source = SOURCES[name]
    expressions = [
        f"{expression(col, kind)} AS {col}" for col, kind in source.columns.items()
    ]
    if name == "geolocation":
        fields = ", ".join(source.columns)
        expressions.append(
            f"row_number() OVER (PARTITION BY {fields} ORDER BY record_no) AS duplicate_number"
        )
    rules = RULES.get(name, [])
    reason = "NULL::text"
    if rules:
        clauses = " ".join(f"WHEN {test} THEN '{label}'" for test, label in rules)
        reason = f"CASE {clauses} END"
    conn.execute(
        f"""
        CREATE TEMP TABLE typed_{name} ON COMMIT DROP AS
        SELECT t.*, {reason} AS reason
        FROM (SELECT record_no, {", ".join(expressions)}
              FROM staging.{name} WHERE run_id = %s) t
    """,
        (run_id,),
    )
    rejected = conn.execute(
        f"""
        INSERT INTO control.rejections(run_id, source, record_no, reason)
        SELECT %s, %s, record_no, reason FROM typed_{name} WHERE reason IS NOT NULL
    """,
        (run_id, name),
    ).rowcount
    if name == "geolocation":
        query = GEO_ROLLUP
    else:
        fields = [
            f"{col} AS {col.replace('lenght', 'length')}"
            if col.endswith("_lenght")
            else "NULLIF(payment_installments,0) AS payment_installments"
            if col == "payment_installments"
            else col
            for col in source.columns
        ]
        query = f"SELECT {', '.join(fields)} FROM typed_{name} WHERE reason IS NULL"
    conn.execute(f"CREATE TEMP TABLE ready_{name} ON COMMIT DROP AS {query}")
    return rejected
