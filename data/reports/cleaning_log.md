# Data Cleaning Log

Source: `dataset_expanded_30k.xlsx`. Script: `python/src/02_data_cleaning.py`.

Decisions: revenue is net of discount; region = customer's region; channel codes kept as 'Channel 10/20/30/40'.

## Headline figures after cleaning

- Orders: 30,080 (01 Jan 2025 to 31 Oct 2026)
- Customers: 400; products: 63 (incl. 3 retired)
- Gross sales (raw, before discount): 198,819,925.48
- Net revenue (after discount): 188,957,030.76
- Gross profit: 63,637,635.71
- Original vs synthetic orders: 80 original, 30,000 synthetic

## Steps

| Step | Action | Rows / detail |
|---|---|---|
| Load | 24 worksheets read from dataset_expanded_30k.xlsx |  |
| Load | Sheet1 ignored (exact copy of shipments) | 31,875 rows |
| Customers | Removed test accounts | 1 rows |
| Customers | Joined address, city and region; dropped hash_key/source_id | 400 customers |
| Products | Removed test / DO NOT USE products | 1 rows |
| Products | Removed duplicate product names (copies had no price) | 2 rows |
| Products | Added retired SKUs found in order lines | Legacy Widget X9, Old Model A0, Retired Cable Z1 |
| Products | Final product table | 63 products |
| Order lines | Recalculated NetAmount = Qty x UnitPrice x (1 - DiscountPct) | 38,791 discounted lines corrected |
| Order lines | Revenue correction (raw LineTotal - NetAmount) | 9,862,894.72 |
| Order lines | Flagged off-catalogue prices (kept: actual price paid) | 6,896 lines |
| Order lines | Flagged retired SKUs (kept) | 1,144 lines |
| Shipments | Removed near-duplicate shipments (kept the earliest) | 3,742 rows |
| Payments | Payments dated in the future (synthetic data artefact, kept and flagged) | 467 payments, latest 2027-01-26 |
| Payments | Flagged excess (duplicate half) payments - excluded from collections | 1,907 payments, 6,310,055.59 |
| Invoices | Payment status | {'Paid': 22432, 'Unpaid': 3067} |
| Invoices | Note: InvoiceAmount is the gross amount billed in the source and is kept as recorded |  |
| Orders | Stacked ORDERS_2025 and ORDERS_2026 | 16,365 + 13,715 = 30,080 |
| Orders | Raw OrderTotal equals sum of gross line amounts | 30,080 of 30,080 |
| Orders | Dropped non-analytical columns | LegacyRef, SourceFile, OrderNotes, GiftMessage, OrderChannel, OrderTotal |
| Targets | Months without a target left missing (2025-01, 2025-08) | 20 months |
| Inventory | Removed blank rows/column; reshaped wide -> long | 24 products x 12 months = 288 rows |
| Calendar | Date table built | 2025-01-01 to 2027-12-31 |
| Save | data/processed/customers.csv | 400 rows x 8 cols |
| Save | data/processed/products.csv | 63 rows x 8 cols |
| Save | data/processed/orders.csv | 30,080 rows x 26 cols |
| Save | data/processed/order_items.csv | 78,108 rows x 15 cols |
| Save | data/processed/shipments.csv | 28,133 rows x 5 cols |
| Save | data/processed/invoices.csv | 25,499 rows x 9 cols |
| Save | data/processed/payments.csv | 24,339 rows x 6 cols |
| Save | data/processed/sales_targets.csv | 20 rows x 3 cols |
| Save | data/processed/inventory.csv | 288 rows x 5 cols |
| Save | data/processed/calendar.csv | 1,095 rows x 9 cols |