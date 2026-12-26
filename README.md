
# CommerceIQ

**E-Commerce Decision Intelligence Platform**

Transform Raw Data into Intelligent Business Decisions.

CommerceIQ is a local-first project for examining sales, purchasing patterns and delivery performance using the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The goal is to let a manager trace a change in a KPI to its supporting orders and compare possible actions.

**Local release for Windows** · Eight dashboards, five decision tools, historical replay, pipeline and quality monitoring, reports, settings, data source and methodology. The pipeline validated 1,550,922 records from nine original CSVs covering 99,441 orders purchased between September 4, 2016 and October 17, 2018. The [phase tracker](PROJECT_STATUS.md) records the verification results.

### Preview without installation

Open [docs/index.html](docs/index.html) from a local checkout to explore 18 months of aggregate results, switch dashboard views and read the [sample report](docs/sample-executive.pdf). The browser demo works offline. For GitHub Pages, publish the `/docs` folder from `main`. The full application and its database run separately.

### Start the prepared workspace

Run this in PowerShell from the repository root. On a fresh checkout, follow the Windows setup and database steps below first.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\start-release.ps1
```

Open [CommerceIQ](http://127.0.0.1:8000/). FastAPI serves the built React app and API on a single loopback port. Pass `-Build` after frontend changes. Stop the foreground server with Ctrl+C. The local database persists across restarts. Use one server at a time. Keep the service private to a trusted computer. [Operating limits](docs/limitations.md) explain the security and deployment boundary.

The [dashboard guide](docs/dashboard_guide.md) covers the six-month opening period, filters, scoring and exports. Use **All history** to reproduce the full snapshot totals.

![Executive overview of historical Olist sales](docs/executive-overview.png)

## Explore the analysis

Delivered orders accounted for BRL 13,221,498.11 in merchandise. Across 96,470 eligible deliveries, 93.23% arrived on time. Low ratings were more common for late deliveries. The size of that association changed substantially when responses submitted before delivery were excluded.

![Delivered merchandise by month with partial months muted](docs/monthly-gmv.png)

- [Verified results, charts and statistical limitations](docs/sql_analysis.md)
- [45 business questions and executable PostgreSQL queries](docs/business_questions.md)
- [Warehouse diagram and data dictionary](docs/data_dictionary.md)
- [KPI formulas, attribution and eligibility](docs/kpi_dictionary.md)
- [Seven reproducible notebooks](notebooks)
- [GMV case study and recommendations](docs/business_case_study.md)
- [Historical forecast performance and decision methods](docs/ml_methodology.md)
- [Power BI model, measures and refresh](powerbi/README.md)
- [Example executive PDF for São Paulo](docs/sample-executive.pdf)
- [Demo, interview guide and resume bullets](docs/interview_preparation.md)

![Forecast validation and test view](docs/forecasting.png)

## Technology and business workflow

Python, Pandera and pandas validate inputs. PostgreSQL, Alembic and Psycopg publish a consistent analytical snapshot. FastAPI serves the React workspace, with TanStack Query, Axios, Tailwind, Recharts and Plotly. SciPy, Statsmodels and scikit-learn support analysis. APScheduler advances replay while openpyxl and ReportLab generate local documents.

Use **Root causes** to investigate changes in GMV. Compare volume and basket value and drill into a state or category. **Forecasting** compares five approaches. Choose All history for a 90-day forecast. **Anomalies** and **Insights** prioritize follow-up. In **Simulator**, pin one calculation and change assumptions for a side-by-side comparison. **Replay** has its own clock. **Pipeline** and **Data quality** describe the loaded source. **Reports** provides filtered summaries in CSV, Excel and PDF.

## Run locally on Windows 11

From the project root, use PowerShell. The initial setup has already been run in the original workspace. On a fresh checkout, install Python 3.13 x64 if needed. Windows curl and tar are used to obtain checksum-verified portable Node.js and Git in the ignored `.tools` folder. The execution policy option applies only to that child PowerShell process. Internet access is needed for initial tool and package installation.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\bootstrap-tools.ps1
$env:Path = "$PWD\.tools\node-v24.24.0-win-x64;$PWD\.tools\git\cmd;$env:Path"
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
npm.cmd --prefix frontend ci --no-audit --no-fund
if (-not (Test-Path -LiteralPath .env)) { Copy-Item -LiteralPath .env.example -Destination .env }
```

