"""Only small isolated fixtures. No access to the user's data or database."""

import csv
import secrets
import socket
import subprocess

import psycopg
import pytest

from backend.app.config import ROOT
from pipelines.extract import SOURCES


@pytest.fixture
def sample(tmp_path):
    folder = tmp_path / "raw"
    folder.mkdir()
    for name, spec in SOURCES.items():
        values = {
            "id": "a" * 32,
            "text": "test",
            "state": "SP",
            "integer": "1",
            "money": "22.50",
            "float": "-22.455",
            "timestamp": "2018-03-04 10:00:00",
            "zip": "01234",
        }
        row = {col: values[kind] for col, kind in spec.columns.items()}
        if name == "orders":
            row.update(
                order_status="delivered",
                order_delivered_customer_date="2018-03-06 12:00:00",
                order_estimated_delivery_date="2018-03-06 00:00:00",
            )
        if name == "reviews":
            row.update(
                review_comment_title="", review_comment_message="duas\nlinhas, ótimo"
            )
        if name == "payments":
            row.update(payment_installments="0")
        with (folder / spec.filename).open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(spec.columns))
            writer.writeheader()
            writer.writerow(row)
            if name == "geolocation":
                writer.writerow(row)
    return folder


@pytest.fixture
def isolated_database(tmp_path_factory):
    """Start a fresh loopback-only PostgreSQL instance on a temporary port."""
    binary = ROOT / ".tools/postgres/bin"
    if not (binary / "initdb.exe").exists():
        pytest.skip("Local Windows PostgreSQL tools unavailable")
    directory = tmp_path_factory.mktemp("postgres")
    password = secrets.token_hex(24)
    pwfile = directory / "password"
    pwfile.write_text(password, encoding="ascii")
    cluster = directory / "qa"
    subprocess.run(
        [
            binary / "initdb.exe",
            "-D",
            cluster,
            "--auth=scram-sha-256",
            "--locale=C",
            "--encoding=UTF8",
            "-U",
            "qa",
            f"--pwfile={pwfile}",
        ],
        check=True,
    )
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    ctl = [binary / "pg_ctl.exe", "-D", cluster, "-w"]
    subprocess.run(
        [*ctl, "-l", directory / "pg.log", "-o", f"-h 127.0.0.1 -p {port}", "start"],
        check=True,
    )
    try:
        with psycopg.connect(
            host="127.0.0.1",
            port=port,
            user="qa",
            password=password,
            dbname="postgres",
            autocommit=True,
        ) as conn:
            for source in (
                "schema/001_ingestion",
                "schema/002_warehouse",
                "views/002_metrics",
                "transformations/002_refresh",
                "schema/003_operations",
            ):
                conn.execute((ROOT / f"sql/{source}.sql").read_text(encoding="utf-8"))
            yield conn
    finally:
        subprocess.run([*ctl, "stop"], check=True)
