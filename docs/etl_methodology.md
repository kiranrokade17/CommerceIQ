# Olist data engineering

The pipeline consumes a complete local snapshot of the nine original CSVs. The setup screen lists filenames. Only the command-line pipeline can load records. Run from the repository root using the [Windows instructions](../README.md).

## Admission criteria

The validator streams UTF-8 CSV with optional BOM, preserves quoted line breaks and checks exact filenames, field names and record widths. It computes SHA-256 hashes, sizes, logical record counts, per-field missing percentages and type failures. Duplicate excess counts occurrences beyond the first. Full-row comparisons use a 160-bit BLAKE2 digest of the ordered source fields. Memory grows with distinct records and keys. No table of raw comments is retained in the profiler.

The [source contracts](../pipelines/extract.py) describe expected IDs, timestamps, money, numbers, ZIPs, states and text. The report includes distinct and missing key counts and non-null lookup coverage. Missing files, unreadable records, schema or type mismatches, empty sources, missing required values, duplicate selected keys, broken mandatory relationships and changes during profiling block ingestion. Review the reported source issue before rerunning. Optional gaps stay measurable.

## Data model

| Relation in clean | Grain and cleaning |
| --- | --- |
| categories | Portuguese category, with its English translation |
| products | Product ID. Fix the two source length misspellings. Keep optional measurements and categories null when missing |
| geolocation | Zero-padded five-character ZIP prefix. Remove repeated exact observations before calculating median latitude and longitude. Retain observation, city and state counts |
| customers | Customer ID. Preserve customer_unique_id for cross-order analysis |
| sellers | Seller ID with source location |
| orders | Order ID. Use source timestamps without inventing timezone information or completing missing events |
| items | Order and item sequence. Each row is an item. The sequence does not measure quantity |
| payments | Order and payment sequence. Keep zero monetary values. Convert zero installments to unknown, preserving the raw value in staging |
| reviews | Review ID and order ID together. Both fields can repeat independently. Keep ratings even if text is missing |

The control schema stores the validated profile and run state, per-source metadata and rejection reasons. Staging retains the original text values with the run ID and one-based logical record number. Clean tables enforce primary keys and mandatory foreign keys. Geolocation and translations are optional lookups. Preserve order and customer rows if a lookup is missing. ZIP-based coordinates are approximate. Use recorded states for state-level comparisons.

The typed stage quarantines an invalid coordinate, subsequent identical geolocation observation, nonpositive item price or sequence, negative freight or payment, negative installments, negative physical measurement or photo count, and out-of-range review score. Each rejected row has its first applicable reason. A rejected parent that would orphan a retained child causes a database rollback. Keep source observations for outlier review. No automatic clipping or value imputation is performed.

## Derived fields

- `clean.product_details` left joins translations. Missing and untranslated categories remain distinct.
- `clean.customer_frequency` groups by customer_unique_id. It reports all-status orders and delivered orders separately.
- `clean.delivery_features` retains one row per order. Duration is elapsed seconds from purchase to delivery divided by 86,400. It requires delivered status and a delivery timestamp at or after purchase. Signed delay is actual delivery date minus estimated delivery date in calendar days. It also requires an estimate at or after purchase. Early is negative and same-day is zero.
- Preserve BRL item price, freight and payment amounts in separate exact-decimal columns. Reconciliation compares each raw sum with its own database and CSV sum. These are integrity checks across all statuses. Business KPI eligibility will be defined in Phase 3.

## Run lifecycle

1. Profile every file and write `reports/dataset_validation_report.json`. A failed admission creates no database writes.
2. Acquire a PostgreSQL advisory lock for ingestion. Start a ledger entry. Compare file hashes with the last committed version for each source.
3. A changed full run processes all sources. An incremental run processes changed files from the complete snapshot, with inserts and updates by key. Unchanged snapshots skip both modes. Missing previously committed keys stop the transaction for review. There is no implicit delete or standalone delta-file mode.
4. Stream records through PostgreSQL COPY. Verify staged counts and source hashes. Transform and upsert inside one transaction. Refresh planner statistics before dependent queries. Reconcile counts with Pandera and NumPy. Geolocation output represents accepted observations through the sum of its observation counts.
5. Write a complete set of clean CSVs under `data/processed/<run_id>/` and rejected records for each changed source under `data/rejected/<run_id>/`. Check hashes again. Changed runs publish the [warehouse](data_dictionary.md) in the same transaction by calling warehouse.refresh_snapshot. Even when only one source changes, the refresh reads all clean tables to propagate cross-table changes. If an exception occurs, roll back database changes and retain the failed run entry.
6. After commit, publish `SUCCESS.json` in the processed folder and a run report in `reports/`. Only consume snapshots with this marker and a matching succeeded ledger entry. The filesystem and database cannot commit atomically. A crash can leave partial files or an unmarked committed snapshot. Preserve it for review and check the ledger before recovery. An unchanged rerun does not regenerate missing files.

## Independent checks

`scripts/check_ingestion.py` opens a read-only repeatable-read transaction, verifies input hashes, source counts, staged rows, rejection files, output sizes, monetary sums and feature grain. The two notebooks recompute profile assertions, cross-order identity counts and valid delivery intervals. Open only local, trusted data. The CSVs preserve source text for machine processing and should be imported as text when viewed with spreadsheet software.

The integration test creates an isolated PostgreSQL cluster under a temporary directory. It exercises an invalid price, geolocation duplicates, a changed review, an unchanged snapshot, rollback and retry, and refusal of disappearing keys. Tests never substitute fixture records into local business results.
