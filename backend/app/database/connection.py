"""Use a dedicated local database role or a server-side connection override."""

from pathlib import Path

import psycopg
from sqlalchemy import create_engine
from sqlalchemy.pool import NullPool

from ..config import ROOT, Settings

CLUSTER = ROOT / ".tools" / "pgdata"
PORT = 55432
OWNER = "ciq_owner"
DATABASE = "commerceiq"


def local_connection(role: str, database: str, password_file: Path):
    return psycopg.connect(
        host="127.0.0.1",
        port=PORT,
        dbname=database,
        user=role,
        password=password_file.read_text(encoding="ascii").strip(),
        connect_timeout=5,
        application_name="commerceiq",
    )


def connect():
    url = Settings().database_url
    if url:
        return psycopg.connect(url.get_secret_value(), connect_timeout=5)
    return local_connection(OWNER, DATABASE, ROOT / ".tools/owner.password")


def engine():
    return create_engine("postgresql+psycopg://", creator=connect, poolclass=NullPool)
