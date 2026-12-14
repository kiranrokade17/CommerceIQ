"""Run python -m pipelines.orchestrator --mode full|incremental from the project root."""

import argparse
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from psycopg.types.json import Jsonb

from backend.app.config import ROOT, Settings
from backend.app.database.connection import connect

from .extract import SOURCES, digest
from .load import export_snapshot, load_source, reconcile
from .validate import validate, write_report

LOCK = 1783286447


def ingest(conn, profile: dict, folder: Path, data: Path, mode: str) -> dict:
    if profile["status"] != "passed" or profile["blocking_errors"]:
        raise ValueError("Validation blocked ingestion")
    if mode not in ("full", "incremental"):
        raise ValueError("Unsupported load mode")
    run_id, start = uuid4(), perf_counter()
    conn.autocommit = True
    if not conn.execute("SELECT pg_try_advisory_lock(%s)", (LOCK,)).fetchone()[0]:
        raise RuntimeError("Another ingestion is running")
    try:
        conn.execute(
            """
            INSERT INTO control.runs(run_id, mode, status, profile)
            VALUES (%s, %s, 'running', %s)
        """,
            (run_id, mode, Jsonb(profile)),
        )
        try:
            with conn.transaction():
                previous = dict(
                    conn.execute("""
                    SELECT DISTINCT ON (source) source, sha256
                    FROM control.sources ORDER BY source, staged_at DESC
                """).fetchall()
                )
                changed = [
                    name
                    for name in SOURCES
                    if previous.get(name) != profile["files"][name]["sha256"]
                ]
                if mode == "full" and changed:
                    changed = list(SOURCES)
                results = []
                for name in changed:
                    print(f"Processing {name}", flush=True)
                    results.append(
                        load_source(conn, folder, run_id, name, profile["files"][name])
                    )
                if results:
                    reconcile(results)
                    export_snapshot(
                        conn, run_id, data / "processed", data / "rejected", changed
                    )
                for name, source in SOURCES.items():
                    if (
                        digest(folder / source.filename)
                        != profile["files"][name]["sha256"]
                    ):
                        raise ValueError(f"{name} changed during ingestion")
                status = "succeeded" if changed else "unchanged"
                if changed:
                    # Publish clean data and all derived tables in the same transaction.
                    conn.execute(
                        "UPDATE control.runs SET status='succeeded', finished_at=clock_timestamp() "
                        "WHERE run_id=%s",
                        (run_id,),
                    )
                    conn.execute("SELECT warehouse.refresh_snapshot(%s)", (run_id,))
                duration = round(perf_counter() - start, 3)
                conn.execute(
                    """
                    UPDATE control.runs SET status=%s, finished_at=clock_timestamp(),
                        duration_seconds=%s WHERE run_id=%s
                """,
                    (status, duration, run_id),
                )
        except Exception as exc:
            conn.execute(
                """
                UPDATE control.runs SET status='failed', finished_at=clock_timestamp(),
                    duration_seconds=%s, failure=%s WHERE run_id=%s
            """,
                (perf_counter() - start, type(exc).__name__, run_id),
            )
            raise
    finally:
        conn.execute("SELECT pg_advisory_unlock(%s)", (LOCK,))
    result = {
        "run_id": str(run_id),
        "status": status,
        "mode": mode,
        "duration_seconds": duration,
        "results": results,
    }
    if results:
        write_report(result, data / "processed" / str(run_id) / "SUCCESS.json")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["full", "incremental"], required=True)
    options = parser.parse_args()
    folder = ROOT / Settings().raw_dir
    profile = validate(folder)
    write_report(profile, ROOT / "reports/dataset_validation_report.json")
    if profile["blocking_errors"]:
        raise SystemExit(f"Validation blocked ingestion: {profile['blocking_errors']}")
    with connect() as conn:
        result = ingest(conn, profile, folder, ROOT / "data", options.mode)
    write_report(result, ROOT / f"reports/ingestion_{result['run_id']}.json")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
