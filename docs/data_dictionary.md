# Warehouse data dictionary

The [source guide](../data/README.md) maps the nine original CSVs. The [ETL specification](etl_methodology.md) covers staging and cleaning. PostgreSQL schema `warehouse` is a set of connected stars. Order ID is the common link between child facts. Category and geography are shared lookups. See the [DDL](../sql/schema/002_warehouse.sql) and [refresh SQL](../sql/transformations/002_refresh.sql) for exact types and lineage.

```mermaid
erDiagram
    dim_date ||--o{ fact_orders : purchase_date
    dim_geography o|--o{ dim_customers : zip_prefix
    dim_geography o|--o{ dim_sellers : zip_prefix
    dim_customers ||--o{ fact_orders : customer_id
    fact_orders ||--o{ fact_order_items : order_id
    dim_product_category ||--o{ dim_products : category_key
    dim_products ||--o{ fact_order_items : product_id
    dim_sellers ||--o{ fact_order_items : seller_id
    fact_orders ||--o{ fact_payments : order_id
    fact_orders ||--o{ fact_reviews : order_id
    fact_orders ||--|| fact_delivery : order_id
```

## Dimensions

| Table | Key and grain | Fields and lineage |
| --- | --- | --- |
| dim_date | calendar_date, one day from first through last purchase | Calendar month, quarter and Monday week starts, ISO weekday 1–7 and weekend flag. Date joins use purchase date |
| dim_geography | zip_prefix, one five-character prefix | Union of known and referenced ZIPs. Median latitude and longitude, unique observation count and distinct state and city counts. Unmapped prefixes have zero observations and null coordinates |
| dim_customers | customer_id, one order-specific customer record | Stable customer_unique_id for repeat behavior, ZIP, city, and recorded customer state from clean.customers |
| dim_sellers | seller_id, one seller | Recorded ZIP, city and state from clean.sellers |
| dim_product_category | category_key, one source category or the missing member | Prefix pt: plus source name for present keys. Portuguese and English names plus translated, untranslated or missing status |
| dim_products | product_id, one product | Category reference, weight in grams, length, height and width in centimeters, and photo count. Optional attributes remain nullable |

## Facts

| Table | Key and grain | Fields and lineage |
| --- | --- | --- |
| fact_orders | order_id, one order regardless of status | customer_id, purchase_date, purchased_at and current status from clean.orders |
| fact_order_items | order_id + item_sequence, one line | product_id, seller_id, shipping_limit, price and freight in BRL from clean.items. Sequence is order_item_id |
| fact_payments | order_id + sequence_no, one tender event | Payment method, nullable installments and amount in BRL from clean.payments |
| fact_reviews | order_id + review_id, one distinct order review | Score 1–5, creation and answer timestamps, has_comment from message presence. Free text remains outside this analytical layer |
| fact_delivery | order_id, one timeline including missing events | Approval, carrier, delivery and estimated timestamps from clean.orders. Duration and signed delay come from clean.delivery_features |

## Serving relations

| Relation | Row grain and purpose |
| --- | --- |
| order_metrics | Materialized one-row-per-order aggregate. Separately groups item, payment and review facts. Missing child counts become zero, amounts and ratings stay null. Includes identity, state, timeline and processing hours |
| delivered | Subset with status delivered |
| overview | Single row with eleven measures and four coverage counts. See [definitions](kpi_dictionary.md) |
| monthly | One calendar month with active days, comparability, counts, GMV, payments and AOV. Retains months with no sales |
| customer_value | One delivered buyer with first and last purchase, cohort, recency, frequency, spend percentile and descriptive segment |
| cohorts | Acquisition month × observed calendar month. Includes member count, active buyers, age and conditional retention |
| item_details | One line with category, physical attributes and order context. Never sum copied order measures at this grain |
| seller_orders, category_orders | One linked order per seller or category. Merchandise and freight are the entity’s own items. Rating and service outcomes describe the full order |
| refresh_history | One row per published ingestion, referencing control.runs.run_id, with refresh timestamp and order count |

There is no source inventory, cost ledger, verified profit or carrier expense. The customer location applies to the recorded order and should not be treated as a permanent address.

## Operational projections

Migration 003 adds the following objects without changing historical fact grain.

| Object | Grain and use |
| --- | --- |
| replay.sessions | One session per simulation with a snapshot, state, ordered cursor and next eligible scheduler time |
| replay.purchases | One released order per session. Composite key prevents duplicates |
| replay.events | One event per committed action or batch, including row count, cutoff and optional alert |
| replay.visible | One order of the current snapshot and session with timestamp-gated fulfillment milestones |
| replay.items, replay.payments, replay.reviews | Released child records at their respective warehouse grain. See [visibility assumptions](architecture.md) |
| bi.calendar, bi.orders, bi.buyers, bi.items, bi.payments, bi.sellers | Reporting views for each day, order, delivered buyer, item, tender and seller. See [Power BI](../powerbi/README.md) |
