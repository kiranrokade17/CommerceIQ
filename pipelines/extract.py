import csv
import hashlib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from backend.app.services.inventory import EXPECTED_SOURCES


@dataclass(frozen=True)
class Source:
    label: str
    spec: str
    key: tuple[str, ...]
    required: tuple[str, ...] = ()
    candidates: tuple[str, ...] = ()

    @property
    def filename(self) -> str:
        return EXPECTED_SOURCES[self.label]

    @property
    def columns(self) -> dict[str, str]:
        return dict(item.split(":") for item in self.spec.split())


SOURCES = {
    "categories": Source(
        "Category translations",
        "product_category_name:text product_category_name_english:text",
        ("product_category_name",),
        ("product_category_name_english",),
    ),
    "geolocation": Source(
        "Geolocation",
        "geolocation_zip_code_prefix:zip geolocation_lat:float geolocation_lng:float "
        "geolocation_city:text geolocation_state:state",
        (),
        ("geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng"),
        ("geolocation_zip_code_prefix",),
    ),
    "customers": Source(
        "Customers",
        "customer_id:id customer_unique_id:id customer_zip_code_prefix:zip "
        "customer_city:text customer_state:state",
        ("customer_id",),
        ("customer_unique_id",),
        ("customer_unique_id",),
    ),
    "sellers": Source(
        "Sellers",
        "seller_id:id seller_zip_code_prefix:zip seller_city:text seller_state:state",
        ("seller_id",),
    ),
    "products": Source(
        "Products",
        "product_id:id product_category_name:text product_name_lenght:integer "
        "product_description_lenght:integer product_photos_qty:integer product_weight_g:integer "
        "product_length_cm:integer product_height_cm:integer product_width_cm:integer",
        ("product_id",),
    ),
    "orders": Source(
        "Orders",
        "order_id:id customer_id:id order_status:text order_purchase_timestamp:timestamp "
        "order_approved_at:timestamp order_delivered_carrier_date:timestamp "
        "order_delivered_customer_date:timestamp order_estimated_delivery_date:timestamp",
        ("order_id",),
        ("customer_id", "order_status", "order_purchase_timestamp"),
        ("customer_id",),
    ),
    "items": Source(
        "Order items",
        "order_id:id order_item_id:integer product_id:id seller_id:id shipping_limit_date:timestamp "
        "price:money freight_value:money",
        ("order_id", "order_item_id"),
        ("product_id", "seller_id", "price", "freight_value"),
    ),
    "payments": Source(
        "Payments",
        "order_id:id payment_sequential:integer payment_type:text payment_installments:integer "
        "payment_value:money",
        ("order_id", "payment_sequential"),
        ("payment_type", "payment_value"),
    ),
    "reviews": Source(
        "Reviews",
        "review_id:id order_id:id review_score:integer review_comment_title:text "
        "review_comment_message:text review_creation_date:timestamp review_answer_timestamp:timestamp",
        ("review_id", "order_id"),
        ("review_score",),
        ("review_id", "order_id"),
    ),
}

# Reference coverage is informative for optional lookups, mandatory for order relationships.
RELATIONS = (
    (
        "customers",
        "customer_zip_code_prefix",
        "geolocation",
        "geolocation_zip_code_prefix",
        False,
    ),
    (
        "sellers",
        "seller_zip_code_prefix",
        "geolocation",
        "geolocation_zip_code_prefix",
        False,
    ),
    ("products", "product_category_name", "categories", "product_category_name", False),
    ("orders", "customer_id", "customers", "customer_id", True),
    ("items", "order_id", "orders", "order_id", True),
    ("items", "product_id", "products", "product_id", True),
    ("items", "seller_id", "sellers", "seller_id", True),
    ("payments", "order_id", "orders", "order_id", True),
    ("reviews", "order_id", "orders", "order_id", True),
)


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def records(path: Path, source: Source) -> Iterator[tuple[str, ...]]:
    """Yield logical records in canonical order, preserving multiline quoted text."""
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular local file")
    with path.open("r", newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream, strict=True)
        columns = next(reader, [])
        expected = list(source.columns)
        if len(columns) != len(expected) or set(columns) != set(expected):
            missing = sorted(set(expected) - set(columns))
            raise ValueError(
                f"Unexpected or duplicated headers. Missing columns: {missing}"
            )
        indices = [columns.index(name) for name in expected]
        for number, row in enumerate(reader, 1):
            if len(row) != len(columns) or any("\x00" in value for value in row):
                raise ValueError(
                    f"Wrong field count or NUL character at record {number}"
                )
            yield tuple(row[index] for index in indices)
