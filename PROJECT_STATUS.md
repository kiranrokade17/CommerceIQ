# CommerceIQ development tracker

Updated 2026-12-27. The [development plan](DEVELOPMENT_PLAN.md) defines phase boundaries and checks. The request to complete the remaining work authorizes Phases 5 through 7 in sequence.

| Phase | Status | Completion evidence or remaining work |
| --- | --- | --- |
| 1. Foundation | Complete | Repository, architecture, isolated dependencies, API, setup screen and startup checks verified |
| 2. Data engineering | Complete | Nine CSVs profiled and ingested, PostgreSQL and export counts reconciled, repeat runs and rollback tested |
| 3. Warehouse and SQL | Complete | 6 dimensions, 5 facts, 45 executed queries, 15 reconciled measures, 6 notebooks |
| 4. Core application | Complete | Eight dashboards, read-only APIs, seven downloadable tables, verified SQL and browser results |
| 5. Advanced analytics | Complete | Forecast evaluation, GMV drivers, scenarios, alerts and insights |
| 6. Automation and BI | Complete | Transactional replay, monitoring, quality, six reconciled BI extracts, five report types |
| 7. Quality and portfolio | Complete for local use | Release build, 20 browser routes, 32 Python and 11 frontend tests, seven notebooks and documentation |

## Phase 1 record

Initial inventory found an empty workspace, Windows PowerShell 5.1, Python 3.13.12 and pip 25.3. Git, Node.js, npm, PostgreSQL tools and Docker were unavailable on PATH. Use project-local tools and defer PostgreSQL setup to Phase 2.

### Delivered

- Initialized local Git on main. Excluded credentials, tooling, original files and derived outputs before the first commit. No remote was configured. With no Git author configured, project commits use a command-local Codex identity.
- Created the monorepo in the original folder. Documented the [runtime](docs/architecture.md), target design, [Windows setup](README.md) and [dataset handling](data/README.md).
- Installed portable Node.js 24.24.0, npm 11.21.3 and Git for Windows 2.56.1.windows.2 under .tools. Verified downloaded archives by SHA-256. Python packages stay in .venv and frontend packages stay in frontend/node_modules.
- Added validated settings, restricted CORS, structured request logs, Swagger, versioned process health and a read-only check of expected filenames.
- Connected the responsive React workspace to the local service. Added refresh, path copying, progress, light and dark themes, loading states and error recovery.

### Verification on 2026-12-15

| Check | Observed outcome |
| --- | --- |
| Python dependency installation and pip check | Passed in a second virtual environment using the pinned requirements |
| Pytest | 10 passed. Includes service health, CORS, storage failure, partial and complete filename lists, path restrictions and docs configuration |
| Ruff lint and formatting | Passed |
| npm ci, ESLint and production Vite build | Passed in an isolated frontend copy using package-lock.json |
| Vitest and React Testing Library | 6 passed. Covers loading, missing and present files, retry, clipboard, theme and docs visibility |
| Uvicorn and Vite | HTTP health returned ok directly on port 8000 and through port 5173. Swagger displayed both operations |
| Chrome | Checked 320, 390, 680, 768, 990, 1100 and 1440 px widths with no horizontal overflow. Verified refresh, clipboard, dark theme persistence and recovery from an intercepted HTTP 503. No uncaught page errors |
| Source and Git checks | The folder started empty. All nine expected filenames were subsequently detected and confirmed ignored by Git |

Initial tests caught incorrect filename matching and overly broad origin parsing. Both were fixed and retested. The build initially referenced a missing Inter stylesheet. It now bundles the package entry point.

## Phase 2 record

2026-12-15 — The user approved Phase 2 and confirmed readiness before validation. All nine original files passed the source contract. The observed purchase range runs from 2016-09-04 21:15:19 to 2018-10-17 17:30:18. Preserve the source timestamps without timezone conversion.

### Source reconciliation

| Source | Staged | Quarantined | Clean rows |
| --- | ---: | ---: | ---: |
| Categories | 71 | 0 | 71 |
| Geolocation | 1,000,163 | 261,831 | 19,015 |
| Customers | 99,441 | 0 | 99,441 |
| Sellers | 3,095 | 0 | 3,095 |
| Products | 32,951 | 0 | 32,951 |
| Orders | 99,441 | 0 | 99,441 |
| Items | 112,650 | 0 | 112,650 |
| Payments | 103,886 | 0 | 103,886 |
| Reviews | 99,224 | 0 | 99,224 |
| **Total** | **1,550,922** | **261,831** | **569,774** |

The pipeline accepted 1,289,091 source rows. The only exclusions were exact duplicate geolocation observations. The remaining 738,332 observations were grouped into 19,015 ZIP prefixes, explaining the difference between accepted and clean totals. Eight prefixes had observations in multiple states.

