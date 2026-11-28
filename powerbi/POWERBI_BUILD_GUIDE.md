# Power BI Build Guide – B2B Sales & Order Management

**Project:** Visualization Dashboards for Big Data Insights: A B2B Sales and Order Management Case Study

This guide turns the clean tables in `data/processed/` into a Power BI data model and six dashboard pages. It follows on from:

| Step | File | Output |
|---|---|---|
| 1. Audit | `python/src/01_data_quality_audit.py` | `data/reports/data_quality/` |
| 2. Cleaning | `python/src/02_data_cleaning.py` | `data/processed/*.csv` |
| 3. EDA | `python/notebooks/03_eda.ipynb` | `data/reports/eda/` (incl. `rfm_customers.csv`) |
| **4. Power BI** | **this guide** + `powerbi/power_query/*.m`, `powerbi/measures.dax`, `powerbi/b2b_theme.json` | `powerbi/B2B_Sales_Dashboards.pbix` |

Files in this folder:

| File | What it is |
|---|---|
| `power_query/00_ProjectFolder.m` | The project-folder parameter (change it if the folder moves) |
| `power_query/01_orders.m` … `10_Measures.m` | One Power Query script per table, with correct data types |
| `measures.dax` | All 60 DAX measures, added in one go through DAX query view |
| `b2b_theme.json` | Colour and font theme, same colours as the EDA charts |

**Status:** the finished report has been built and saved as `powerbi/B2B_Sales_Dashboards.pbip` (project format, text files) and `powerbi/B2B_Sales_Dashboards.pbix` (single file). Open either one; this guide documents how it was built and how to rebuild it.

---

## Step 1 – Load the data with Power Query

1. **Home → Transform data** to open Power Query Editor.
2. **Create the parameter:** Home → New Source → Blank Query → Advanced Editor → paste `00_ProjectFolder.m` → Done. Rename the query (right-click → Rename) to exactly `ProjectFolder`.
3. **Create each table:** for every file `01_orders.m` to `10_Measures.m`: New Source → Blank Query → Advanced Editor → paste → Done → rename the query to the name on the file's first line:

   | File | Query name |
   |---|---|
   | 01_orders.m | `orders` |
   | 02_order_items.m | `order_items` |
   | 03_products.m | `products` |
   | 04_invoices.m | `invoices` |
   | 05_payments.m | `payments` |
   | 06_sales_targets.m | `sales_targets` |
   | 07_inventory.m | `inventory` |
   | 08_calendar.m | `calendar` |
   | 09_customers.m | `customers` (already includes the RFM group) |
   | 10_Measures.m | `_Measures` |

   The names matter: the DAX measures refer to these exact table names.
4. Right-click `ProjectFolder` → untick **Enable load** (it is a setting, not a table).
5. **Home → Close & Apply.** Check row counts in Table view: orders 30,080 · order_items 78,108 · customers 400 · products 63 · invoices 25,499 · payments 24,339 · sales_targets 20 · inventory 288 · calendar 1,095.

> `shipments.csv` is **not** loaded: the cleaning script already merged one shipment per order into `orders` (ShipMode, ShipDate, DeliveryDate, delivery times).

## Step 2 – Prepare tables

In **Model view** / **Table view**:

1. **Mark the date table:** select `calendar` → Table tools → Mark as date table → column `Date`.
2. **Sort columns:** `calendar[MonthName]` → Sort by column → `MonthNumber`; `calendar[Weekday]` → Sort by column → `WeekdayNumber`.
3. **Hide** (right-click → Hide in report view) the key and helper columns so report builders only see what they need:
   - `orders`: CustomerID, RegionName, CustomerCity, ShipmentID and the money columns (GrossAmount, DiscountAmount, NetRevenue, CostAmount, GrossProfit – use the measures instead)
   - `order_items`: OrderID, ProductCode, ProductName and the money columns
   - `invoices`: OrderID · `payments`: InvoiceID · `inventory`: ProductCode, ProductName, Month
   - `sales_targets` and `_Measures[Placeholder]`
4. **Data category (for maps):** `customers[City]` → Column tools → Data category → City.

Use **customer** columns for region and city in all visuals (`customers[RegionName]`, `customers[City]`): this is the agreed definition of region.

## Step 3 – Relationships

Model view → Manage relationships → New. Delete any relationships Power BI auto-detected that are not in this list.

| # | From (many side) | To (one side) | Cardinality | Cross-filter | Active |
|---|---|---|---|---|---|
| 1 | `orders[CustomerID]` | `customers[CustomerID]` | Many-to-one | Single | Yes |
| 2 | `orders[OrderDate]` | `calendar[Date]` | Many-to-one | Single | Yes |
| 3 | `order_items[OrderID]` | `orders[OrderID]` | Many-to-one | Single | Yes |
| 4 | `order_items[ProductCode]` | `products[ProductCode]` | Many-to-one | Single | Yes |
| 5 | `invoices[OrderID]` | `orders[OrderID]` | **Many-to-one** (change it from the suggested one-to-one) | Single | Yes |
| 6 | `payments[InvoiceID]` | `invoices[InvoiceID]` | Many-to-one | Single | Yes |
| 7 | `inventory[ProductCode]` | `products[ProductCode]` | Many-to-one | Single | Yes |