On a fresh checkout, follow **Validate and load PostgreSQL** below before using analytics. Use the release command above for routine use. For development with hot module replacement and API documentation, use two terminals in the project root. Start the database and API in the first.

```powershell
.\.venv\Scripts\python.exe scripts\local_postgres.py start
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

Start the frontend in the second.

```powershell
$env:Path = "$PWD\.tools\node-v24.24.0-win-x64;$env:Path"
npm.cmd --prefix frontend run dev
```

Open the [workspace](http://127.0.0.1:5173/), [health endpoint](http://127.0.0.1:8000/api/v1/health) or [interactive API documentation](http://127.0.0.1:8000/api/docs). Stop each foreground service with Ctrl+C. Vite uses a fixed port and forwards /api requests to FastAPI. Swagger UI uses CDN assets. The setup screen bundles its own fonts and icons.

### Local dataset

Follow [data/README.md](data/README.md). Extract the previously downloaded ZIP and put the nine original files directly under `data/raw/`. Choose **Check files** on [Data source](http://127.0.0.1:5173/setup) to refresh the list. The app does not upload data or download a dataset. No Kaggle credentials are needed.

### Validate and load PostgreSQL

The original workspace already has a committed snapshot. On a fresh machine run the following PowerShell commands from the project root. Validation writes `reports/dataset_validation_report.json`. Resolve reported blocking errors before loading.

```powershell
.\.venv\Scripts\python.exe scripts\validate_dataset.py
if ($LASTEXITCODE) { throw 'Resolve the dataset validation errors before proceeding' }
.\.venv\Scripts\python.exe scripts\local_postgres.py start
if ($LASTEXITCODE) { throw 'PostgreSQL startup failed' }
.\.venv\Scripts\python.exe -m alembic upgrade head
if ($LASTEXITCODE) { throw 'Database migration failed' }
.\.venv\Scripts\python.exe -m pipelines.orchestrator --mode full
if ($LASTEXITCODE) { throw 'Ingestion failed' }
.\.venv\Scripts\python.exe scripts\check_ingestion.py
if ($LASTEXITCODE) { throw 'Reconciliation failed' }
.\.venv\Scripts\python.exe scripts\check_warehouse.py
if ($LASTEXITCODE) { throw 'Warehouse validation failed' }
.\.venv\Scripts\python.exe scripts\check_dashboards.py
if ($LASTEXITCODE) { throw 'Dashboard validation failed' }
.\.venv\Scripts\python.exe scripts\check_queries.py
if ($LASTEXITCODE) { throw 'SQL validation failed' }
.\.venv\Scripts\python.exe scripts\check_notebooks.py
```

The PostgreSQL helper downloads a pinned, checksum-verified Windows x64 binary from Maven Central on first use. It initializes a loopback-only PostgreSQL 17.12 cluster on port 55432 with a dedicated `commerceiq` database and `ciq_owner` role. Local credentials and the cluster live under ignored `.tools/`. **Keep this directory private and persistent.** The cluster starts on demand without installing a Windows service. After reboot, run the start command again. For your own PostgreSQL database set CIQ_DATABASE_URL and omit the local helper commands.

```powershell
.\.venv\Scripts\python.exe scripts\local_postgres.py status
.\.venv\Scripts\python.exe -m pipelines.orchestrator --mode incremental
.\.venv\Scripts\python.exe scripts\check_ingestion.py
.\.venv\Scripts\python.exe scripts\check_warehouse.py
```

When finished with the local database, stop it with `.\.venv\Scripts\python.exe scripts\local_postgres.py stop`. The incremental mode compares complete source snapshots and processes changed files. Repeating an identical snapshot creates a ledger entry without duplicating rows. See [ETL rules and recovery](docs/etl_methodology.md), the [migration](sql/schema/001_ingestion.sql) and [quality checks](sql/data_quality/phase2.sql).

### Configuration

The API loads optional values from the root `.env` and accepts process environment overrides. Restart it after configuration changes. Keep credentials outside the frontend and Git.

| Variable | Default | Meaning |
| --- | --- | --- |
| CIQ_ENVIRONMENT | local | local, test or production. Production disables Swagger and OpenAPI routes |
| CIQ_RAW_DIR | data/raw | Project-relative folder used by the filename check, validation and ingestion |
| CIQ_DATABASE_URL | unset | Optional server-side PostgreSQL connection URI for an existing dedicated database |
| CIQ_ALLOWED_ORIGINS | Loopback and localhost on port 5173 | JSON array of explicit HTTP(S) origins without trailing slashes |
| CIQ_LOG_LEVEL | INFO | Request log threshold. DEBUG, INFO, WARNING or ERROR |
| CIQ_REPLAY_SECONDS | 10 in launcher | Seconds per scheduled replay batch. Use 0 to disable. The application waits for an explicit start or a previously running session |

This foundation is intended for a trusted local computer. Keep the services bound to loopback. The production setting alone does not provide authentication, TLS or deployment infrastructure.

### Verification

```powershell
$env:Path = "$PWD\.tools\node-v24.24.0-win-x64;$env:Path"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check backend pipelines scripts tests
.\.venv\Scripts\python.exe -m ruff format --check backend pipelines scripts tests
.\.venv\Scripts\python.exe -m pytest -q
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

