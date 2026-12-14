"""Add the dimensional warehouse and populate it from the last committed load."""

from alembic import op
from backend.app.config import ROOT

revision = "002_warehouse"
down_revision = "001_ingestion"


def upgrade():
    db = op.get_bind()
    for source in ("schema/002_warehouse", "views/002_metrics", "transformations/002_refresh"):
        db.exec_driver_sql(
            (ROOT / f"sql/{source}.sql").read_text(encoding="utf-8"),
            execution_options={"no_parameters": True},
        )


def downgrade():
    raise RuntimeError("Warehouse removal requires a separate reviewed migration.")
