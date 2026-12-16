from contextlib import contextmanager

from app.analytics.scope import window
from app.main import app
from app.schemas.analytics import Filters
from fastapi.testclient import TestClient
from test_pipeline import modify

from pipelines.orchestrator import ingest
from pipelines.validate import validate


def test_date_rules():
    from datetime import date

    bounds = {
        "start": date(2017, 1, 1),
        "end": date(2018, 12, 31),
        "covered": [date(2018, i, 1) for i in range(1, 13)],
    }
    result = window(Filters(start=date(2018, 3, 1), end=date(2018, 3, 31)), bounds)
    assert (result.prior_start, result.prior_end) == (
        date(2018, 2, 1),
        date(2018, 2, 28),
    )
    result = window(Filters(start=date(2018, 3, 2), end=date(2018, 3, 7)), bounds)
    assert (result.prior_start, result.prior_end) == (
        date(2018, 2, 24),
        date(2018, 3, 1),
    )
    assert window(Filters(), bounds).prior_start is None


def test_api_filters_and_validation():
    client = TestClient(app)
    for params in (
        {"start": "2018-02-30"},
        {"state": "Brazil"},
        {"grain": "year"},
        {"seller": "abc"},
        {"service_weight": 80},
        {"start": "2018-04-01", "end": "2018-02-01"},
        {"unexpected": "x"},
    ):
        assert client.get("/api/v1/overview", params=params).status_code == 422
    for params in ({"page": 0}, {"size": 101}, {"direction": "bad"}, {"format": "pdf"}):
        assert client.get("/api/v1/tables/orders", params=params).status_code == 422


def test_dashboard_drilldown(isolated_database, sample, monkeypatch):
    db = isolated_database
    second = "b" * 32
    modify(sample, "sellers", {"seller_id": second}, append=True)
    modify(
        sample,
        "products",
        {"product_id": second, "product_category_name": "other"},
        append=True,
    )
    modify(
        sample,
        "items",
        {
            "seller_id": second,
            "product_id": second,
            "price": "40.00",
            "order_item_id": "2",
            "freight_value": "5.00",
        },
        append=True,
    )
    modify(
        sample,
        "payments",
        {"payment_type": "voucher", "payment_sequential": "2", "payment_value": "9.00"},
        append=True,
    )
    modify(sample, "reviews", {"review_id": second, "review_score": "5"}, append=True)
    ingest(db, validate(sample), sample, sample.parent, "full")

    @contextmanager
    def open_test():
        with db.transaction(force_rollback=True):
            yield db

    monkeypatch.setattr("app.api.analytics.connect", open_test)
    client = TestClient(app)

    def get(path, **params):
        r = client.get("/api/v1/" + path, params=params)
        assert r.status_code == 200, r.text
        return r.json()

    all_data = get("overview")
    assert all_data["summary"]["gmv"] == 62.5
    assert all_data["summary"]["rating"] == 3
    assert all_data["summary"]["orders"] == 1
    assert all_data["summary"]["payment"] == 31.5
    assert all_data["previous"] is None
    filters = {
        "state": "SP",
        "seller": second,
        "category": "pt:other",
        "payment": "voucher",
        "status": "delivered",
    }
    for path in (
        "overview",
        "customers/segments",
        "products/performance",
        "sales/trends",
        "sellers/performance",
        "delivery/performance",
        "geography/performance",
        "reviews/analysis",
    ):
        data = get(path, **filters)
        assert data["summary"]["gmv"] == 40 and data["summary"]["freight"] == 5
        assert data["summary"]["payment"] == 31.5
        assert data["trend"][0]["gmv"] == 40
    assert get("tables/sellers", **filters)["rows"][0]["score"] is None
    assert get("tables/sellers", **filters)["rows"][0]["share_pct"] == 100
    assert get("sales/trends", **filters)["sections"]["season"] == []
    assert get("tables/products", sort="gmv", size=1, page=2)["rows"][0]["gmv"] == 22.5
    assert (
        get("tables/products", sort="gmv", direction="asc", size=1)["rows"][0]["gmv"]
        == 22.5
    )
    assert get("tables/products", search="other")["total"] == 1
    empty = get("overview", seller=second, category="pt:test")
    assert empty["summary"]["orders"] == 0 and empty["summary"]["gmv"] is None
    assert get("overview", state="RJ")["summary"]["rating"] is None
    assert client.get("/api/v1/tables/products?sort=unknown").status_code == 422
    csv = client.get(
        "/api/v1/tables/products", params={**filters, "format": "csv", "size": 1}
    )
    assert csv.status_code == 200
    assert len(csv.text.splitlines()) == 2 and second in csv.text