With the original Olist snapshot installed, run these additional checks. Replay verification uses a rolled-back transaction. BI exports contain row-level data and stay in the ignored reports directory.

```powershell
.\.venv\Scripts\python.exe scripts\check_decisions.py
.\.venv\Scripts\python.exe scripts\check_operations.py
.\.venv\Scripts\python.exe scripts\export_bi.py
```

To check the running release using installed Chrome, install the optional browser driver in an isolated folder.

```powershell
.\.venv\Scripts\python.exe -m pip install --target .tools\browser playwright==1.66.0
$env:PYTHONPATH = "$PWD\.tools\browser"
.\.venv\Scripts\python.exe scripts\check_browser.py
```

For the two-terminal development workflow only, confirm that direct and proxied health agree.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:5173/api/v1/health
(Invoke-RestMethod http://127.0.0.1:5173/api/v1/setup/files).files | Format-Table
```

## Architecture and delivery

```mermaid
flowchart LR
    A[React and TanStack Query] -->|Axios| B[Same origin or Vite development proxy]
    B --> C[FastAPI v1]
    C --> D[Service health]
    C --> E[Expected filename check]
    E -->|Directory entries only| F[Local raw folder]
    F --> G[Validator and source profile]
    G --> H[Transactional pipeline]
    H --> I[(PostgreSQL staging and clean tables)]
    I --> J[Reconciled CSV snapshots and notebooks]
    I --> K[(PostgreSQL warehouse)]
    K --> L[Materialized order metrics]
    L --> M[Business SQL and analytical notebooks]
    C --> N[Analytics API]
    N --> L
    N --> K
    N --> O[Forecasts, diagnostics and reports]
    K --> P[BI views and CSV exports]
    K --> Q[Historical replay sessions]
    R[APScheduler] --> Q
```

See [architecture](docs/architecture.md) for the working interfaces and [development plan](DEVELOPMENT_PLAN.md) for delivery milestones. The source currency is BRL. Merchandise value, payments and freight represent different quantities. The dataset cannot establish profit, inventory levels or realized savings.

### Optional database container

The Windows helper is the tested database path. On a separate installation with Docker Compose, set a private CIQ_POSTGRES_PASSWORD in the ignored .env, run `docker compose up -d postgres`, and configure CIQ_DATABASE_URL for user ciq_owner, database commerceiq, host 127.0.0.1 and port 55433 using the encoded password. Skip the portable database commands. Apply migrations, load and verify the snapshot as above. Stop the container with `docker compose stop`. This optional path uses its own persistent volume.

Future work includes multi-user access controls for shared environments, a native Power BI model verified in Desktop and repeated forecast evaluation with new observation periods.
