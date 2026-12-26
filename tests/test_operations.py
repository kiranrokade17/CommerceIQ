import time
from contextlib import contextmanager

from app.config import Settings
from app.main import create_app
from app.services.replay import command, status
from fastapi.testclient import TestClient

from pipelines.orchestrator import ingest
from pipelines.validate import validate


def test_replay_and_schedule(isolated_database, sample, monkeypatch):
    db = isolated_database
    ingest(db, validate(sample), sample, sample.parent, "full")

    @contextmanager
    def session():
        with db.transaction():
            yield db

    for module in ("app.api.operations", "app.api.analytics", "app.services.replay"):
        monkeypatch.setattr(module + ".connect", session)
    with TestClient(
        create_app(Settings(_env_file=None, environment="test", replay_seconds=1))
    ) as client:
        path = "/api/v1/replay/"
        assert client.post(path + "start", json={}).status_code == 403
        headers = {"X-CommerceIQ": "workspace"}
        assert (
            client.post(
                path + "start", json={"batch_size": 0}, headers=headers
            ).status_code
            == 422
        )
        assert client.post(path + "start", json={}, headers=headers).status_code == 200
        for _ in range(40):
            time.sleep(0.1)
            if status(db)["state"] == "complete":
                break
        assert status(db)["totals"]["orders"] == 1
        assert client.post(path + "reset", json={}, headers=headers).status_code == 200
        assert status(db)["totals"]["orders"] == 0
    with db.transaction():
        command(db, "resume")
        command(db, "pause")
        assert command(db, "tick") is None
    assert db.execute("select count(*) from warehouse.fact_orders").fetchone()[0] == 1
