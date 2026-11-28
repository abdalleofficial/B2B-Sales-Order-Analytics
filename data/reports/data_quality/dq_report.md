# Data-Quality Audit Report

Source file: `dataset_expanded_30k.xlsx` - 24 worksheets, 30,080 orders, 78,108 order lines.

This audit only measures issues; the raw file is not modified.

## 1. Worksheet profile

| sheet | rows | columns | empty_columns | missing_cells | missing_pct | duplicate_rows |
|---|---|---|---|---|---|---|
| Address | 466 | 3 | 0 | 0 | 0.0 | 0 |
| CAMPAIGN_LOG | 140 | 9 | 0 | 0 | 0.0 | 0 |
| CUST_MASTER | 401 | 8 | 0 | 3 | 0.09 | 0 |
| INVOICES | 25,499 | 5 | 0 | 0 | 0.0 | 0 |
| ORDERS_2025 | 16,365 | 15 | 1 | 21,952 | 8.94 | 0 |
| ORDERS_2026 | 13,715 | 13 | 1 | 18,321 | 10.28 | 0 |
| Sheet1 | 31,875 | 5 | 0 | 2,996 | 1.88 | 0 |
| campaign_skus | 6 | 2 | 0 | 0 | 0.0 | 0 |
| cities | 20 | 2 | 0 | 0 | 0.0 | 0 |
| customer_contacts | 1,014 | 4 | 0 | 0 | 0.0 | 2 |
| dim_order | 30,080 | 1 | 0 | 0 | 0.0 | 0 |
| exchange_rates | 12 | 3 | 0 | 0 | 0.0 | 0 |
| inventory | 26 | 14 | 0 | 39 | 10.71 | 0 |
| invoice_lines | 66,215 | 4 | 0 | 0 | 0.0 | 0 |
| order_line_items | 78,108 | 8 | 0 | 0 | 0.0 | 0 |
| payments | 24,339 | 5 | 0 | 0 | 0.0 | 0 |
| products | 63 | 9 | 0 | 12 | 2.12 | 0 |
| regions | 5 | 1 | 0 | 0 | 0.0 | 0 |
| sales_targets | 20 | 2 | 0 | 0 | 0.0 | 0 |
| security | 5 | 2 | 0 | 0 | 0.0 | 0 |
| shipments | 31,875 | 5 | 0 | 2,996 | 1.88 | 0 |
| subcategories | 18 | 1 | 0 | 0 | 0.0 | 0 |
| user_details | 400 | 3 | 0 | 0 | 0.0 | 0 |
| _README | 7 | 2 | 0 | 0 | 0.0 | 0 |

## 2. Checks that found issues (30 of 64)

