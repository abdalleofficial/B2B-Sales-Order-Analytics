"""
01_data_quality_audit.py
========================
Project : Visualization Dashboards for Big Data Insights:
          A B2B Sales and Order Management Case Study
Step    : 3 - Data-quality audit (read-only)

Purpose
-------
Load every worksheet of the raw workbook and MEASURE data-quality issues
before any cleaning is done. Nothing is changed or removed here; the raw
file is only read. The results feed (a) the cleaning script and
(b) the "Data Preparation" section of the research report.

Folder structure (relative to the project root)
-----------------------------------------------
    python/src/01_data_quality_audit.py    <- this script
    data/raw/dataset_expanded_30k.xlsx     <- original workbook (never edited);
                                              falls back to the project root
    data/reports/data_quality/             <- results written here

Outputs
-------
    data/reports/data_quality/sheet_profile.csv   one row per worksheet
    data/reports/data_quality/dq_checks.csv       one row per quality check
    data/reports/data_quality/dq_report.md        readable summary for the report

Run (from the project root)
---------------------------
    python python/src/01_data_quality_audit.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 0. Paths and settings
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]  # project root
RAW_NAME = "dataset_expanded_30k.xlsx"
RAW_FILE = BASE_DIR / "data" / "raw" / RAW_NAME
if not RAW_FILE.exists():  # workbook may still sit in the project root
    RAW_FILE = BASE_DIR / RAW_NAME
OUT_DIR = BASE_DIR / "data" / "reports" / "data_quality"
OUT_DIR.mkdir(parents=True, exist_ok=True)

MONEY_TOL = 0.01  # tolerance when comparing currency amounts

checks = []  # every check appends one record here


def record(area, check, affected, total, detail=""):
    """Store the result of one data-quality check."""
    pct = round(100 * affected / total, 2) if total else np.nan
    checks.append(
        {
            "area": area,
            "check": check,
            "rows_affected": int(affected),
            "rows_checked": int(total),
            "pct_affected": pct,
            "detail": detail,
        }
    )
    print(f"[{area}] {check}: {affected:,} / {total:,} ({pct}%) {detail}")


# ---------------------------------------------------------------------------
# 1. Load all worksheets
# ---------------------------------------------------------------------------
print(f"Loading {RAW_FILE.name} ...")
sheets = pd.read_excel(RAW_FILE, sheet_name=None)
print(f"{len(sheets)} worksheets loaded.\n")

# ---------------------------------------------------------------------------
# 2. Sheet-level profile: size, missing values, duplicate rows
# ---------------------------------------------------------------------------
profile = []
for name, df in sheets.items():
    profile.append(
        {
            "sheet": name,
            "rows": len(df),
            "columns": df.shape[1],
            "column_names": ", ".join(map(str, df.columns)),
            "empty_columns": int(df.isna().all().sum()),
            "missing_cells": int(df.isna().sum().sum()),
            "missing_pct": round(100 * df.isna().sum().sum() / max(df.size, 1), 2),
            "duplicate_rows": int(df.duplicated().sum()),
        }
    )
profile = pd.DataFrame(profile)
profile.to_csv(OUT_DIR / "sheet_profile.csv", index=False)

# Convenience handles
o25, o26 = sheets["ORDERS_2025"], sheets["ORDERS_2026"]
customers = sheets["CUST_MASTER"]
products = sheets["products"]
lines = sheets["order_line_items"].copy()
shipments = sheets["shipments"].copy()
invoices = sheets["invoices"] if "invoices" in sheets else sheets["INVOICES"]
payments = sheets["payments"]
cities = sheets["cities"]

# ---------------------------------------------------------------------------
# 3. Orders
# ---------------------------------------------------------------------------
# The two yearly sheets have different columns; stack on the shared ones.
shared_cols = [c for c in o26.columns if c in o25.columns]
orders = pd.concat([o25[shared_cols], o26[shared_cols]], ignore_index=True)
n_orders = len(orders)

record("Orders", "Columns only in ORDERS_2025",
       len(set(o25.columns) - set(o26.columns)), o25.shape[1],
       ", ".join(sorted(set(o25.columns) - set(o26.columns))))
record("Orders", "OrderIDs in both 2025 and 2026 sheets",
       len(set(o25.OrderID) & set(o26.OrderID)), n_orders)
record("Orders", "Duplicate OrderID after stacking",
       orders.OrderID.duplicated().sum(), n_orders)

dim_ids = set(sheets["dim_order"].OrderID)
record("Orders", "Orders missing from dim_order",
       (~orders.OrderID.isin(dim_ids)).sum(), n_orders)

order_dt = pd.to_datetime(orders.OrderDate, errors="coerce")
record("Orders", "Unparseable OrderDate", order_dt.isna().sum(), n_orders,
       f"range {order_dt.min():%Y-%m-%d} to {order_dt.max():%Y-%m-%d}")
record("Orders", "OrderTotal <= 0 or missing",
       ((orders.OrderTotal <= 0) | orders.OrderTotal.isna()).sum(), n_orders)
record("Orders", "OrderChannel stored as codes (no lookup table)",
       orders.OrderChannel.notna().sum(), n_orders,
       "codes: " + ", ".join(map(str, sorted(orders.OrderChannel.dropna().unique()))))
record("Orders", "OrderNotes missing", orders.OrderNotes.isna().sum(), n_orders,
       "free text - not needed for analysis")
record("Orders", "GiftMessage missing", orders.GiftMessage.isna().sum(), n_orders,
       "empty column - drop")

# Test / dummy accounts (README: 'TEST ACCOUNT / DO NOT USE rows')
test_pattern = r"TEST|DO NOT USE"
test_customers = customers[customers.CustomerName.astype(str)
                           .str.contains(test_pattern, case=False)]
test_orders = orders.CustomerName.astype(str).str.contains(test_pattern, case=False)
record("Customers", "Test / dummy customer records", len(test_customers), len(customers),
       "; ".join(f"{r.CustomerID} {r.CustomerName}" for r in test_customers.itertuples()))
record("Orders", "Orders placed by test accounts", test_orders.sum(), n_orders)

# Text columns that may hold test markers anywhere in the workbook
for name, df in sheets.items():
    text_cols = [c for c in df.columns
                 if pd.api.types.is_object_dtype(df[c]) or pd.api.types.is_string_dtype(df[c])]
    text = df[text_cols]
    if text.empty:
        continue
    hits = text.apply(lambda s: s.astype(str).str.contains(test_pattern, case=False)).any(axis=1)
    if hits.sum() and name not in ("_README",):
        record("Workbook", f"Rows containing TEST/DO NOT USE in '{name}'", hits.sum(), len(df))

# ---------------------------------------------------------------------------
# 4. Customers and geography (referential integrity)
# ---------------------------------------------------------------------------
record("Customers", "Duplicate CustomerID",
       customers.CustomerID.duplicated().sum(), len(customers))
record("Customers", "Duplicate CustomerName",
       customers.CustomerName.duplicated().sum(), len(customers))
record("Customers", "Order CustomerName not in CUST_MASTER",
       (~orders.CustomerName.isin(customers.CustomerName)).sum(), n_orders,
       "orders link to customers by NAME, not ID")
record("Customers", "AddressID not found in Address sheet",
       (~customers.AddressID.isin(sheets["Address"].AddressID)).sum(), len(customers))
record("Customers", "Contacts whose CustomerID is not in CUST_MASTER",
       (~sheets["customer_contacts"].CustomerID.isin(customers.CustomerID)).sum(),
       len(sheets["customer_contacts"]))

known_cities = set(cities.CityName)
for col in ["CustomerCity", "ShipToCity", "BillToCity"]:
    record("Geography", f"{col} not in cities sheet",
           (~orders[col].isin(known_cities)).sum(), n_orders)
region_map = dict(zip(cities.CityName, cities.RegionName))
mismatch = orders.CustomerCity.map(region_map) != orders.RegionName
record("Geography", "RegionName disagrees with CustomerCity's region",
       mismatch.sum(), n_orders)
record("Geography", "ShipToCity differs from CustomerCity",
       (orders.ShipToCity != orders.CustomerCity).sum(), n_orders,
       "informational - decides which city defines 'region'")

# ---------------------------------------------------------------------------
# 5. Products and order line items
# ---------------------------------------------------------------------------
n_lines = len(lines)
dup_names = products[products.ProductName.duplicated(keep=False)]
record("Products", "Duplicate ProductName in products",
       products.ProductName.duplicated().sum(), len(products),
       "; ".join(f"{r.ProductCode} {r.ProductName}" for r in dup_names.itertuples()))
record("Products", "Products with missing UnitPrice",
       products.UnitPrice.isna().sum(), len(products),
       ", ".join(products.loc[products.UnitPrice.isna(), "ProductCode"].astype(str)))
record("Lines", "Duplicate LineID", lines.LineID.duplicated().sum(), n_lines)
record("Lines", "Line OrderID not in orders",
       (~lines.OrderID.isin(orders.OrderID)).sum(), n_lines)
record("Orders", "Orders with no line items",
       (~orders.OrderID.isin(lines.OrderID)).sum(), n_orders)

retired = ~lines.ProductName.isin(products.ProductName)
record("Lines", "Retired SKUs (ProductName not in products)", retired.sum(), n_lines,
       ", ".join(sorted(lines.loc[retired, "ProductName"].unique())))

record("Lines", "Quantity <= 0", (lines.Quantity <= 0).sum(), n_lines)
record("Lines", "UnitPrice <= 0", (lines.UnitPrice <= 0).sum(), n_lines)
record("Lines", "UnitCost above UnitPrice (loss-making line)",
       (lines.UnitCost > lines.UnitPrice).sum(), n_lines)

# Off-catalog prices: line price differs from catalogue price
# Use the first non-missing catalogue price per name (duplicate rows have no price)
catalogue = products.dropna(subset=["UnitPrice"]).drop_duplicates("ProductName")
cat_price = lines.ProductName.map(dict(zip(catalogue.ProductName, catalogue.UnitPrice)))
off_cat = cat_price.notna() & ((lines.UnitPrice - cat_price).abs() > MONEY_TOL)
record("Lines", "Off-catalog UnitPrice (differs from products.UnitPrice)",
       off_cat.sum(), cat_price.notna().sum())

# LineTotal vs Quantity x UnitPrice x (1 - Discount)
gross = (lines.Quantity * lines.UnitPrice).round(2)
net = (gross * (1 - lines.DiscountPct)).round(2)
discounted = lines.DiscountPct > 0
record("Lines", "Lines with a discount", discounted.sum(), n_lines,
       f"DiscountPct range {lines.DiscountPct.min()}-{lines.DiscountPct.max()} (fraction)")
record("Lines", "LineTotal ignores discount (equals gross, discount > 0)",
       (discounted & ((lines.LineTotal - gross).abs() <= MONEY_TOL)).sum(),
       discounted.sum())
record("Lines", "LineTotal matches neither gross nor net value",
       (((lines.LineTotal - gross).abs() > MONEY_TOL)
        & ((lines.LineTotal - net).abs() > MONEY_TOL)).sum(), n_lines)
overstatement = (lines.LineTotal - net)[discounted].sum()
record("Lines", "Revenue overstated by ignoring discounts (currency units)",
       round(overstatement), round(lines.LineTotal.sum()),
       "affected = amount, checked = total LineTotal")

# OrderTotal vs sum of its lines
line_sum = lines.groupby("OrderID").LineTotal.sum()
diff = (orders.set_index("OrderID").OrderTotal - line_sum).dropna()
record("Orders", "OrderTotal differs from sum of LineTotal",
       (diff.abs() > MONEY_TOL).sum(), len(diff))

# ---------------------------------------------------------------------------
# 6. Shipments
# ---------------------------------------------------------------------------
record("Shipments", "Sheet1 is an exact copy of shipments",
       int(sheets["Sheet1"].equals(shipments)) * len(shipments), len(shipments),
       "drop Sheet1")
n_ship = len(shipments)
shipments["ShipDate"] = pd.to_datetime(shipments.ShipDate, errors="coerce")
shipments["DeliveryDate"] = pd.to_datetime(shipments.DeliveryDate, errors="coerce")

record("Shipments", "Duplicate ShipmentID", shipments.ShipmentID.duplicated().sum(), n_ship)
record("Shipments", "Shipment OrderID not in orders",
       (~shipments.OrderID.isin(orders.OrderID)).sum(), n_ship)

# Near-duplicates: same order and mode, ShipDate exactly one day later
s = shipments.sort_values(["OrderID", "ShipDate"])
prev = s.groupby("OrderID")[["ShipMode", "ShipDate"]].shift()
near_dup = (s.ShipMode == prev.ShipMode) & ((s.ShipDate - prev.ShipDate).dt.days == 1)
record("Shipments", "Near-duplicate shipments (same order & mode, +1 day)",
       near_dup.sum(), n_ship)
record("Shipments", "Orders with more than one shipment",
       (shipments.OrderID.value_counts() > 1).sum(), shipments.OrderID.nunique())

record("Shipments", "Missing DeliveryDate", shipments.DeliveryDate.isna().sum(), n_ship)
status = dict(zip(orders.OrderID, orders.Status))
ship_status = shipments.OrderID.map(status)
record("Shipments", "Missing DeliveryDate on 'Delivered' orders",
       (shipments.DeliveryDate.isna() & (ship_status == "Delivered")).sum(),
       (ship_status == "Delivered").sum())
record("Shipments", "Missing DeliveryDate on 'Shipped' orders",
       (shipments.DeliveryDate.isna() & (ship_status == "Shipped")).sum(),
       (ship_status == "Shipped").sum(), "expected: still in transit")
record("Shipments", "DeliveryDate before ShipDate",
       (shipments.DeliveryDate < shipments.ShipDate).sum(), n_ship)
order_date = shipments.OrderID.map(dict(zip(orders.OrderID, order_dt.dt.normalize())))
record("Shipments", "ShipDate before OrderDate",
       (shipments.ShipDate < order_date).sum(), n_ship)
record("Orders", "Orders with no shipment record",
       (~orders.OrderID.isin(shipments.OrderID)).sum(), n_orders,
       "by status: " + orders.loc[~orders.OrderID.isin(shipments.OrderID), "Status"]
       .value_counts().to_dict().__str__())

# ---------------------------------------------------------------------------
# 7. Invoices and payments
# ---------------------------------------------------------------------------
n_inv = len(invoices)
record("Invoices", "Duplicate InvoiceID", invoices.InvoiceID.duplicated().sum(), n_inv)
record("Invoices", "Invoice OrderID not in orders",
       (~invoices.OrderID.isin(orders.OrderID)).sum(), n_inv)
record("Orders", "Orders with no invoice",
       (~orders.OrderID.isin(invoices.OrderID)).sum(), n_orders,
       "by status: " + orders.loc[~orders.OrderID.isin(invoices.OrderID), "Status"]
       .value_counts().to_dict().__str__())
inv_vs_order = invoices.Amount - invoices.OrderID.map(dict(zip(orders.OrderID, orders.OrderTotal)))
record("Invoices", "Invoice Amount differs from OrderTotal",
       (inv_vs_order.abs() > MONEY_TOL).sum(), n_inv)

paid = payments.groupby("InvoiceID").Amount.sum()
inv_paid = invoices.InvoiceID.map(paid).fillna(0)
record("Payments", "Payment InvoiceID not in invoices",
       (~payments.InvoiceID.isin(invoices.InvoiceID)).sum(), len(payments))
record("Payments", "Unpaid invoices (no payment)", (inv_paid == 0).sum(), n_inv)
record("Payments", "Over-paid invoices (payments > amount)",
       (inv_paid > invoices.Amount + MONEY_TOL).sum(), n_inv)
record("Payments", "Part-paid invoices (0 < payments < amount)",
       ((inv_paid > 0) & (inv_paid < invoices.Amount - MONEY_TOL)).sum(), n_inv)
record("Payments", "Invoices with more than one payment",
       (payments.InvoiceID.value_counts() > 1).sum(), n_inv)

il = sheets["invoice_lines"]
record("Invoices", "invoice_lines InvoiceID not in invoices",
       (~il.InvoiceID.isin(invoices.InvoiceID)).sum(), len(il))

# ---------------------------------------------------------------------------
# 8. Targets, inventory, other reference sheets
# ---------------------------------------------------------------------------
months = pd.period_range(order_dt.min(), order_dt.max(), freq="M").astype(str)
targets = sheets["sales_targets"]
missing_months = sorted(set(months) - set(targets.Period.astype(str)))
record("Targets", "Order months with no sales target", len(missing_months), len(months),
       ", ".join(missing_months))

inv = sheets["inventory"]
inv_months = [c for c in inv.columns if str(c)[:2] == "20"]
record("Inventory", "Products with inventory data", inv.ProductName.notna().sum(), len(products),
       f"months covered: {inv_months[0]} to {inv_months[-1]}")
record("Inventory", "Blank rows (no ProductName)", inv.ProductName.isna().sum(), len(inv))
named = inv.dropna(subset=["ProductName"])
record("Inventory", "Inventory ProductName not in products",
       (~named.ProductName.isin(products.ProductName)).sum(), len(named))
record("Inventory", "Empty unnamed columns", int(inv.columns.astype(str)
       .str.startswith("Unnamed").sum()), inv.shape[1])

# ---------------------------------------------------------------------------
# 9. Save results and write a readable report
# ---------------------------------------------------------------------------
dq = pd.DataFrame(checks)
dq.to_csv(OUT_DIR / "dq_checks.csv", index=False)


def md_table(df):
    """Render a DataFrame as a Markdown table (no extra dependencies)."""
    cols = list(df.columns)
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        out.append("| " + " | ".join(
            f"{v:,}" if isinstance(v, (int, np.integer)) else str(v) for v in row) + " |")
    return "\n".join(out)


issues = dq[dq.rows_affected > 0]
report = [
    "# Data-Quality Audit Report",
    "",
    f"Source file: `{RAW_FILE.name}` - {len(sheets)} worksheets, "
    f"{n_orders:,} orders, {n_lines:,} order lines.",
    "",
    "This audit only measures issues; the raw file is not modified.",
    "",
    "## 1. Worksheet profile",
    "",
    md_table(profile.drop(columns="column_names")),
    "",
    f"## 2. Checks that found issues ({len(issues)} of {len(dq)})",
    "",
    md_table(issues[["area", "check", "rows_affected", "rows_checked",
                     "pct_affected", "detail"]]),
    "",
    "## 3. Checks that passed",
    "",
    "\n".join(f"- [{r.area}] {r.check}" for r in dq[dq.rows_affected == 0].itertuples()),
    "",
]
(OUT_DIR / "dq_report.md").write_text("\n".join(report), encoding="utf-8")

print(f"\nDone. {len(issues)} of {len(dq)} checks found issues.")
print(f"Results saved to {OUT_DIR.relative_to(BASE_DIR)}/")
