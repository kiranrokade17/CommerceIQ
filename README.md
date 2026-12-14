# CommerceIQ

**E-Commerce Decision Intelligence Platform**

Transform Raw Data into Intelligent Business Decisions.

CommerceIQ is a local-first project for examining sales, purchasing patterns and delivery performance using the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The goal is to let a manager trace a change in a KPI to its supporting orders and compare possible actions.

**Phase 1 is complete.** The current workspace reports API availability and checks for nine source filenames on disk. A green checklist means the names are present. File contents, historical coverage and business metrics have yet to be validated. The [phase tracker](PROJECT_STATUS.md) records verification results and remaining work.

![CommerceIQ local setup workspace showing nine detected filenames](docs/dataset-setup.png)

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

Use two terminals in the project root. Start the API in the first.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

Start the frontend in the second.

```powershell
$env:Path = "$PWD\.tools\node-v24.24.0-win-x64;$env:Path"
npm.cmd --prefix frontend run dev
```

Open the [workspace](http://127.0.0.1:5173/), [health endpoint](http://127.0.0.1:8000/api/v1/health) or [interactive API documentation](http://127.0.0.1:8000/api/docs). Stop each foreground service with Ctrl+C. Vite uses a fixed port and forwards /api requests to FastAPI. Swagger UI uses CDN assets. The setup screen bundles its own fonts and icons.

### Local dataset

Follow [data/README.md](data/README.md). Extract the previously downloaded ZIP and put the nine original files directly under `data/raw/`. Choose **Check files** to refresh the list. The app does not upload data or download a dataset. No Kaggle credentials are needed.

Phase 2 requires file confirmation and explicit approval before validation or ingestion. A validation report will precede any database load. PostgreSQL and Docker are unnecessary to run Phase 1.

### Configuration

The API loads optional values from the root `.env` and accepts process environment overrides. Restart it after configuration changes. Keep credentials outside the frontend and Git.

| Variable | Default | Meaning |
| --- | --- | --- |
| CIQ_ENVIRONMENT | local | local, test or production. Production disables Swagger and OpenAPI routes |
| CIQ_RAW_DIR | data/raw | Project-relative folder for the filename check |
| CIQ_ALLOWED_ORIGINS | Loopback and localhost on port 5173 | JSON array of explicit HTTP(S) origins without trailing slashes |
| CIQ_LOG_LEVEL | INFO | Request log threshold. DEBUG, INFO, WARNING or ERROR |

This foundation is intended for a trusted local computer. Keep the services bound to loopback. The production setting alone does not provide authentication, TLS or deployment infrastructure.

### Verification

```powershell
$env:Path = "$PWD\.tools\node-v24.24.0-win-x64;$env:Path"
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m ruff check backend
.\.venv\Scripts\python.exe -m ruff format --check backend
.\.venv\Scripts\python.exe -m pytest backend -q
npm.cmd --prefix frontend run lint
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

While both servers are running, confirm that direct and proxied health agree.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:5173/api/v1/health
(Invoke-RestMethod http://127.0.0.1:5173/api/v1/setup/files).files | Format-Table
```

## Architecture and delivery

```mermaid
flowchart LR
    A[React and TanStack Query] -->|Axios| B[Vite proxy]
    B --> C[FastAPI v1]
    C --> D[Service health]
    C --> E[Expected filename check]
    E -->|Directory entries only| F[Local raw folder]
```

See [architecture](docs/architecture.md) for the working interfaces and [development plan](DEVELOPMENT_PLAN.md) for the target ETL, star schema, analytical APIs, forecasting, automation and Power BI milestones. The source currency will be BRL. Merchandise value, payments and freight represent different quantities. The dataset cannot establish profit, inventory levels or realized savings. Findings and portfolio claims will require reproducible evidence.
