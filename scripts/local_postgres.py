"""Create or control a repository-local Windows x64 PostgreSQL cluster."""

import argparse
import hashlib
import secrets
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

from psycopg import sql

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import ROOT
from backend.app.database.connection import (
    CLUSTER,
    DATABASE,
    OWNER,
    PORT,
    local_connection,
)

TOOLS = ROOT / ".tools"
BIN = TOOLS / "postgres/bin"
ADMIN = "ciq_admin"
ARCHIVE = (
    "https://repo.maven.apache.org/maven2/io/zonky/test/postgres/"
    "embedded-postgres-binaries-windows-amd64/17.12.0/"
    "embedded-postgres-binaries-windows-amd64-17.12.0.jar"
)
SHA256 = "bebadbe868ed53adb1c12033a381e41005915205ea9fedaa2349f5467fa7016b"


def install():
    if all((BIN / f"{tool}.exe").exists() for tool in ("pg_ctl", "initdb", "postgres")):
        return
    TOOLS.mkdir(exist_ok=True)
    archive = TOOLS / "pg.jar"
    if not archive.exists():
        urllib.request.urlretrieve(ARCHIVE, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
        raise RuntimeError("PostgreSQL archive checksum failed")
    with (
        zipfile.ZipFile(archive) as jar,
        jar.open("postgres-windows-x86_64.txz") as stream,
        tarfile.open(fileobj=stream, mode="r|xz") as tar,
    ):
        tar.extractall(TOOLS / "postgres", filter="data")


def password_file(name: str) -> Path:
    path = TOOLS / f"{name}.password"
    if not path.exists():
        with path.open("x", encoding="ascii") as out:
            out.write(secrets.token_urlsafe(36) + "\n")
    return path


def provision():
    admin = TOOLS / "admin.password"
    owner = password_file("owner")
    with local_connection(ADMIN, "postgres", admin) as conn:
        conn.autocommit = True
        if not conn.execute(
            "SELECT 1 FROM pg_roles WHERE rolname=%s", (OWNER,)
        ).fetchone():
            verifier = conn.pgconn.encrypt_password(
                owner.read_bytes().strip(), OWNER.encode(), b"scram-sha-256"
            ).decode()
            conn.execute(
                sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(
                    sql.Identifier(OWNER), sql.Literal(verifier)
                )
            )
        if not conn.execute(
            "SELECT 1 FROM pg_database WHERE datname=%s", (DATABASE,)
        ).fetchone():
            conn.execute(
                sql.SQL("CREATE DATABASE {} OWNER {}").format(
                    sql.Identifier(DATABASE), sql.Identifier(OWNER)
                )
            )
    with local_connection(OWNER, DATABASE, owner) as conn:
        print(
            conn.execute("SELECT current_database(),current_user,version()").fetchone()
        )


def run(action: str):
    if sys.platform != "win32":
        raise RuntimeError("Use an external PostgreSQL URL outside Windows")
    if action == "start":
        install()
        if not (CLUSTER / "PG_VERSION").exists():
            admin = password_file("admin")
            subprocess.run(
                [
                    BIN / "initdb.exe",
                    "-D",
                    CLUSTER,
                    "-U",
                    ADMIN,
                    "--encoding=UTF8",
                    "--locale=C",
                    "--auth=scram-sha-256",
                    f"--pwfile={admin}",
                ],
                check=True,
            )
            with (CLUSTER / "postgresql.conf").open("a", encoding="ascii") as conf:
                conf.write(
                    f"\nlisten_addresses = '127.0.0.1'\nport = {PORT}\ntimezone = 'UTC'\n"
                )
    ctl = [BIN / "pg_ctl.exe", "-D", CLUSTER]
    if action == "start":
        if subprocess.run(
            [*ctl, "status"], stdout=subprocess.DEVNULL, check=False
        ).returncode:
            subprocess.run(
                [*ctl, "-w", "-l", TOOLS / "postgres.log", "start"], check=True
            )
        provision()
    else:
        subprocess.run([*ctl, action], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["start", "stop", "status"])
    run(parser.parse_args().action)
