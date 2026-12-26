# Architecture and operating boundaries

## Current runtime

The release serves the built React application, hashed assets and API on 127.0.0.1 port 8000. The launcher starts one Uvicorn worker, ignores forwarded headers, caps concurrency at 24 and preflights migration and snapshot availability. The release entry point restricts hostnames, rejects cross-origin POST requests, applies a content policy, disables API docs and caches versioned assets. The optional development UI uses Vite on port 5173 with an API proxy. TanStack Query manages metadata, report and table requests.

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

Migration 003 adds isolated replay state and BI projections. One APScheduler worker advances only running sessions. The transaction takes a shared ingestion lock and an exclusive replay lock. It commits released purchases, the timestamp and ID cursor, next execution time and event log together. An interrupted transaction can retry from the previous checkpoint. A changed warehouse snapshot hides the old projections and requires a reset. Reset archives the session. Archived purchases and events remain in PostgreSQL.

Replay exposes items at purchase, payments at recorded approval, reviews after both creation and response, and delivery timestamps only when reached. A batch checks completed calendar days for order counts above the preceding 28-day mean plus three population standard deviations, with a minimum mean of ten. It logs the largest qualifying spike in that batch. The final batch advances the clock to the last known outcome so delayed responses become visible. Final order status is withheld. Regular dashboards always use the complete historical snapshot.

## Additional API routes

All routes below use the /api/v1 prefix. Analytical GET requests use the [shared filters](dashboard_guide.md).

| Route | Method and purpose |
| --- | --- |
| /analytics/root-causes | GET matched GMV contributions and volume decomposition |
| /forecasting | GET with target gmv or orders and horizon 7, 30 or 90 |
| /anomalies and /insights | GET evidence and investigation guidance |
| /simulator | POST JSON with growth, basket and freight changes and optional cancellation_pct, late_pct and repeat_pct levels |
| /pipeline/status and /data-quality | GET recent ledger and whole-snapshot quality |
| /replay | GET active session, released totals and last 30 events |
| /replay/start, /replay/pause, /replay/resume and /replay/reset | POST JSON with batch_size from 1 to 5,000 using the workspace request header. Start sets size. Resume retains size |
| /reports/export | GET kind executive, customers, sellers, quality or forecast and format csv, xlsx or pdf |

## Operational scope

Analytical requests use read-only repeatable-read transactions with a 20-second SQL statement timeout. A process-local cache retains up to 64 entries keyed by warehouse refresh and request parameters. Table CSV downloads bypass this cache. Separate requests can see different refreshes, so check snapshot IDs when reconciling results during ingestion. The setup API remains independent of PostgreSQL. Keep the services on loopback. See [Power BI](../powerbi/README.md) for import and refresh.
