from typing import Annotated, Literal

import psycopg
from fastapi import APIRouter, HTTPException, Query, Response

from ..analytics.service import metadata, report, rows, table
from ..database.connection import connect
from ..schemas.analytics import Filters, Report, TableFilters, TableResult

router = APIRouter(prefix="/api/v1", tags=["Historical analytics"])


def read(operation, *args):
    try:
        with connect() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            conn.execute("SET LOCAL statement_timeout = '20s'")
            return operation(conn, *args)
    except (OSError, psycopg.OperationalError, psycopg.errors.UndefinedTable) as exc:
        raise HTTPException(
            503, "Warehouse unavailable. Check PostgreSQL and the latest migration."
        ) from exc


@router.get("/filters")
def filters():
    """List historical coverage, comparison months and filter values."""
    return read(metadata)


@router.get("/sellers/options")
def sellers(q: Annotated[str, Query(max_length=32, pattern="^[a-f0-9]*$")] = ""):
    return read(
        rows,
        """SELECT seller_id,state AS origin FROM warehouse.dim_sellers
                         WHERE strpos(seller_id,%s)>0 ORDER BY seller_id LIMIT 50""",
        (q,),
    )


def endpoint(area):
    def fetch(filters: Annotated[Filters, Query()]) -> Report:
        return read(report, area, filters)

    fetch.__name__ = area + "_report"
    return fetch


for area, path in {
    "overview": "/overview",
    "sales": "/sales/trends",
    "customers": "/customers/segments",
    "products": "/products/performance",
    "sellers": "/sellers/performance",
    "delivery": "/delivery/performance",
    "geography": "/geography/performance",
    "reviews": "/reviews/analysis",
}.items():
    router.add_api_route(path, endpoint(area), methods=["GET"], response_model=Report)


@router.get("/sales/categories")
def categories(filters: Annotated[Filters, Query()]):
    return read(report, "sales", filters)["sections"]["categories"]


@router.get("/customers/cohorts")
def cohorts(filters: Annotated[Filters, Query()]):
    return read(report, "customers", filters)["sections"]["cohorts"]


@router.get(
    "/tables/{name}", response_model=TableResult, responses={200: {"content": {"text/csv": {}}}}
)
def analytical_table(
    name: Literal["orders", "customers", "products", "sellers", "states", "categories", "reviews"],
    filters: Annotated[TableFilters, Query()],
):
    """Request a sorted page or export all matching rows with format=csv."""
    data = read(table, name, filters)
    if filters.format == "csv":
        return Response(
            data,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="commerceiq-{name}.csv"'},
        )
    return data
