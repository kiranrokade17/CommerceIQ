# KPI dictionary

These definitions describe the historical warehouse. The [SQL catalogue](business_questions.md) links each question to its exact query. Amounts are Brazilian reais (BRL), stored to the cent. Use unrounded values in ratios, round only for display and return null when a denominator is zero. A percentage point (pp) is the arithmetic difference between two percentages.

## Eligibility and attribution

- Attribute every record to the order purchase date in the original timestamp convention. “All” includes every order status. “Delivered” requires order_status = delivered even for historical months. These are final outcomes by purchase date, unsuitable for replay without availability adjustments.
- A buyer is a distinct customer_unique_id. The order-specific customer_id links the order to the customer dimension. Missing child rows leave the order in the base. A missing aggregate is unknown. Zero is a recorded value.
- Aggregate items, payments and reviews separately at order grain before joining. Each delivered order has at most one vote in the overall average rating. The review distribution uses events and has a separate denominator.
- The overview covers the complete snapshot. For a future filter, apply eligibility to the selected population and recalculate ratios and distinct buyers. Use a matching order set for tender filters. For an item selection, attribute only matching item lines to GMV and freight and explicitly label any whole-order measure. Never apportion payments across categories or sellers without an allocation rule.

## Executive measures

All except the buyer metrics use `warehouse.order_metrics`. Its columns come from the facts listed in the [data dictionary](data_dictionary.md). The SQL contract is [warehouse.overview](../sql/views/002_metrics.sql).

| Metric | Definition and formula | Eligible records and limitations |
| --- | --- | --- |
| Orders | Count order IDs | All. Includes canceled orders and orders without items |
| Delivered orders | Count delivered order IDs | Delivered status alone. Timing can be missing |
| GMV | Sum item prices, excluding freight | Delivered item lines. Does not estimate revenue or profit |
| Payment value | Sum payment_value across recorded payment sequences | Delivered orders with payments. Can include freight and split tenders. Missing payments are not inferred |
| Freight charges | Sum freight_value across lines | Delivered items. Charges cannot establish internal costs |
| Average order value | GMV / priced_orders | Delivered orders with at least one priced item. Freight excluded |
| Unique customers | Count rows in customer_value | Distinct buyers with a delivered order. Different IDs need not imply different people |
| Repeat purchase rate | 100 × buyers with at least two delivered orders / unique customers | customer_value.frequency in the observation window. Unseen history can lower the estimate |
| Cancellation rate | 100 × count of status canceled / all orders | Unavailable, shipped and other non-delivered statuses stay outside the numerator |
| On-time rate | 100 × count of signed_delay_days ≤ 0 / timed_orders | Delivered with valid elapsed time and estimate. Same-day delivery is on time |
| Average review score | Mean of order-level means of review scores | Rated delivered orders. Equal weight per order, scale 1–5. Unrated orders excluded |

Coverage counts are delivered orders with non-null merchandise (priced_orders), paid amount (paid_orders), signed delay (timed_orders) or order rating (rated_orders). These four counts and the eleven measures above are independently recomputed from checked CSVs by [check_warehouse.py](../scripts/check_warehouse.py).

## Sales, product and payment diagnostics

| Measure | Formula and data source | Scope and caveats |
| --- | --- | --- |
| Status mix | 100 × status count / all orders in order_metrics | All statuses. Describes the final snapshot |
| Monthly coverage | Days with a delivered purchase / calendar days, from dim_date and monthly | A month is comparable only at 100%. Genuine quiet days can fail this conservative rule |
| Monthly or annual growth | 100 × (GMV / GMV at lag 1 or 12 − 1) from monthly | Both months must qualify. The dense calendar preserves gaps |
| Daily and weekly trends | Sum delivered merchandise and count orders by purchase day or Monday-start week | Weekly peaks require all seven active dates. Weekday means average daily values within comparable months |
| Running and rolling GMV | Running sum of observed daily totals. Trailing mean uses today and previous six days | Daily missing amounts never become implied zero sales. Require seven populated days for the mean |
| Item units, basket size | Number of item lines per product or order from fact_order_items | Delivered. order_item_id is a sequence, not a multiplier. Low demand does not establish a stock shortage |
| Contribution | 100 × allocated merchandise / delivered GMV | Line prices grouped by product, category or seller. Order counts across these groups overlap |
| ABC classification | Order products by descending delivered GMV then product ID. Band by prior cumulative share, A below 80%, B below 95%, C otherwise | Only products with delivered items. Crossing item belongs to the earlier band |
| Price distribution | Discrete 25th, 50th and 75th percentiles of delivered line price | At least 100 items per category. Mix affects spread |
| Freight burden | 100 × summed line freight / summed line price | Delivered merchandise, allocated at item grain. Category ranking requires 100 linked orders |
| Payment method mix | Method transaction count, distinct linked orders and 100 × method paid / total recorded paid from fact_payments | Delivered. An order may use multiple methods. Tender sets count it once |
| Installment amounts | Count, sum and mean transaction amount grouped by reported installment count | Delivered credit cards. Zero installments become unknown |
| Payment alignment | Recorded paid − merchandise − freight, per delivered order | Missing inputs remain separate. Differences do not represent verified losses |

