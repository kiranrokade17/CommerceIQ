# Architecture and operating boundaries

## Current runtime

The browser loads a Vite-served React application on 127.0.0.1 port 5173. Axios uses relative URLs. The /api proxy forwards to Uvicorn on 127.0.0.1 port 8000. TanStack Query owns the request lifecycle. The header polls process health every 30 seconds. The checklist refreshes on request and when stale queries regain focus. A manual refresh requests both endpoints.

| Endpoint | Success | Failure semantics |
| --- | --- | --- |
| GET /api/v1/health | Process status, application version and environment | Connection failure indicates that the API cannot be reached |
| GET /api/v1/setup/files | Configured relative directory, UTC check time and one presence flag per expected source | HTTP 503 if the directory cannot be listed. A missing individual file has a false flag |
| GET /api/openapi.json and /api/docs | OpenAPI specification and interactive documentation | Disabled in production mode |

The server keeps the filename allowlist. It compares directory entries, excludes symlinks and returns neither absolute paths nor unknown filenames. The client has no endpoint for arbitrary filesystem paths or uploads. The folder is resolved against the repository root, independently of the server working directory. The process reports structured JSON request logs with route template, identifier, status and elapsed milliseconds. Responses include X-Request-ID and disable caching. Request bodies and query values are excluded from the request log.

## Data boundaries

The [implementation plan](../DEVELOPMENT_PLAN.md) contains the target diagram and fact grains. A separate validator checks every source record before ingestion. The first Alembic migration creates control, staging and clean schemas. Psycopg streams records into PostgreSQL. Pandera and NumPy enforce reconciliation before commit. See [ETL methodology](etl_methodology.md) for the load sequence and recovery rules. The warehouse is planned for Phase 3.

A single order may have multiple items, payments and reviews. For example, joining two items and two payments on order ID creates four rows. Summing either child value at that point counts it twice. Each child must first be aggregated at a common reporting grain. A category slice must document whether it measures item contribution or selects whole orders. Tests will compare SQL against independent Python calculations.

A future replay worker will maintain separate as-of state. It must never reveal a delivery or review before its timestamp. Historical analytics, forecasts and scenario assumptions need distinct provenance in the UI and reports.

## Operational scope

The current services are local development processes. The CLI, migrations and quality checks use the database. The setup API remains independent of PostgreSQL. Analytical endpoints, scheduled jobs, reporting and external BI consumers are planned for later phases.