| area | check | rows_affected | rows_checked | pct_affected | detail |
|---|---|---|---|---|---|
| Orders | Columns only in ORDERS_2025 | 2 | 15 | 13.33 | LegacyRef, SourceFile |
| Orders | OrderChannel stored as codes (no lookup table) | 30,080 | 30,080 | 100.0 | codes: 10, 20, 30, 40 |
| Orders | OrderNotes missing | 10,193 | 30,080 | 33.89 | free text - not needed for analysis |
| Orders | GiftMessage missing | 30,080 | 30,080 | 100.0 | empty column - drop |
| Customers | Test / dummy customer records | 1 | 401 | 0.25 | 9999 TEST ACCOUNT |
| Workbook | Rows containing TEST/DO NOT USE in 'CUST_MASTER' | 1 | 401 | 0.25 |  |
| Workbook | Rows containing TEST/DO NOT USE in 'products' | 1 | 63 | 1.59 |  |
| Customers | AddressID not found in Address sheet | 1 | 401 | 0.25 |  |
| Geography | ShipToCity differs from CustomerCity | 28,570 | 30,080 | 94.98 | informational - decides which city defines 'region' |
| Products | Duplicate ProductName in products | 2 | 63 | 3.17 | HOM-006 Kitchen M006; ELE-020 Audio M020; ELE-901 Audio M020; HOM-902 Kitchen M006 |
| Products | Products with missing UnitPrice | 2 | 63 | 3.17 | ELE-901, HOM-902 |
| Lines | Retired SKUs (ProductName not in products) | 1,144 | 78,108 | 1.46 | Legacy Widget X9, Old Model A0, Retired Cable Z1 |
| Lines | Off-catalog UnitPrice (differs from products.UnitPrice) | 6,896 | 76,964 | 8.96 |  |
| Lines | Lines with a discount | 38,791 | 78,108 | 49.66 | DiscountPct range 0.0-0.15 (fraction) |
| Lines | LineTotal ignores discount (equals gross, discount > 0) | 38,791 | 38,791 | 100.0 |  |
| Lines | Revenue overstated by ignoring discounts (currency units) | 9,862,895 | 198,819,925 | 4.96 | affected = amount, checked = total LineTotal |
| Shipments | Sheet1 is an exact copy of shipments | 31,875 | 31,875 | 100.0 | drop Sheet1 |
| Shipments | Near-duplicate shipments (same order & mode, +1 day) | 3,742 | 31,875 | 11.74 |  |
| Shipments | Orders with more than one shipment | 3,742 | 28,133 | 13.3 |  |
| Shipments | Missing DeliveryDate | 2,996 | 31,875 | 9.4 |  |
| Shipments | Missing DeliveryDate on 'Shipped' orders | 2,996 | 2,996 | 100.0 | expected: still in transit |
| Orders | Orders with no shipment record | 1,947 | 30,080 | 6.47 | by status: {'Processing': 1947} |
| Orders | Orders with no invoice | 4,581 | 30,080 | 15.23 | by status: {'Shipped': 2634, 'Processing': 1947} |
| Payments | Unpaid invoices (no payment) | 3,067 | 25,499 | 12.03 |  |
| Payments | Over-paid invoices (payments > amount) | 1,907 | 25,499 | 7.48 |  |
| Payments | Invoices with more than one payment | 1,907 | 25,499 | 7.48 |  |
| Targets | Order months with no sales target | 2 | 22 | 9.09 | 2025-01, 2025-08 |
| Inventory | Products with inventory data | 24 | 63 | 38.1 | months covered: 2025-01 to 2025-12 |
| Inventory | Blank rows (no ProductName) | 2 | 26 | 7.69 |  |
| Inventory | Empty unnamed columns | 1 | 14 | 7.14 |  |

## 3. Checks that passed

- [Orders] OrderIDs in both 2025 and 2026 sheets
- [Orders] Duplicate OrderID after stacking
- [Orders] Orders missing from dim_order
- [Orders] Unparseable OrderDate
- [Orders] OrderTotal <= 0 or missing
- [Orders] Orders placed by test accounts
- [Customers] Duplicate CustomerID
- [Customers] Duplicate CustomerName
- [Customers] Order CustomerName not in CUST_MASTER
- [Customers] Contacts whose CustomerID is not in CUST_MASTER
- [Geography] CustomerCity not in cities sheet
- [Geography] ShipToCity not in cities sheet
- [Geography] BillToCity not in cities sheet
- [Geography] RegionName disagrees with CustomerCity's region
- [Lines] Duplicate LineID
- [Lines] Line OrderID not in orders
- [Orders] Orders with no line items
- [Lines] Quantity <= 0
- [Lines] UnitPrice <= 0
- [Lines] UnitCost above UnitPrice (loss-making line)
- [Lines] LineTotal matches neither gross nor net value
- [Orders] OrderTotal differs from sum of LineTotal
- [Shipments] Duplicate ShipmentID
- [Shipments] Shipment OrderID not in orders
- [Shipments] Missing DeliveryDate on 'Delivered' orders
- [Shipments] DeliveryDate before ShipDate
- [Shipments] ShipDate before OrderDate
- [Invoices] Duplicate InvoiceID
- [Invoices] Invoice OrderID not in orders
- [Invoices] Invoice Amount differs from OrderTotal
- [Payments] Payment InvoiceID not in invoices
- [Payments] Part-paid invoices (0 < payments < amount)
- [Invoices] invoice_lines InvoiceID not in invoices
- [Inventory] Inventory ProductName not in products
