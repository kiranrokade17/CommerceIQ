"""Add isolated replay state and read-only reporting projections."""

from alembic import op
from backend.app.config import ROOT

revision = "003_operations"
down_revision = "002_warehouse"


def upgrade():
    op.get_bind().exec_driver_sql(
        (ROOT / "sql/schema/003_operations.sql").read_text(encoding="utf8")
    )


def downgrade():
    raise RuntimeError("Removing replay history requires a reviewed migration.")