- All six mandatory relationships passed. Missing optional ZIP lookups affected 278 customers and 7 sellers. A further 610 products lacked categories and 13 products had untranslated category names. These rows were retained.
- 99,441 customer records represent 96,096 distinct customer_unique_id values. The combined review ID and order ID was unique. Review ID alone had 814 repeats beyond the first occurrence.
- Of 96,478 delivered orders, 96,470 had valid delivery timing. Eight remain in order counts with null duration and delay. Two payments had zero installments, represented as unknown in clean data.

### Delivery and verification

- Installed isolated Windows PostgreSQL 17.12 on loopback port 55432. Alembic reached 001_ingestion. Source, control and cleaned relations are operational. The PostgreSQL process is started on demand, with credentials and database files inside ignored .tools.
- Full committed snapshot `0f978725-b833-452b-b821-5039f55f80c5` recorded 10.330 s for validation and 33.913 s for staging, transformations, checks and export through the final ledger update. Times reflect this machine and this run. Full and incremental reruns both recorded unchanged, with no extra source rows.
- Separate checks verified hashes, staging, accepted and rejected counts, exported files, identity and delivery grain, and exact all-status sums of item prices, freight and payment amounts independently across CSV and SQL.
- Executed both notebooks from fresh kernels. Passed 24 Python tests, six frontend tests, Ruff, ESLint, production frontend build and Chrome checks. The isolated PostgreSQL test exercised incremental updates, rollback after a forced export error and retry.
- Local evidence is in `reports/dataset_validation_report.json`, `reports/ingestion_checks.json`, per-run reports and executed notebook copies. Use [ETL methodology](docs/etl_methodology.md) and the [run instructions](README.md) to reproduce it.

### Issues resolved and remaining scope

Two initial database load attempts rolled back. Replaced a driver COPY count with an explicit staging count. Canceled a slow export, checked the query plan and added ANALYZE before same-transaction joins. Failed runs remain in control.runs. The canceled export folder is marked FAILED.txt. Use only a committed snapshot with SUCCESS.json.

Incremental loads accept changed files in complete snapshots and refuse disappearing keys. The browser remains a file checklist.

## Phase 3 record

2026-12-15 — Approved and completed against the original committed snapshot. Rechecked Phase 2 hashes, output counts, amounts and PostgreSQL status before the warehouse backfill.

### Delivered

- Migration 002_warehouse populated six dimensions and five facts. The order materialization combines separate item, payment and review aggregates. Changed loads update the warehouse inside the ingestion transaction. A standard refresh can block readers briefly.
- Added 45 [business SQL questions](docs/business_questions.md) with methods and interpretation, the [model and ER diagram](docs/data_dictionary.md), [KPI dictionary](docs/kpi_dictionary.md), [findings and limitations](docs/sql_analysis.md), and notebooks 03–06. Pinned SciPy and Matplotlib locally.
- Preserved sparse months and one delivered order without payment records. The monthly comparison rule admits 18 of 26 months. The historical RFM reference is 2018-08-30.

### Verification

- [Warehouse checks](scripts/check_warehouse.py) passed. All 15 overview measures agreed with independent Python calculations from the original CSVs. BRL totals matched exactly. Delivered GMV was 13,221,498.11 across 96,478 orders. Recorded payments totaled 15,422,461.77 and freight charges totaled 2,198,275.64.
- All 45 statements produced results against PostgreSQL. Execution plans and buffer measurements are in reports/query_plans.json. The slowest server execution observed in this run was 380.433 ms. The reports folder also contains warehouse_checks.json and six executed notebooks.
- All six notebooks ran from fresh kernels. The statistical notebook compares review timing and first-purchase restrictions separately. Among 88,210 eligible first purchases with responses at or after delivery, the late group had a 10.04 percentage point higher low-rating share (95% interval 8.30–11.91). This observational result cannot establish causality.
- 25 Python tests and 6 frontend tests passed, along with Python dependency checks, Ruff, ESLint and the Vite production build. The isolated PostgreSQL tests exercised warehouse updates, rollback, two lines × two payments × two reviews, missing comparison periods and all 45 queries on sparse fixtures.

## Phase 4 record

2026-12-16 — Approved and completed. The [dashboard guide](docs/dashboard_guide.md) includes operating instructions, API routes, definitions and limitations. See the [executive overview](docs/executive-overview.png).

### Delivered

- Built eight dashboards covering executive metrics, sales, customers, products, sellers, delivery, geography and satisfaction. Added search, URL filters, drill-downs, server pagination, CSV, theme, settings and methodology. Data source remains available at /setup.
- The default period uses February through July 2018, the last six consecutive complete months. All history is selectable. The initial view shows 40,210 orders and BRL 5,454,903.48 in delivered GMV. Rule-based RFM and seller scoring are descriptive.