`sales_targets` and `inventory` are monthly tables. They are **not** linked to `calendar` by a relationship; the measures match them to the calendar by `MonthStart` using `TREATAS`. This avoids a many-to-many relationship.

How filters flow: `calendar` and `customers` → `orders` → `order_items` / `invoices` → `payments`; `products` → `order_items` and `inventory`. Every revenue measure is calculated on `order_items`, so a single visual can be sliced by date, customer, region **and** product.

Take a screenshot of the finished model diagram for the report (`powerbi/screenshots/data_model.png`).

## Step 4 – Add the measures

1. Open **DAX query view** (left toolbar).
2. Paste the whole of `measures.dax` and click **Run**.
3. Check the result row against these expected values (from the Python EDA):

   | Measure | Expected |
   |---|---|
   | Net Revenue | 188,957,030.76 |
   | Gross Profit | 63,637,635.71 |
   | Gross Margin % | 0.3368 (33.7%) |
   | Discount Amount | 9,862,894.72 |
   | Orders | 30,080 |
   | Active Customers | 400 |
   | Units Sold | 428,142 |
   | Average Order Value | 6,281.82 |
   | Collection Rate % | 0.8805 (88.1%) |
   | Outstanding Amount | 20,127,335.61 |
   | Avg Order-to-Delivery Days | 9.04 |

   If the numbers match, the model is correct. If not, re-check table names and relationships.
4. Click **Update model with changes** (the link shown above `DEFINE`). All measures now appear in `_Measures`.
5. **Formats** (Model view → select measure → Properties → Format):
   - Percentage, 1 decimal: every measure whose name ends in `%`
   - Whole number with thousands separator: Orders, Total Orders, Units Sold, Active Customers, New Customers, all `… Orders`, Invoices, Unpaid Invoices, Customer/Product Rank
   - Decimal, 1 decimal: Lines per Order, Orders per Customer, Avg Days to Ship, Avg Transit Days, Avg Order-to-Delivery Days, Avg Days to Pay, Inventory Cover (Months), Avg Inventory Units, Avg Monthly Units Sold
   - Currency/decimal, 0 decimals with thousands separator: all other money measures. For KPI cards, set display units to Millions.
6. Optional: put measures into display folders (Properties → Display folder): `1 Sales`, `2 Customers`, `3 Products`, `4 Orders`, `5 Collections`, `6 Inventory`.

## Step 5 – Apply the theme

View → Themes → Browse for themes → `powerbi/b2b_theme.json`. Colours match the Python charts (blue `#257de0` primary, then orange, aqua, yellow …), with a light grey page background and white visual cards.

## Step 6 – Build the dashboard pages

Common layout for every page (16:9 canvas):

- **Top band:** page title on the left; slicers on the right in one row – `calendar[Year]`, `calendar[YearMonth]` (or a date range on `calendar[Date]`), `customers[RegionName]`, `customers[Segment]`.
- **Row 2:** 4–5 KPI cards.
- **Rows 3–4:** two to four charts that answer the page's question.
- Sync the slicers across pages (View → Sync slicers) so a filter set on one page carries over.
- Add a small text box at the bottom: "Revenue is net of discount. Data: synthetic B2B dataset, Jan 2025 – Oct 2026."

The EDA findings in `data/reports/eda/eda_findings.md` tell you what each page should make visible.

### Page 1 – Sales Overview
*Question: How is the business performing over time and against target?*

| Visual | Fields / measures |
|---|---|
| KPI cards | Net Revenue, Gross Profit, Gross Margin %, Orders, Average Order Value |
| Line chart | X: `calendar[MonthStart]`; Y: Net Revenue, Target Revenue |
| Clustered column | X: `calendar[YearMonth]`; Y: Target Attainment % (add a constant line at 100%) |
| Card or table | Revenue YoY %, Orders YoY % by `calendar[Year]` |
| Line chart | X: `calendar[MonthStart]`; Y: Gross Margin % |

EDA to show: revenue is steady at about 8–9M per month; margin is stable at about 33.7%; targets swing widely, so attainment varies from about 45% to 409%. Add a note that the targets do not follow the sales pattern.

### Page 2 – Customer Analytics
*Question: Who are the most valuable customers, and who is at risk?*

| Visual | Fields / measures |
|---|---|
| KPI cards | Active Customers, Revenue per Customer, Orders per Customer, Champion Customers, At-Risk Customers |
| Bar chart (Top 10) | Y: `customers[CustomerName]`; X: Net Revenue; visual filter Top N = 10 by Net Revenue |
| Donut or bar | `customers[Segment]` by Net Revenue (show Revenue Share %) |
| Bar chart | `customers[RFMGroup]` by Active Customers and Net Revenue (two separate bars or small multiples, not a dual axis) |
| Table | CustomerName, Segment, RFMGroup, RFM Recency Days, Orders, Net Revenue, Customer Rank |

