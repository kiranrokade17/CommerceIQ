# CommerceIQ in Power BI Desktop

Use Import mode on the same trusted Windows computer. No native PBIX is distributed. The SQL views and CSV reconciliation are executable here. Verify the DAX in Desktop before publishing.

## Load a consistent snapshot

1. From the repository root run `.\.venv\Scripts\python.exe scripts\export_bi.py`. It reads a repeatable-read transaction and prints the directory. Select only a directory with SUCCESS.json. Keep the files private.
2. In Desktop choose Get data → Text/CSV, UTF-8, comma, first row headers, Transform data. Import calendar, orders, items, payments, buyers and sellers with the table names shown. Delete automatic type detection before assigning types. Set ID columns, zip prefixes, category codes and state to Text, purchases and calendar dates to Date, timestamps to Date/Time, counts to Whole Number, money to Fixed Decimal and rates, duration and ratings to Decimal Number. Use English (United States) locale for decimal points. Keep blanks.
3. Alternatively use Get data → PostgreSQL, server `127.0.0.1:55432`, database `commerceiq`, Import and the six views in schema bi. Supply local connection credentials only through the Windows credential dialog. Use a read-only reporting role with SELECT on these views when available. Avoid refreshing during an import.
4. Mark calendar as the date table using calendar_date. Add columns `Year = YEAR('calendar'[calendar_date])`, `Month = FORMAT('calendar'[calendar_date], "yyyy-MM")`. For full-year time intelligence extend the calendar in Power Query to complete years, keep missing business periods blank and flag months without a complete daily sales series.
5. Create single-direction one-to-many links calendar[calendar_date] → orders[purchase_date], buyers[buyer_id] → orders[customer_unique_id], orders[order_id] → items[order_id] and payments[order_id], sellers[seller_id] → items[seller_id]. Keep the order ID unique. Avoid merging child tables. Buyers contains only delivered identities and records full-history RFM. Preserve the blank member for unmatched orders. Use the customer page for period-relative segments.
6. Create measures from [measures.dax](measures.dax) individually. Format amounts in BRL, fractions as percentages and rating with two decimals. Order measures respond to date, buyer and state. Category and seller slicers filter item GMV and linked service measures. Keep payment method on a separate payment visual. Selecting one method shows that tender's amount. The app's payment filter selects whole matching transactions.

## Page layouts

| Page | Main visuals | Drill and tooltip |
| --- | --- | --- |
| Executive Overview | GMV, AOV, delivered, buyers, on-time cards and monthly line | Drill month to purchase date. Show sample size and payment coverage |
| Sales Performance | Category bars, state matrix, freight and tender columns | Drill category to product and order ID. Show item share |
| Customer Intelligence | Full-history segment bars and period repeat card | Drill buyer to purchases. Show recency and frequency |
| Seller and Logistics Performance | Seller matrix with linked orders, on-time and score, state map | Drill seller to linked orders. Show timed and rated counts |
| Business Insights | GMV variance by month, cancellation and rating cards, hypothetical demand line | Drill to month and compare basket sizes. Show active filter context |

Synchronize date and state slicers. Apply status only where the denominator should change. Use conditional formatting for lower service rates and missing sample eligibility. Add a numeric what-if parameter named Growth with whole numbers from -50 through 100, step 5 and default 0. Label projected GMV as hypothetical. Add a Back button on the detail page and enable Keep all filters. Restrict month comparisons to adjacent complete months from February 2017 through July 2018 for the original snapshot.

## Reconcile and refresh

With filters cleared expect 99,441 orders, 96,478 delivered, 93,358 delivered buyers, 96,470 timed deliveries and BRL 13,221,498.11 GMV. Match the totals against warehouse.overview. For CSV refresh update each Source path to the same new successful directory in Data source settings, refresh all and repeat the checks. For PostgreSQL refresh after the load commits. Keep the model local unless explicit distribution rights and access controls are in place.
