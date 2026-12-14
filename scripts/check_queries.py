"""Execute each version-controlled query under EXPLAIN ANALYZE in a read-only snapshot."""

import sys
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.app.config import ROOT
from backend.app.database.connection import connect
from pipelines.validate import write_report


def main():
    queries = sorted((ROOT / "sql/business_queries").glob("*.sql"))
    if len(queries) < 40:
        raise RuntimeError("Expected at least 40 business queries")
    results = {}
    with connect() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        conn.execute("SET LOCAL statement_timeout = '30s'")
        snapshot = conn.execute(
            "SELECT run_id FROM warehouse.refresh_history ORDER BY refreshed_at DESC LIMIT 1"
        ).fetchone()
        if not snapshot:
            raise RuntimeError("Load the source snapshot first")
        for path in queries:
            statement = path.read_text(encoding="utf-8")
            print(path.stem, flush=True)
            plan = conn.execute(
                "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, FORMAT JSON) " + statement
            ).fetchone()[0][0]
            results[path.stem] = {
                "rows": plan["Plan"]["Actual Rows"],
                "planning_ms": plan["Planning Time"],
                "execution_ms": plan["Execution Time"],
                "plan": plan["Plan"],
            }
    report = {
        "snapshot": str(snapshot[0]),
        "measured_at": datetime.now(UTC).isoformat(),
        "queries": results,
    }
    write_report(report, ROOT / "reports/query_plans.json")
    print(f"Executed {len(results)} statements")


if __name__ == "__main__":
    main()