EDA to show: the top 20% of customers bring in 51% of revenue; Champions (136 customers) bring in 63%; 60 formerly frequent customers are at risk.

### Page 3 – Product Analytics
*Question: Which categories and products drive revenue and profit?*

| Visual | Fields / measures |
|---|---|
| KPI cards | Units Sold, Average Selling Price, Discount Rate %, Off-Catalogue Lines %, Retired SKU Revenue |
| Bar chart | `products[Category]` by Net Revenue |
| Bar chart | `products[Category]` by Gross Margin % |
| Bar chart (Top 10) | `products[ProductName]` by Net Revenue |
| Matrix | Rows: Category → Subcategory → ProductName; values: Net Revenue, Units Sold, Gross Margin %, Revenue Share % |

EDA to show: Apparel and Electronics lead; margins are similar across categories (33.6–33.8%); discounts cost about 5% of gross sales.

### Page 4 – Regional Sales Analysis
*Question: Where are sales coming from, and which regions are growing?*

| Visual | Fields / measures |
|---|---|
| KPI cards | Net Revenue, Revenue YoY %, Active Customers, Average Order Value |
| Map (or filled map) | Location: `customers[City]`; bubble size: Net Revenue; legend: `customers[RegionName]` |
| Bar chart | `customers[RegionName]` by Net Revenue |
| Small multiples line | X: `calendar[MonthStart]`; Y: Net Revenue; small multiples: `customers[RegionName]` |
| Table | RegionName, Net Revenue, Revenue YoY %, Gross Margin %, Active Customers |

EDA to show: Europe is the largest region (24%) but fell 4.6% year on year; Asia Pacific grew 6.5%; Singapore is the top city.
Map visuals need "Map and filled map visuals" enabled in Options → Security; if your organisation blocks them, use the bar chart instead.

### Page 5 – Order Management Analysis
*Question: How many orders flow through, and how fast are they fulfilled?*

| Visual | Fields / measures |
|---|---|
| KPI cards | Total Orders, Open Orders, Delivered %, Avg Days to Ship, Avg Order-to-Delivery Days |
| Stacked bar / donut | `orders[Status]` by Total Orders |
| Column chart | `orders[Channel]` by Total Orders and Average Order Value (two visuals) |
| Bar chart | `orders[ShipMode]` by Avg Transit Days |
| Matrix heatmap | Rows: `calendar[Weekday]`; columns: hour (create a column `orders[OrderHour] = HOUR(orders[OrderDateTime])`); values: Total Orders with background colour scale |
| Column chart | `orders[Priority]` by Avg Order-to-Delivery Days |

EDA to show: 6.5% of orders are still processing and 8.8% are in transit; order-to-delivery takes about 9 days; neither Express priority nor shipping mode shortens delivery time; orders peak around midday.

### Page 6 – Collections & Inventory
*Question: Is invoiced revenue being collected, and how does stock relate to sales?*

The inventory data covers only 24 products in 2025, so it shares a page with collections rather than having a full dashboard.

| Visual | Fields / measures |
|---|---|
| KPI cards | Invoiced Amount, Collected Amount, Outstanding Amount, Collection Rate %, Avg Days to Pay |
| Bar chart | `customers[PaymentTerms]` by Unpaid Invoices % and Avg Days to Pay (two visuals) |
| Donut | `invoices[PaymentStatus]` by Invoices |
| Line chart (filter Year = 2025) | X: `calendar[MonthStart]`; Y: Avg Inventory Units and Units Sold (Inventory Products) |
| Table (filter Year = 2025) | `products[ProductName]`, Avg Inventory Units, Avg Monthly Units Sold, Inventory Cover (Months) |

EDA to show: 88.1% of the invoiced amount has been collected, with 20.1M outstanding; payment speed is about 29 days whatever the payment terms. The meaning of the inventory figure is not documented, so present it as descriptive only.

## Step 7 – Finishing touches

- **Tooltips:** add Gross Margin % and Orders to the tooltips of revenue charts.
- **Drill-through:** create a hidden "Customer Detail" page with drill-through on `customers[CustomerName]` (KPI cards, monthly revenue line, product table) so users can right-click any customer.
- **Bookmarks / buttons:** a navigation bar of six buttons at the top makes the report feel like one product.
- **Screenshots** of each finished page → `powerbi/screenshots/` for the report and presentation.
- **Performance check:** View → Performance analyzer → refresh visuals; every visual should load in under a second with this data size.

## Notes for the methodology chapter

- The model is a star schema: two fact tables at different grains (`orders` per order, `order_items` per line), plus `invoices` and `payments` for collections, around shared dimensions (`calendar`, `customers`, `products`).
- Monthly tables (`sales_targets`, `inventory`) are joined to the date dimension in DAX (`TREATAS`) instead of with many-to-many relationships.
- Year-on-year measures compare only the dates that exist in both years (data ends 31 Oct 2026), so 2026 is not unfairly compared with a full 2025.
