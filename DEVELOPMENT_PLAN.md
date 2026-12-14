# CommerceIQ development plan

CommerceIQ helps a commerce manager explain changes in orders, merchandise value, service quality and demand using the local Brazilian E-Commerce Public Dataset by Olist. Build a reproducible analytical product on Windows 11 with 16 GB RAM. Keep all normal workflows local and free.

[PROJECT_STATUS.md](PROJECT_STATUS.md) is the single record of completed work, evidence, blockers and the next approval. This plan defines scope and acceptance criteria. At each phase boundary run the relevant checks, update the tracker, give a completion report and wait for approval. Never use example business values in the app.

## Starting conditions and decisions

- The initial project folder is empty. Use it as the repository root. Python 3.13.12 x64 and pip 25.3 are available. Node, npm, Git, PostgreSQL tools and Docker were absent from PATH and common install locations. Chrome and Edge are present.
- Use a repository-local Python virtual environment, portable Node 24 with bundled npm, and portable Git for Windows if needed. Avoid machine configuration changes. Lock resolved dependencies separately for Python and JavaScript. Keep generated dependencies and installation archives out of Git.
- Start with FastAPI, Pydantic settings, Uvicorn, React, Vite, Tailwind CSS, React Router, Lucide, Axios and TanStack Query. Use Pytest with TestClient, Vitest with Testing Library, and a browser smoke check. Install additional packages with the features that exercise them. Rebuild and test lockfiles when adding dependencies.
- Bind the local services to loopback. Use a relative /api path with a development proxy, restricted CORS and server-only secrets. No database dependency for process health. Distinguish process health, data readiness and last successful ingestion.
- Use only the nine local, user-provided CSVs. Do not download Olist data, infer counts or report historical coverage before validation. Resolve paths relative to the project. Keep original inputs immutable and protect generated row-level data. Use isolated fixtures only for tests.
- PostgreSQL setup belongs to Phase 2. A local server and a dedicated database role will be needed. Docker Compose will be an optional reproducibility path. Confirm before destructive database changes, global changes or paid services. Power BI Desktop is needed only for native report authoring.

## Architecture and boundaries

```mermaid
flowchart LR
    CSV[Read-only Olist CSVs] --> V[Validation and profiling]
    V --> Q[Quality report and ingestion gate]
    Q --> E[ETL and run ledger]
    E --> R[Rejected rows and reasons]
    E --> S[(PostgreSQL staging)]
    S --> C[(Clean relational data)]
    C --> W[(Star schema and views)]
    W --> A[Python analytics and evaluation]
    A --> F[FastAPI v1]
    W --> F
    F --> UI[React workspace]
    F --> Reports[Filtered exports]
    W --> BI[Power BI read-only views]
    C --> P[As-of replay worker]
    P --> I[(Isolated replay schema)]
    I --> F
```

The diagram is the target. Phase 1 connects only the React workspace and the versioned service health API. Later, the browser receives bounded aggregates and paginated results. Keep transformations out of UI components. Keep heavy backtests, bulk ingestion and scheduled replay out of request handlers.

| Location | Responsibility |
| --- | --- |
| frontend/src | App bootstrap, routing, layouts, components, charts, API client, hooks, context, utilities and assets |
| backend/app | Versioned routes, typed schemas, configuration, services, analytics, database access and models |
| backend/migrations, backend/tests | Alembic revisions and API tests |
| data, pipelines, scripts | Local raw, processed, rejected and incoming zones, ETL stages, entry points and setup |
| sql | Schema, transformations, business queries, views and integrity checks |
| notebooks | Ordered, reproducible exploration and model evaluation |
| ml | Segmentation, forecasting, anomaly detection, evaluation and ignored model artifacts |
| powerbi, reports, docs, tests | BI guides and measures, generated outputs, methodology and cross-layer checks |

Reserve directories with .gitkeep where needed. Create executable modules, notebooks and Docker definitions in the phases that can test them. Do not ship empty implementations or invented reports.

## Database design outline

Use SQLAlchemy, psycopg and Alembic. Start with three PostgreSQL schemas. Staging preserves source records, source file identity, row position and run ID. Clean tables enforce validated domains and relationships. Warehouse dimensions conform across facts. A separate control ledger records source hashes, timestamps, row reconciliation, failures and the last committed snapshot. Replay uses its own namespace and checkpoints.

| Proposed warehouse relation | Grain and join policy |
| --- | --- |
| fact_orders | One order_id, purchase date, status and customer reference |
| fact_order_items | One order_id and order_item_id, seller, product, price and freight |
| fact_payments | One order_id and payment_sequential, tender and paid amount |
| fact_reviews | One validated review event. Profile review IDs and repeated order reviews before choosing the key |
| fact_delivery | At most one delivery timeline per order. Require valid delivered timestamps for service metrics |
| dim_customers | One customer_id linked to customer_unique_id for cross-order identity |
| dim_products, dim_product_category, dim_sellers | One validated source entity per key with category translation and explicit unknown handling |
| dim_date, dim_geography | One calendar day and one resolved ZIP prefix respectively. Aggregate coordinates and flag ambiguous mappings before joins |

Confirm candidate keys in profiling. Enforce primary, foreign and unique constraints after validation. Index joins and common date and filter predicates. Measure plans before materializing aggregates. Preaggregate child facts at the requested grain before joining. For mixed-category orders, distinguish item attribution from order eligibility. Never sum repeated order-level payments across items.

## Milestones and acceptance checks

