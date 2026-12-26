# Demo and interview guide

## Three-minute walkthrough

1. **0:00–0:35** Open the executive overview. Show the six complete months and explain how excluding sparse coverage protects comparisons. Switch to All history and reconcile 99,441 orders. Restore six months.
2. **0:35–1:10** Open Root causes. Follow Health and Beauty through the waterfall. Show how order count and AOV explain the same total from a different perspective. Clear the filter.
3. **1:10–1:45** Open Customers and explain a blank heatmap cell. Open Forecasting, select All history and change the horizon. Compare holdout error against validation results.
4. **1:45–2:20** Pin a baseline in Simulator and change volume. Explain why changing late delivery alone leaves GMV unchanged. Show the timeline in Replay and distinguish it from live commerce.
5. **2:20–3:00** Open Data quality and explain the geolocation exclusions. Download the executive PDF from Reports and show the snapshot, applied filters and denominator.

## Technical discussion

**How did you prevent overstated GMV?** Aggregate items, payments and ratings to order grain before joining. Use a payment existence filter and sum only qualifying lines when selecting a category. An isolated fixture with two children in each relation detects multiplication.

**Why PostgreSQL?** A changed snapshot updates facts and materialized order measures together. Read-only requests get consistent snapshots. This trades brief refresh blocking for atomic publication. Compare the query plans in reports/query_plans.json after running the checker.

**What broke during development?** The initial driver row count needed an explicit staging count. A slow export needed updated planner statistics. Dashboard reconciliation caught non-delivered prices in exports. The production browser test caught an inline theme script blocked by the content policy.

**How did you test prediction and inference?** Expanding chronological validation selects a model before final holdout testing. A separate review analysis repeats estimates after excluding pre-delivery responses. Selection effects remain plausible.

**How does replay recover?** A transaction saves the ordered timestamp and order ID cursor, purchases and event together. Retrying a failed transaction starts from the committed position. A new session archives the old run. The warehouse stays independent.

## Resume bullets

- Built a PostgreSQL and Python analytics pipeline for nine Olist CSVs with 1,550,922 input records and independently reconciled 15 overview measures.
- Implemented 45 analytical SQL queries and a React/FastAPI application with 20 workspace pages, filtered drill-downs and CSV, Excel and PDF reports.
- Evaluated five daily forecast methods across three horizons and two targets, with a separate test window and explicit error reporting.
- Verified transactional replay of 99,441 distinct historical orders with timestamp-gated outcomes and rollback recovery.
