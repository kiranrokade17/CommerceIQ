# CommerceIQ dashboard guide

Start the [local release](../README.md). Open [Overview](http://127.0.0.1:8000/). The app uses the last committed historical Olist snapshot. The Data source checklist only checks filenames. See [decision methods](ml_methodology.md) and [operations](architecture.md) for forecasting, replay and reports.

## First exploration

1. The initial view covers February 1 through July 31, 2018. It includes 40,210 orders, 39,363 deliveries and BRL 5,454,903.48 of delivered merchandise. The six preceding months form the comparison period. Open the date picker and choose **All history** for all 99,441 orders.
2. Select São Paulo on the map. Open **Filters**, choose Health Beauty and Credit Card, and apply. With the initial dates the result is 1,422 orders and BRL 178,362.76 in GMV. Click a row for its details. Clear filters to return to the selected period.
3. The toolbar exports the report's primary table. For a table-specific export, submit a search, sort by a heading and use **CSV** in that table. It includes all matching pages. Order exports leave delivered-only measures blank for other statuses. The server caps downloads at 100,000 rows and approximately 32 million characters.
4. Use Ctrl+K to search pages or definitions. Filters travel in the URL. The theme, seller weights and page size are browser preferences. [Mobile preview](executive-mobile.png) and [dark preview](executive-dark.png) show the same data.

## Scope and comparisons

- Purchase dates include both endpoints. Status is the final recorded status. Distinct buyers and merchandise use delivered orders. Category, seller and product constraints must match the same item. Only matching items contribute to GMV, units and freight. Payment method selects orders using that method and retains all their tenders. Payments and review means apply to the entire order. Avoid adding order counts or payments across overlapping groups.
- The browser starts with up to six consecutive complete months. Completeness requires at least one delivered purchase on every calendar day across the warehouse. Full-month selections compare with the same number of preceding calendar months. Other ranges compare with the preceding equal number of days. Missing coverage suppresses comparisons. Rates use percentage-point changes. Missing denominators produce blanks.
- Select daily, weekly or monthly intervals on a trend. Weekly intervals begin on Monday. When at least two full intervals are available, partial intervals are initially hidden from charts. Totals and the trend table retain selected days. Trailing GMV averages require 7 complete days, 4 complete weeks or 3 complete months. Monthly year-over-year growth needs both periods inside the selection. Calendar-month averages use complete months with matching sales. The short history limits seasonal interpretation.
- Customer segments use the day after the latest matching delivered purchase as the RFM reference. Frequency counts orders. Monetary value sums matching GMV. Cohorts begin at each buyer's first qualifying purchase within the selection. Blank cells indicate unavailable observations. A zero indicates no returns observed in an eligible month. Longer histories can change these labels. Absence of purchases cannot establish churn.
- Product ABC ranks delivered GMV descending. A product starting below 80% cumulative contribution is A, below 95% is B and the remainder is C. Volume analysis uses single-item deliveries with valid dimensions. Inventory and profit are unavailable.
- Sellers need 50 linked orders, 30 valid delivery comparisons and 20 rated deliveries. The default score out of 100 is `0.4 × on-time % + 0.4 × (mean rating − 1) × 25 + 0.2 × (100 − cancellation %)`. Settings accepts whole-number weights totaling 100. Shared orders contribute service outcomes to each linked seller. Delivery timing and reviews cannot isolate seller responsibility. Reviews may precede delivery.
- The state map uses [IBGE simplified Brazilian federation unit boundaries](https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR?formato=application/vnd.geo+json&intrarregiao=UF&qualidade=minima) stored locally in frontend/src/assets/brazil.json. All commerce measures come from Olist.

## API reference

Use GET under `/api/v1`. The [local API documentation](http://127.0.0.1:8000/api/docs) describes validation. With no parameters, reports cover all history at monthly intervals. The UI supplies its own date range and defaults to weekly charts.

| Page | Report endpoint | Primary export |
| --- | --- | --- |
| Overview | /overview | orders |
| Sales | /sales/trends | orders |
| Customers | /customers/segments | customers |
| Products | /products/performance | products |
| Sellers | /sellers/performance | sellers |
| Delivery | /delivery/performance | orders |
| Geography | /geography/performance | states |
| Satisfaction | /reviews/analysis | reviews |

Use `/filters` for dates and available values, `/sellers/options?q=` for up to 50 seller matches, `/customers/cohorts` for retention and `/sales/categories` for categories. Shared parameters include start, end, category, state, seller, product, status, payment, grain, service_weight, rating_weight and completion_weight. The `/tables/{name}` endpoints include all primary exports plus categories. They accept search, sort, direction, page, size (1–100) and format (json or csv).

From PowerShell at the project root, verify the loaded reference dataset and inspect a filtered API response.

```powershell
.\.venv\Scripts\python.exe scripts\check_dashboards.py
(Invoke-RestMethod 'http://127.0.0.1:8000/api/v1/overview?start=2018-02-01&end=2018-07-31&state=SP&category=pt%3Abeleza_saude&payment=credit_card').summary
```

The checker compares the unfiltered API to the [independently verified warehouse](kpi_dictionary.md), then reconciles filtered sales, freight and payments with clean SQL tables. Local evidence and request timings are in `reports/dashboard_checks.json`. Keep this unauthenticated development service on loopback.
