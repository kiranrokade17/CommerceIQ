"""Phase 1 checks directory entries only. Content validation is a separate operation."""

from datetime import UTC, datetime
from pathlib import Path

from app.schemas.setup import SourceFile, SourceInventory

EXPECTED_SOURCES = {
    "Customers": "olist_customers_dataset.csv",
    "Orders": "olist_orders_dataset.csv",
    "Order items": "olist_order_items_dataset.csv",
    "Payments": "olist_order_payments_dataset.csv",
    "Reviews": "olist_order_reviews_dataset.csv",
    "Products": "olist_products_dataset.csv",
    "Sellers": "olist_sellers_dataset.csv",
    "Geolocation": "olist_geolocation_dataset.csv",
    "Category translations": "product_category_name_translation.csv",
}


def inventory(root: Path, directory: Path) -> SourceInventory:
    folder = (root / directory).resolve()
    if not folder.is_relative_to(root):
        raise OSError("Source folder is outside the project")
    found = {
        entry.name
        for entry in folder.iterdir()
        if entry.name in EXPECTED_SOURCES.values() and not entry.is_symlink() and entry.is_file()
    }
    return SourceInventory(
        directory=directory.as_posix(),
        files=[
            SourceFile(label=label, filename=name, present=name in found)
            for label, name in EXPECTED_SOURCES.items()
        ],
        checked_at=datetime.now(UTC),
    )