### Verification

- Rechecked 15 warehouse metrics. The [dashboard checker](scripts/check_dashboards.py) reconciled eight reports, 100 seller scores, default and filtered exports, calendar-month sales and an empty selection. Independent SQL matched the São Paulo, Health Beauty and Credit Card filter at 1,422 orders and BRL 178,362.76. See reports/dashboard_checks.json locally.
- Passed 28 Python tests, 11 frontend tests, Ruff, ESLint and production build. Chrome exercised all 11 routes at widths from 320 to 1,440 pixels. Verified browser CSV, pagination, sorting, details, date changes, search, settings persistence, mobile navigation and the cohort heatmap against the built frontend.
- Fixed cohort overflow and excluded non-delivered merchandise from exported GMV. A browser check initially opened the date picker before the prior filter change completed. Waiting for the expected headline total resolved the test race.

### Remaining limits

The local app uses historical data and has no public deployment or authentication. CSV exports stop at 100,000 rows or about 32 million characters. Vite still warns about the lazy Plotly cohort bundle at 1.37 MB minified, about 452 KB gzip. The state map also loads on demand.

## Phase 5 record

2026-12-27 — The request to finish all remaining phases supersedes the earlier approval pause. Added five decision pages and APIs, extending the existing historical RFM analysis. The default GMV change reconciles across all three breakdowns and two components. The checker found 34 candidate anomalies in the default selection and exercised six historical forecasts. Held-out GMV WAPE ranged from 20.70% to 35.08%. See [methodology](docs/ml_methodology.md) for limits and notebook 07 for reproduction. Three decision tests and the warehouse checker passed. Full release checks follow in Phase 7.

## Phase 6 record

2026-12-27 — Migration 003 added replay and BI schemas. Replay uses one scheduler, transaction checkpoints and timestamp-gated views. A forced-rollback run released 99,441 distinct purchases, 112,650 lines and 99,224 reviews with two volume alerts. Verified pause, resume, checkpoint recovery and reset. The scheduler test also ran against an isolated database. Completed replay shows 96,476 timestamped deliveries. Two delivered orders have no recorded delivery time.

The report checker opened all 15 format and report combinations, verifying the São Paulo filtered GMV or snapshot exclusion total. Corrected PostgreSQL COPY to select from each view. Reconciled six CSV exports with PostgreSQL, including BRL 13,221,498.11 GMV. [Power BI instructions](powerbi/README.md) cover model setup and DAX. Desktop authoring remains unverified.

## Phase 7 record

2026-12-27 — Prepared the [Windows release](scripts/start-release.ps1). It serves the built UI and API on 127.0.0.1 port 8000 with one worker. See [README](README.md), [case study](docs/business_case_study.md), [sample report](docs/sample-executive.pdf), [demo and interview guide](docs/interview_preparation.md) and [limitations](docs/limitations.md).

### Verification

- Clean installs from the pinned Python requirements and npm lock completed in isolated folders. The Python suite passed all 32 tests in both environments. The frontend suite passed 11 tests. Dependency consistency, Ruff, ESLint and Vite checks passed.
- Rechecked source reconciliation, all 15 warehouse measures, all 45 analytical queries, eight dashboard totals, six forecasts, replay recovery and 15 report outputs. Executed all seven notebooks in fresh kernels. No raw CSV, credentials, model artifacts or row-level BI extracts were staged.
- Chrome loaded all 20 routes on the built release at 1,440, 1,024, 390 and 320 pixels. The initial release check found an inline theme script blocked by the content policy and a missing setup image. Bundling both fixed the issues. Rechecked filtering, paging, CSV and PDF downloads, scenario pinning, forecast selection, dark theme persistence and mobile navigation.

### Measurements and release boundary

The original committed load recorded 33.913 seconds. On this verification run PostgreSQL execution time across 45 queries had a median of 344.862 ms and maximum of 1,435.442 ms. The in-process overview request took 5.69 s for full history and 2.31 s for the opening six months during concurrent checks. The release Python worker reached a peak Windows working set of about 224 MiB during browser tests, excluding the database and Chrome. These observations describe this laptop and workload.

The release targets a trusted local user. No public hosting, shared authentication or native Power BI file was deployed. Docker Compose and Power BI Desktop are unavailable on this machine. The Plotly cohort bundle still triggers the Vite chunk-size warning. It loads on demand. No external publication or repository push occurred.

## Portfolio preview

Prepared [a static GitHub Pages demo](docs/index.html) with 18 comparable months from warehouse.monthly, a screenshot gallery and an aggregate PDF. Chrome verified all three time ranges, all three metrics and the gallery at 320, 390, 768 and 1,440 pixels. The default GMV matches BRL 5,454,903.48. GitHub publication remains with the repository owner.
