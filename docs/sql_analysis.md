# Historical SQL analysis

The [catalogue](business_questions.md) links 45 queries to management questions, methods and interpretation. The [data model](data_dictionary.md) identifies each grain and the [KPI dictionary](kpi_dictionary.md) specifies eligibility. Results here refer to snapshot `0f978725-b833-452b-b821-5039f55f80c5` of the local Olist dataset.

## Verified baseline

| Measure | Observed result | Population |
| --- | ---: | --- |
| All orders | 99,441 | All statuses, 2016-09-04 through 2018-10-17 |
| Delivered orders | 96,478 | Purchases from 2016-09-15 through 2018-08-29 |
| Delivered merchandise | BRL 13,221,498.11 | 96,478 priced orders |
| Recorded payments | BRL 15,422,461.77 | 96,477 delivered orders with payment rows |
| Freight charges | BRL 2,198,275.64 | Delivered item lines |
| Average order value | BRL 137.04 | Delivered merchandise divided by priced orders |
| Delivered buyers | 93,358 | Distinct customer_unique_id |
| Repeat buyer rate | 3.00% | 2,801 buyers with two or more delivered orders |
| Cancellation rate | 0.63% | 625 canceled out of 99,441 orders |
| On-time delivery | 93.23% | 89,936 on time out of 96,470 eligible deliveries |
| Average review | 4.156 / 5 | 95,832 rated delivered orders, equal weight per order |

The source reports neither business costs nor verified profit. The amount difference across the three BRL totals cannot establish leakage. One delivered order lacks payment records. Preserve that discrepancy instead of filling it with the item price.

## Seasonality and coverage

![Monthly delivered merchandise in thousands of BRL](monthly-gmv.png)

Only 18 of 26 calendar months passed the daily coverage rule, from February 2017 through July 2018. Muted bars indicate months with partial activity. A blank month has no recorded delivered GMV. November 2017 had the highest delivered GMV among comparable months, BRL 987,765.37. Use the weekly peaks and category mix queries to investigate demand before interpreting a single peak as seasonality.

## Customer behavior

![Delivered purchase retention by cohort and month offset](cohort-retention.png)

Each cohort begins in the buyer's first observed delivered month. The chart excludes the acquisition month. White cells lack comparable coverage or follow-up. Only 2,801 of 93,358 delivered buyers returned in this history. Use the 90-day comparison in query 17 to reduce unequal follow-up. A single observed purchase cannot establish churn. The RFM reference date is 2018-08-30.

## Service and review timing

![Late delivery rates for ten states with at least 200 eligible orders](delivery-rates.png)

6,534 of 96,470 deliveries with valid comparisons arrived after the estimated date. Eight additional delivered orders have no usable comparison. Compare route mix and dispatch intervals before assigning operational priorities. Seller-linked delivery times can describe a shared order.

A review can precede the final delivery. Among 96,353 review events with comparable dates, 4,794 answer timestamps preceded delivery. [Notebook 06](../notebooks/06_statistical_analysis.ipynb) checks how the choice of eligible reviews affects the association. A low rating means an order mean at or below two. The date restriction requires every response for that order to have a known answer timestamp at or after delivery.

| Eligible delivered orders with a rating and valid timeline | Observations | Low ratings, on time | Low ratings, late | Late minus on time |
| --- | ---: | ---: | ---: | ---: |
| All qualifying orders | 95,824 | 9.23% | 62.36% | 53.13 pp |
| First delivered purchase per buyer | 92,735 | 9.26% | 62.51% | 53.24 pp |
| Response timing restriction alone | 91,056 | 9.22% | 19.42% | 10.20 pp |
| First purchase and response timing restriction | 88,210 | 9.26% | 19.30% | 10.04 pp |

The primary comparison uses the final row. There were 357 low ratings among 1,850 late orders and 7,994 among 86,360 on-time orders. The estimated difference was 10.04 percentage points (95% Newcombe interval 8.30 to 11.91). The risk ratio was 2.08 (95% log-scale interval 1.89 to 2.29). Pearson chi-square was 213.04 with one degree of freedom, p < 0.001 and Cramér’s V of 0.049.

The large change after applying the timing rule reflects selection of a different sample. Early responses may contain valid feedback about waiting. Keep those responses in overall satisfaction monitoring and analyze them separately when evaluating post-delivery experience. A practical next step is to compare open-order complaints and post-delivery ratings within similar routes. A controlled pilot would be needed to measure the effect of proactive delay notifications. The test assumes independent buyers, does not adjust for region or seller clustering, and cannot establish causation.

## Reproducibility and performance

Run the [setup steps](../README.md) before these checks. An existing Phase 2 installation needs the dependency update and migration once. The migration backfills the latest committed clean snapshot. An empty database populates on its first successful ingestion.

```powershell
.\.venv\Scripts\python.exe scripts\check_warehouse.py
.\.venv\Scripts\python.exe scripts\check_queries.py
.\.venv\Scripts\python.exe scripts\check_notebooks.py
```

The warehouse checker reads the original CSVs independently, verifies their hashes, excludes recorded quarantines, and compares exact counts and currency sums. For ratios, averages and percentages the absolute tolerance is 0.0000000001. The [SQL assertions](../sql/data_quality/warehouse.sql) cover grain, coverage, allocation totals, cohort bounds and snapshot identity. Local outputs are `reports/warehouse_checks.json`, `reports/query_plans.json` and executed notebooks in `reports/`.

The query runner executes EXPLAIN ANALYZE with buffer counts and per-node timing disabled, in a repeatable-read, read-only transaction. All 45 queries produced rows. In one local run the longest measured server execution was query 17 at 380.433 ms. Query 15 took 376.798 ms and query 32 took 375.951 ms. These are single-run observations with existing cache state. They exclude network transfer of result rows and browser rendering. Inspect plans again after loading more data.

The key to the monetary checks is aggregation before joining. Two real orders contain multiple items, payments and reviews simultaneously. The isolated integration fixture includes one order with two of each. Joining the raw children would produce eight rows for that one order. Grouping each child first preserves the item sum, payment sum and one order-level score.
