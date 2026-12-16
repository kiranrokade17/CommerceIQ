from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import __version__
from app.config import Settings
from app.main import create_app
from app.services.inventory import EXPECTED_SOURCES


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.api.routes.ROOT", tmp_path)
    (tmp_path / "raw").mkdir()
    settings = Settings(
        _env_file=None,
        environment="test",
        raw_dir="raw",
        allowed_origins=("http://localhost:5173",),
    )
    with TestClient(create_app(settings)) as test_client:
        yield test_client


def test_process_health_and_schema(client):
    response = client.get("/api/v1/health")
    assert response.json() == {"status": "ok", "version": __version__, "environment": "test"}
    assert len(response.headers["X-Request-ID"]) == 32
    assert response.headers["cache-control"] == "no-store"
    paths = client.get("/api/openapi.json").json()["paths"]
    assert {"/api/v1/health", "/api/v1/setup/files", "/api/v1/overview"} <= paths.keys()


def test_restrict_origins(client):
    for origin, allowed in [("http://localhost:5173", True), ("https://example.com", False)]:
        response = client.get("/api/v1/health", headers={"Origin": origin})
        assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)


def test_inventory_is_exact_and_shallow(client, tmp_path):
    folder = tmp_path / "raw"
    (folder / "olist_orders_dataset.csv").touch()
    (folder / "olist_customers_dataset.csv").mkdir()
    (folder / "private.csv").touch()
    result = client.get("/api/v1/setup/files")
    assert result.status_code == 200
    assert result.json()["directory"] == "raw"
    assert len(result.json()["files"]) == 9
    assert [f["label"] for f in result.json()["files"] if f["present"]] == ["Orders"]
    assert "private.csv" not in result.text and str(tmp_path) not in result.text


def test_presence_does_not_imply_validation(client, tmp_path):
    for name in EXPECTED_SOURCES.values():
        (tmp_path / "raw" / name).touch()
    data = client.get("/api/v1/setup/files").json()
    assert all(file["present"] for file in data["files"])
    assert "validated" not in data


def test_missing_directory_does_not_break_health(client, tmp_path):
    (tmp_path / "raw").rename(tmp_path / "moved")
    result = client.get("/api/v1/setup/files")
    assert result.status_code == 503
    assert str(tmp_path) not in result.text
    assert client.get("/api/v1/health").status_code == 200


@pytest.mark.parametrize("origin", ["*", "https://example.com/admin", "https://*.example.com"])
def test_invalid_cors_config(origin):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, allowed_origins=(origin,))


def test_reject_non_project_paths(tmp_path):
    for directory in (tmp_path, Path("../outside")):
        with pytest.raises(ValidationError):
            Settings(_env_file=None, raw_dir=directory)


def test_disable_docs_in_production():
    with TestClient(create_app(Settings(_env_file=None, environment="production"))) as client:
        assert client.get("/api/openapi.json").status_code == 404
