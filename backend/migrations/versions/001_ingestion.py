"""Create the ingestion ledger, source staging and cleaned Olist relations."""

from alembic import op
from backend.app.config import ROOT

revision = "001_ingestion"
down_revision = None


def upgrade():
    ddl = (ROOT / "sql/schema/001_ingestion.sql").read_text(encoding="utf-8")
    op.get_bind().exec_driver_sql(ddl, execution_options={"no_parameters": True})


def downgrade():
    raise RuntimeError("This migration holds source history. Use a reviewed forward migration.")
