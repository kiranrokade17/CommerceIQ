# CommerceIQ development tracker

Updated 2026-12-15. The [development plan](DEVELOPMENT_PLAN.md) defines phase boundaries and checks. Record evidence and unresolved issues here after every phase.

| Phase | Status | Completion evidence or remaining work |
| --- | --- | --- |
| 1. Foundation | Complete | Repository, architecture, isolated dependencies, API, setup screen and startup checks verified |
| 2. Data engineering | Awaiting approval | File confirmation, validation, profiling, PostgreSQL, cleaning and ETL |
| 3. Warehouse and SQL | Pending | Star schema, analytical views, 40+ queries, notebooks and KPI reconciliation |
| 4. Core application | Pending | Analytical APIs, filters, dashboards and business modules |
| 5. Advanced analytics | Pending | Segmentation, diagnosis, forecasting, anomalies, scenarios and insights |
| 6. Automation and BI | Pending | Replay, monitoring, quality, Power BI and reports |
| 7. Quality and portfolio | Pending | End-to-end test evidence, measurements, case study and release |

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

### Next decision

**Waiting for the user to confirm the nine CSVs are ready and approve Phase 2.** No CSV contents have been inspected, validated or ingested. PostgreSQL is pending. No analytical or forecasting results exist.

After approval, start with scripts/validate_dataset.py and write reports/dataset_validation_report.json using measured source properties. Stop before loading if any blocking issue is found.
