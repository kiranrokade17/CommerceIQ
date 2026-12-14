# Local Olist source files

Data provider: Olist. Source attribution: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).

Use the existing download. If needed, extract the ZIP outside the repository, then copy the nine original CSVs directly into `data/raw/`. Keep the original names and contents. Avoid a nested extraction directory. The setup view checks names only and ignores other entries. A matching filename alone gives no assurance about encoding, completeness or validity.

Open the target folder from the project root in PowerShell.

```powershell
Resolve-Path -LiteralPath .\data\raw
Invoke-Item -LiteralPath .\data\raw
```

| File | Intended subject |
| --- | --- |
| olist_customers_dataset.csv | Order customers and cross-order identifiers |
| olist_orders_dataset.csv | Order lifecycle |
| olist_order_items_dataset.csv | Items, sellers, merchandise prices and freight |
| olist_order_payments_dataset.csv | Payment transactions |
| olist_order_reviews_dataset.csv | Review events |
| olist_products_dataset.csv | Product attributes |
| olist_sellers_dataset.csv | Seller attributes |
| olist_geolocation_dataset.csv | ZIP prefix observations |
| product_category_name_translation.csv | Product category translations |

## Storage policy

- Treat `raw/` as immutable input. The Phase 1 service lists expected filenames without opening the CSVs.
- Reserve `processed/` for derived outputs, `rejected/` for quarantined records and reasons, and `incoming/` for later incremental workflows.
- Keep row-level inputs, outputs, model artifacts, local reports and credentials out of Git. Review aggregate outputs before any publication.
- Validation and profiling require Phase 2 approval. Resolve blocking issues before ingestion. Keep test fixtures in isolated temporary directories.
