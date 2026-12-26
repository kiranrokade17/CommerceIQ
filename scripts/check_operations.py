"""Test replay under forced rollback, and validate report downloads in memory."""

import csv
import io
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root / "backend"), str(root)]
from app.database.connection import connect
from app.main import app
from app.services.replay import command, status
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from pypdf import PdfReader


def replay_test():
    with connect() as c, c.transaction(force_rollback=True):
        command(c, "reset", 5000)
        command(c, "resume")
        command(c, "tick", interval=0)
        command(c, "pause")
        assert command(c, "tick") is None
        a = status(c)
        assert a["totals"]["orders"] == 5000
        assert (
            c.execute(
                """select count(*) from replay.reviews where answered_at>%s""",
                (a["cutoff"],),
            ).fetchone()[0]
            == 0
        )
        assert c.execute(
            "select max(delivered_at)<=max(cutoff) from replay.visible"
        ).fetchone()[0]
        command(c, "resume")
        with c.transaction(force_rollback=True):
            command(c, "tick", interval=0)
        assert status(c)["totals"] == a["totals"]
        for _ in range(20):
            command(c, "tick", interval=0)
        final = status(c)
        assert final["state"] == "complete"
        assert final["totals"]["orders"] == 99441
        assert final["totals"]["items"] == 112650
        assert (
            c.execute("select count(distinct order_id) from replay.visible").fetchone()[
                0
            ]
            == 99441
        )
        print(
            "Replayed",
            final["totals"],
            "Alerts",
            sum(bool(x["alert"]) for x in final["events"]),
            flush=True,
        )
        command(c, "reset")
        assert status(c)["totals"]["orders"] == 0


def reports_test():
    client = TestClient(app)

    def get(path, **params):
        r = client.get("/api/v1/" + path, params=params)
        r.raise_for_status()
        return r

    checks = get("data-quality").json()
    assert len(checks["files"]) == 9 and checks["checks"]["order_gap"] == 0
    assert get("pipeline/status").json()
    assert get("replay").json()["state"]
    for kind in ("executive", "quality", "customers", "sellers", "forecast"):
        for fmt in ("csv", "xlsx", "pdf"):
            params = {"start": "2018-02-01", "end": "2018-07-31", "state": "SP"}
            r = get("reports/export", kind=kind, format=fmt, **params)
            expected = (
                get("overview", **params).json()["summary"]["gmv"]
                if kind != "quality"
                else 261831
            )
            stream = io.BytesIO(r.content)
            if fmt == "xlsx":
                text = str(list(load_workbook(stream).active.values))
            elif fmt == "pdf":
                text = " ".join(p.extract_text() for p in PdfReader(stream).pages)
                if kind == "executive":
                    (root / "reports/executive.pdf").write_bytes(r.content)
            else:
                text = str(list(csv.reader(io.StringIO(r.content.decode("utf-8-sig")))))
            assert str(expected) in text.replace(",", ""), (fmt, kind, text[:400])
        print(kind, "passed", flush=True)


if __name__ == "__main__":
    replay_test()
    reports_test()