### 1. Foundation

1. Inventory the workspace, tooling and missing prerequisites. Write the plan and tracker.
2. Initialize Git, protect credentials and local data, create folders and check the nine expected names. Ask for missing files without reading records.
3. Configure validated environment settings, structured logs, versioned service health, API docs and a responsive React setup view with loading, unavailable and recovery states.
4. Test API contracts and UI states, lint and build. Start both local services, check the API directly and through Vite, and verify browser behavior. Document reproducible Windows commands.

Exit with a Phase 1 report. Require confirmation that all nine files have been added **and** explicit Phase 2 approval. No profiling before this gate.

### 2. Data engineering

1. First run scripts/validate_dataset.py against the local files. Check readability, sizes, headers, types, actual counts, nulls, duplicates, candidate keys, referential integrity and observed date range. Persist reports/dataset_validation_report.json. Stop before ingestion on blocking issues.
2. Add Pandas, NumPy and Pandera. Document per-field cleaning, timestamp rules, translations, delivery features and quarantine policy. Preserve missing events and outliers where meaningful. Stream large inputs in chunks.
3. Configure PostgreSQL, migrations, staging and clean schemas. Implement extract, validate, transform, load and orchestration with full and incremental transactions, rejection reasons, metadata, rollback and repeat-safe writes.
4. Test invalid rows, missing references, failed transactions, repeated loads and source-to-target reconciliation. Record real elapsed times. Produce the first two notebooks on understanding and cleaning.

### 3. Warehouse, SQL and exploration

1. Migrate facts, dimensions, indexes, reusable views and quality assertions. Document keys, grain and relationships with an ER diagram. Measure query plans.
2. Write at least 40 executable business queries with questions and interpretation guides. Cover joins, aggregates, HAVING, CASE, subqueries, CTEs, ranking, LAG/LEAD, cumulative and rolling windows, cohorts, segments and growth.
3. Define each KPI with formula, units, eligible statuses, exclusions, sources and limitations. Keep BRL merchandise value, payments and freight distinct. Reconcile totals using independent SQL and Python paths, including multi-item, multi-payment and multi-review cases.
4. Complete exploration, segmentation, delivery and statistical notebooks with SciPy, sample sizes, effect sizes and limitations. Re-run from a clean kernel. Associations cannot establish cause.

### 4. Core application

1. Implement validated, parameterized analytical endpoints with bounded pagination, sorting, filter options and consistent errors. Apply purchase dates, category, customer state, seller, status and payment method consistently. Handle incomplete periods and missing baselines.
2. Build the responsive navigation shell, search, date controls, theme, accessible tables, definitions, drill-downs and charts using Recharts and Plotly. Show historical coverage and filter scope.
3. Deliver Executive Overview with ten KPIs and eight breakdowns, Sales and Revenue, Customer Intelligence, Product Intelligence, Seller Performance, Delivery and Logistics, Geographic Analytics, Customer Satisfaction, Settings and Data Dictionary. Include trends, Pareto and ABC, cohorts, normalized seller scores with sample thresholds, state comparisons and review relationships.
4. Verify API and UI totals against SQL for filtered and empty slices. Test loading, failures, recovery, pagination and responsive layouts.

### 5. Advanced analytics

1. Add historical RFM segmentation using a data-relative reference date. Explain repeat behavior and retention limits. Extend seller, category and geography drill-downs.
2. Implement Root Cause Analysis with matched periods, ranked contributions, decomposition, waterfall and evidence. Reconcile additive contributions to the observed change.
3. Implement Forecasting for GMV and orders with chronological backtests, naive and seasonal baselines, moving averages, smoothing and eligible ARIMA models. Compare MAE, RMSE and WAPE, guard MAPE against zeros. Support 7, 30 and 90 days only with sufficient history. Save evaluations, intervals where valid and notebook 07.
4. Implement Anomaly Detection using IQR, rolling Z-scores and justified Isolation Forest comparisons. Report observed and expected values, severity, context and investigation. Add Statsmodels, scikit-learn and Joblib as needed.
5. Build the Business Decision Simulator and Business Insights. Test identity scenarios, overlapping assumptions, invalid rates, leakage and evidence for each recommendation. Clearly label hypothetical results and historical forecasts.

### 6. Automation, BI and reporting

1. Use APScheduler in a single worker. Release linked historical records only as they become available. Test pause, resume, isolated reset, crash recovery, deduplication and alerts. Label replay explicitly.
2. Deliver Pipeline Monitoring, Data Quality, Reports and Exports. Reconcile ledger totals, completeness, integrity and duration. Validate CSV, Excel and PDF contents against filtered results, with definitions, time, evidence and limitations.
3. Provide Power BI views and exports, Power Query steps, date table, relationships, DAX, slicers, drill-through, tooltips, formatting, scenarios and refresh guide for five dashboards. Cross-check against SQL. Supply native files only if actually authored and verified.

### 7. Quality and portfolio

1. Run regression and integration suites, rebuild on clean installs, exercise optional Compose, measure memory, pipeline and query performance on real data, and retest optimizations.
2. Finish the README, architecture, data and KPI dictionaries, business questions, ETL, SQL and ML methodology, limitations, case study and interview preparation. Include screenshots, reproducible notebooks, reviewed sample reports, a demo script and evidence-based resume bullets.
3. Audit tracked files for private data and credentials. Verify the full path from CSV to dashboards, replay and exports. Report remaining gaps and measured results. Release only after all mandatory acceptance checks pass.
