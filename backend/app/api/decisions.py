"""Decision support on a consistent historical selection."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field

from ..analytics.models import anomalies, forecast
from ..analytics.scope import scope
from ..analytics.service import cached, metadata, report, rows
from ..schemas.analytics import Filters
from .analytics import read

router = APIRouter(prefix="/api/v1", tags=["Decision support"])


class Forecast(Filters):
    horizon: Literal["7", "30", "90"] = "7"
    target: Literal["orders", "gmv"] = "gmv"


def analysis(conn, area, f):
    filters = Filters(**f.model_dump(include=set(Filters.model_fields))).model_copy(
        update={"grain": "day"}
    )

    def create():
        data = report(conn, "overview", filters)
        if area == "forecasting":
            return forecast(data["trend"], f.target, int(f.horizon))
        if area == "anomalies":
            return anomalies(data["trend"])
        a, b = data["summary"], data["previous"]
        if not b:
            return {"message": "Choose a period with complete prior coverage and matching orders."}
        if area == "insights":
            return insights(data)
        if not a["gmv"] or not b["gmv"]:
            return {"message": "Both periods need delivered sales."}
        span = data["window"]
        sql, params = scope(filters, span.prior_start, span.end)
        params["cut"] = span.start
        groups = rows(
            conn,
            sql
            + """
            SELECT CASE WHEN grouping(category_key)=0 THEN 'category'
              WHEN grouping(customer_state)=0 THEN 'state' ELSE 'seller' END AS dimension,
              coalesce(category_key,customer_state,seller_id) AS key,
              coalesce(category,customer_state,seller_id,'Unknown') AS label,
              coalesce(sum(price) FILTER(WHERE purchase_date<%(cut)s),0) AS previous,
              coalesce(sum(price) FILTER(WHERE purchase_date>=%(cut)s),0) AS current,
              count(DISTINCT order_id) FILTER(WHERE purchase_date<%(cut)s) AS prior_orders,
              count(DISTINCT order_id) FILTER(WHERE purchase_date>=%(cut)s) AS orders
            FROM lines WHERE status='delivered'
            GROUP BY GROUPING SETS ((category_key,category),(customer_state),(seller_id))
        """,
            params,
        )
        delta = round(a["gmv"] - b["gmv"], 2)
        parts = {}
        for dim in ("category", "state", "seller"):
            items = [r for r in groups if r["dimension"] == dim]
            for r in items:
                r["change"] = round(r["current"] - r["previous"], 2)
            items.sort(key=lambda x: abs(x["change"]), reverse=True)
            if abs(sum(x["change"] for x in items) - delta) > 0.005:
                raise HTTPException(500, "Breakdown does not reconcile.")
            if len(items) > 15:
                rest = {
                    k: round(sum(x[k] for x in items[15:]), 2)
                    for k in ("current", "previous", "change")
                }
                items = items[:15] + [dict(label="Remaining groups", **rest)]
            parts[dim] = items
        return dict(
            window=span,
            groups=parts,
            current=a["gmv"],
            previous=b["gmv"],
            change=delta,
            volume=(a["priced"] - b["priced"]) * b["aov"],
            basket=a["priced"] * (a["aov"] - b["aov"]),
            orders=a["priced"],
            prior_orders=b["priced"],
        )

    return cached((area, metadata(conn)["refreshed_at"], f), create)


rules = [
    (
        "gmv",
        "Sales",
        "Merchandise value",
        "Inspect order volume and basket size in the leading categories.",
        "Grow delivered merchandise",
        1,
    ),
    (
        "aov",
        "Sales",
        "Basket value",
        "Review category mix and test related-product bundles.",
        "Increase value per basket",
        1,
    ),
    (
        "repeat_pct",
        "Customers",
        "Returning buyers",
        "Check first-purchase cohorts before testing follow-ups.",
        "Increase repeat participation",
        1,
    ),
    (
        "rating",
        "Customers",
        "Customer ratings",
        "Compare low-rated categories within delivery bands.",
        "Improve ratings",
        1,
    ),
    (
        "late_pct",
        "Delivery",
        "Late deliveries",
        "Review handoff times in the highest-delay states.",
        "Reduce lateness",
        -1,
    ),
    (
        "cancellation_pct",
        "Sales",
        "Cancellations",
        "Review status and seller mix before changing fulfillment.",
        "Reduce cancellations",
        -1,
    ),
]


def insights(data):
    cards = []
    for key, category, title, action, goal, direction in rules:
        a, b = data["summary"][key], data["previous"][key]
        if a is None or b is None:
            continue
        change = a - b
        adverse = change * direction < 0
        priority = (
            "High"
            if adverse and abs(change) >= 0.1 * abs(b)
            else "Medium"
            if adverse
            else "Monitor"
        )
        cards.append(
            dict(
                metric=key,
                category=category,
                title=title,
                current=a,
                previous=b,
                change=change,
                priority=priority,
                action=action,
                goal=goal,
                finding="Moved away from target" if adverse else "Stable or favorable",
            )
        )
    return dict(
        cards=cards,
        window=data["window"],
        orders=data["summary"]["orders"],
        prior_orders=data["previous"]["orders"],
    )


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    growth: float = Field(0, ge=-100, le=300)
    basket: float = Field(0, ge=-100, le=300)
    freight: float = Field(0, ge=-100, le=300)
    cancellation_pct: float | None = Field(None, ge=0, le=100)
    late_pct: float | None = Field(None, ge=0, le=100)
    repeat_pct: float | None = Field(None, ge=0, le=100)


def simulate(s, x):
    if not s["delivered"] or not s["gmv"] or s["cancellation_pct"] >= 100:
        raise HTTPException(422, "Choose a baseline with delivered purchases.")
    rates = {k: s[k] if v is None else v for k, v in x.model_dump().items() if k.endswith("_pct")}
    factor = (
        (1 + x.growth / 100) * (100 - rates["cancellation_pct"]) / (100 - s["cancellation_pct"])
    )
    result = dict(
        **rates,
        orders=s["orders"] * (1 + x.growth / 100),
        delivered=s["delivered"] * factor,
        gmv=s["gmv"] * factor * (1 + x.basket / 100),
        aov=s["aov"] * (1 + x.basket / 100),
        freight=s["freight"] * factor * (1 + x.freight / 100),
        late=s["timed"] * factor * rates["late_pct"] / 100
        if s["timed"] and rates["late_pct"] is not None
        else None,
        repeat_buyers=s["customers"] * factor * rates["repeat_pct"] / 100
        if rates["repeat_pct"] is not None
        else None,
    )
    base = {**s, "repeat_buyers": s["customers"] * s["repeat_pct"] / 100}
    return [
        dict(
            metric=k,
            baseline=base[k],
            scenario=v,
            change=v - base[k] if v is not None and base[k] is not None else None,
            percent=(v / base[k] - 1) * 100 if base[k] and v is not None else None,
        )
        for k, v in result.items()
    ]


@router.post("/simulator")
def simulator(filters: Annotated[Filters, Query()], scenario: Scenario):
    data = read(report, "overview", filters)
    return {"baseline": data["summary"], "results": simulate(data["summary"], scenario)}


@router.get("/analytics/root-causes")
def diagnosis(filters: Annotated[Filters, Query()]):
    return read(analysis, "diagnosis", filters)


@router.get("/forecasting")
def forecasting(filters: Annotated[Forecast, Query()]):
    return read(analysis, "forecasting", filters)


@router.get("/insights")
def recommendations(filters: Annotated[Filters, Query()]):
    return read(analysis, "insights", filters)


@router.get("/anomalies")
def alerts(filters: Annotated[Filters, Query()]):
    return read(analysis, "anomalies", filters)
