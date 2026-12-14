import csv
from pathlib import Path

import pytest

from pipelines.extract import SOURCES
from pipelines.orchestrator import ingest
from pipelines.validate import validate


def modify(folder: Path, name: str, updates: dict, append=False):
    path = folder / SOURCES[name].filename
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        rows = list(reader)
    if append:
        rows.append(rows[-1].copy())
    rows[-1].update(updates)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(SOURCES[name].columns))
        writer.writeheader()
        writer.writerows(rows)


def test_profile_multiline_missing_duplicate_and_date(sample):
    result = validate(sample)
    assert result["status"] == "passed"
    assert result["record_count"] == 10
    assert (
        result["files"]["reviews"]["columns"]["review_comment_title"]["missing_pct"]
        == 100
    )
    assert result["files"]["geolocation"]["duplicate_records"] == 1
    assert result["purchase_range"]["max"] == "2018-03-04 10:00:00"


@pytest.mark.parametrize(
    ("name", "changes", "append", "failure"),
    [
        ("items", {"price": "12.345"}, False, "Incompatible"),
        ("customers", {}, True, "Duplicate primary key"),
        ("orders", {"customer_id": "b" * 32}, False, "unmatched references"),
        ("products", {"product_id": ""}, False, "missing required"),
        (
            "orders",
            {"order_purchase_timestamp": "2018-02-30 00:00:00"},
            False,
            "Incompatible",
        ),
    ],
)
def test_blocking_source_issues(sample, name, changes, append, failure):
    modify(sample, name, changes, append)
    report = validate(sample)
    assert report["status"] == "blocked"
    assert any(failure in msg for msg in report["blocking_errors"])
    with pytest.raises(ValueError, match="blocked"):
        ingest(None, report, sample, sample.parent, "full")


@pytest.mark.parametrize("payload", [b"", b"wrong,column\n1,2", b"\xff", b'"unclosed'])
def test_incompatible_files(sample, payload):
    (sample / SOURCES["orders"].filename).write_bytes(payload)
    assert validate(sample)["files"]["orders"]["errors"]


def test_absent_files(tmp_path):
    assert len(validate(tmp_path)["blocking_errors"]) == 9


def test_exact_filenames_on_windows(sample):
    path = sample / SOURCES["orders"].filename
    path.rename(sample / path.name.upper())
    assert validate(sample)["files"]["orders"]["errors"]


def test_optional_lookup_is_reported(sample):
    modify(sample, "products", {"product_category_name": "no_translation"})
    result = validate(sample)
    assert result["status"] == "passed"
    assert sum(rel["unmatched_rows"] for rel in result["relationships"]) == 1


def test_transactional_pipeline(isolated_database, sample, monkeypatch):
    conn = isolated_database

    def scalar(statement):
        return conn.execute(statement).fetchone()[0]

    def run(mode="incremental"):
        return ingest(conn, validate(sample), sample, sample.parent, mode)

    modify(sample, "items", {"order_item_id": "2", "price": "-4"}, append=True)
    initial = run("full")
    assert initial["status"] == "succeeded"
    assert (sample.parent / "processed" / initial["run_id"] / "SUCCESS.json").exists()
    assert scalar("SELECT count(*) FROM control.rejections") == 2
    assert scalar("SELECT count(*) FROM clean.items") == 1
    assert scalar("SELECT zip_prefix FROM clean.geolocation") == "01234"
    assert scalar("SELECT signed_delay_days FROM clean.delivery_features") == 0
    assert scalar("SELECT payment_installments FROM clean.payments") is None
    assert scalar("SELECT delivered_orders FROM clean.customer_frequency") == 1
    assert (
        scalar("SELECT review_comment_message FROM clean.reviews")
        == "duas\nlinhas, ótimo"
    )
    assert run()["status"] == "unchanged"
    assert run("full")["status"] == "unchanged"
    assert scalar("SELECT count(*) FROM staging.orders") == 1

    modify(sample, "reviews", {"review_score": "5"})
    assert [row["source"] for row in run()["results"]] == ["reviews"]
    assert scalar("SELECT review_score FROM clean.reviews") == 5
    assert scalar("SELECT count(*) FROM clean.reviews") == 1
    assert scalar("SELECT rating FROM warehouse.order_metrics") == 5

    modify(sample, "reviews", {"review_score": "3"})

    def fail_export(*args):
        raise OSError("test failure")

    with monkeypatch.context() as patch:
        patch.setattr("pipelines.orchestrator.export_snapshot", fail_export)
        with pytest.raises(OSError):
            run()
    assert scalar("SELECT review_score FROM clean.reviews") == 5
    assert scalar("SELECT count(*) FROM staging.reviews") == 2
    assert scalar("SELECT count(*) FROM control.runs WHERE status='failed'") == 1
    assert scalar("SELECT rating FROM warehouse.order_metrics") == 5
    assert run()["status"] == "succeeded"
    assert scalar("SELECT review_score FROM clean.reviews") == 3
    assert scalar("SELECT rating FROM warehouse.order_metrics") == 3

    modify(sample, "reviews", {"review_id": "b" * 32})
    with pytest.raises(ValueError, match="disappeared"):
        run()
    assert scalar("SELECT review_id FROM clean.reviews") == "a" * 32
