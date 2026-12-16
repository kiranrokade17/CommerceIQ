# Architecture and operating boundaries

## Current runtime

The browser loads a Vite-served React application on 127.0.0.1 port 5173. Axios uses relative URLs. The /api proxy forwards to Uvicorn on 127.0.0.1 port 8000. TanStack Query manages warehouse metadata, report and table requests. Only the Data source screen polls process health every 30 seconds. Its checklist refreshes on request and when stale queries regain focus.

| Endpoint | Success | Failure semantics |
| --- | --- | --- |
| GET /api/v1/filters and analytical reports | [Dashboard guide](dashboard_guide.md) lists reports and options | Invalid input returns 422. Missing warehouse or lost connection returns 503 |
| GET /api/v1/tables/{name} | Sorted page or CSV download | Oversized export returns 413 |
| GET /api/v1/health | Process status, application version and environment | Connection failure indicates that the API cannot be reached |
| GET /api/v1/setup/files | Configured relative directory, UTC check time and one presence flag per expected source | HTTP 503 if the directory cannot be listed. A missing individual file has a false flag |
| GET /api/openapi.json and /api/docs | OpenAPI specification and interactive documentation | Disabled in production mode |

The server keeps the filename allowlist. It compares directory entries, excludes symlinks and returns neither absolute paths nor unknown filenames. The client has no endpoint for arbitrary filesystem paths or uploads. The folder is resolved against the repository root, independently of the server working directory. The process reports structured JSON request logs with route template, identifier, status and elapsed milliseconds. Responses include X-Request-ID and disable caching. Request bodies and query values are excluded from the request log.

## Data boundaries

The [implementation plan](../DEVELOPMENT_PLAN.md) contains the target diagram. A separate validator checks every source record before ingestion. The first Alembic migration creates control, staging and clean schemas. Psycopg streams records into PostgreSQL. Pandera and NumPy enforce reconciliation before commit. See [ETL methodology](etl_methodology.md) for the load sequence and recovery rules.

Migration 002 creates [six dimensions and five facts](data_dictionary.md), their indexes, reusable views and a materialized order summary. It backfills the last successful ingestion if one exists. Each changed import upserts the current clean snapshot, recalculates planner statistics and refreshes order_metrics in the same database transaction. The importer and the migration share an advisory lock. The non-concurrent materialized refresh can briefly block readers. This tradeoff keeps publication atomic on a local laptop. Unchanged runs skip this work.

A single order may have multiple items, payments and reviews. For example, joining two items and two payments on order ID creates four rows. Summing either child value at that point counts it twice. Each child must first be aggregated at a common reporting grain. A category slice must document whether it measures item contribution or selects whole orders. The [warehouse checker](../scripts/check_warehouse.py) compares SQL with independent Python calculations.

A future replay worker will maintain separate as-of state. It must never reveal a delivery or review before its timestamp. Historical analytics, forecasts and scenario assumptions need distinct provenance in the UI and reports.

## Operational scope

Analytical requests use read-only repeatable-read transactions with a 20-second SQL statement timeout. A process-local cache retains up to 64 entries keyed by warehouse refresh and request parameters. Exports bypass this cache. Separate requests can see different refreshes, so check snapshot IDs when reconciling results during ingestion. The setup API remains independent of PostgreSQL. Keep the services on loopback. Scheduled jobs, report generation and external BI connections remain pending.