## Customer measures

| Measure | Formula and source | Interpretation |
| --- | --- | --- |
| Recency | Day after latest delivered purchase minus buyer’s last delivered date | Historical calendar days, minimum one. Same reference for all buyers |
| Frequency and monetary value | Number of delivered orders and sum of their merchandise by identity | From customer_value. Lifetime here means the observed history only |
| Spend concentration | Share of GMV in each equally sized buyer count bucket ordered by spend then identity | NTILE can split ties. Segment contribution is the sum of each member’s monetary value |
| Purchase gaps | Next purchase date minus current date within buyer, ordered by timestamp then order ID | Median and p90 over observed consecutive pairs. Same-day pairs have gap zero |
| Active and new buyers | Distinct delivered buyers in month and subset in first observed month | Returning active buyers = active minus new. Each buyer counts once per month |
| Cohort retention | 100 × distinct cohort buyers active at month offset / buyers in original month | Delivered purchases. Both months must be comparable. A missing eligible return gives zero. No inference after the observation window |
| 90-day repeat | 100 × buyers with second purchase no later than first date + 90 days / eligible first-observed buyers | All months touched by the follow-up must pass coverage. Early buyers may be the only eligible members of the last cohort |
| Regional repeat | Repeat rate assigned to the state of the latest delivered order | Last purchase state is a proxy, not proof of residence |

The exploratory RFM rules use the first match in this table. Spend percentile is ascending PERCENT_RANK, with equal monetary values sharing a rank. Thresholds are transparent assumptions and have no measured predictive accuracy.

| Segment | Conditions |
| --- | --- |
| Champions | Recency ≤ 90, frequency ≥ 3 and spend percentile ≥ 0.80 |
| Loyal | Recency ≤ 180 and frequency ≥ 2 |
| New | Recency ≤ 30 |
| Potential loyalists | Recency ≤ 90 |
| At risk | Recency ≤ 180 or frequency ≥ 2 |
| Hibernating | Remaining buyers |

## Operations and satisfaction

| Measure | Formula and source | Scope and caveats |
| --- | --- | --- |
| Duration | (Delivered timestamp − purchase timestamp) / 86,400 seconds per day | Delivered with both timestamps in order. Report mean, median or p90 across valid rows |
| Delay | Actual delivery date minus estimated date in calendar days | Valid duration and estimate at or after purchase. Early values are negative |
| Late rate and mean lateness | 100 × positive delays / timed orders. Mean positive signed delay | The mean excludes on-time and early deliveries. Unknown timelines stay out of both |
| Approval and dispatch times | Hours from purchase to approval and approval to carrier handoff | Delivered with valid promise comparison. Each interval must have ordered timestamps, and dispatch also requires valid approval |
| Service by seller, category or lane | Repeat on-time rate, duration and order rating calculations within seller_orders or category_orders | One link per order per entity. Multi-seller orders share outcomes. Seller service requires 50 timed links, routes 100 durations |
| Linked cancellation rate | Canceled links / all links × 100 | At least 100 seller or category order links. Orders without linked items cannot contribute |
| Geographic coverage | Distinct customer states per seller, or delivered order counts by ZIP match availability | Coordinates are observed medians. Routes use seller and customer states rather than actual transport paths |
| Review coverage | 100 × rated delivered orders / delivered orders | Submission is voluntary. Coverage can vary by month |
| Low-rating rate | 100 × rated orders with order mean ≤ 2 / rated orders | Delivered, with usable promise timing when comparing delays. Category comparison requires 100 rated links |
| Score distribution and comments | Review events by score / events × 100. Nonempty messages / score events × 100 | Delivered events. A title alone is not counted as a message |
| Review timing | Counts with creation date before delivery date or answer timestamp before delivery timestamp | Delivered reviews with comparable dates. Record creation may precede a customer response |
| Low-rating gap and ratio | Late low-rating share minus on-time share in pp, and late share divided by on-time share | Notebook 06 uses one first delivered purchase per buyer with all responses at or after delivery. Conditional association only |

Counts and thresholds for each ranking are specified in [the SQL files](../sql/business_queries). Group shares use their own denominators. A score attached to an order cannot identify which item, seller or delivery step caused dissatisfaction.
