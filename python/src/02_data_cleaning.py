"""
02_data_cleaning.py
===================
Project : Visualization Dashboards for Big Data Insights:
          A B2B Sales and Order Management Case Study
Step    : 4 - Data cleaning and transformation

Purpose
-------
Turn the raw 24-sheet workbook into a small set of clean, related tables
(a star schema) that Power BI can load directly. Every fix below answers
an issue measured by 01_data_quality_audit.py.

Decisions agreed with the project team
--------------------------------------
1. Revenue is NET of discount:  Quantity x UnitPrice x (1 - DiscountPct).
   The raw LineTotal / OrderTotal ignore the discount and are kept only
   as "Gross" columns for comparison.
2. Region is the CUSTOMER's region (CustomerCity -> RegionName), which is
   what the raw RegionName column already follows.
3. Order channels have no lookup table, so codes are labelled
   "Channel 10", "Channel 20", ... rather than guessed names.

Inputs  : data/raw/dataset_expanded_30k.xlsx (falls back to project root)
Outputs : data/processed/*.csv            clean tables for Power BI
          data/rejected/*.csv             rows removed, with the reason
          data/reports/cleaning_log.md    what was changed and how much

Run (from the project root)
---------------------------
    python python/src/02_data_cleaning.py
"""

from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# 0. Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parents[2]  # project root
RAW_NAME = "dataset_expanded_30k.xlsx"
RAW_FILE = BASE_DIR / "data" / "raw" / RAW_NAME
if not RAW_FILE.exists():
    RAW_FILE = BASE_DIR / RAW_NAME

PROCESSED = BASE_DIR / "data" / "processed"
REJECTED = BASE_DIR / "data" / "rejected"
REPORTS = BASE_DIR / "data" / "reports"
for folder in (PROCESSED, REJECTED, REPORTS):
    folder.mkdir(parents=True, exist_ok=True)

MONEY_TOL = 0.01
TEST_PATTERN = r"TEST|DO NOT USE"
ORIGINAL_ORDER_MAX = 80  # README: ORD00001-ORD00080 are original, rest synthetic

log = []  # (step, action, rows) entries for the cleaning log


def note(step, action, rows=""):
    log.append((step, action, rows))
    print(f"[{step}] {action} {rows}")


def reject(df, name, reason):
    """Save removed rows with the reason so nothing disappears silently."""
    if len(df):
        out = df.copy()
        out.insert(0, "RejectReason", reason)
        out.to_csv(REJECTED / f"{name}.csv", index=False)


# ---------------------------------------------------------------------------
# 1. Load
# ---------------------------------------------------------------------------
print(f"Loading {RAW_FILE.name} ...")
raw = pd.read_excel(RAW_FILE, sheet_name=None)
note("Load", f"{len(raw)} worksheets read from {RAW_FILE.name}")
note("Load", "Sheet1 ignored (exact copy of shipments)", f"{len(raw['Sheet1']):,} rows")

# ---------------------------------------------------------------------------
# 2. Customers (dimension)
# ---------------------------------------------------------------------------
cust = raw["CUST_MASTER"].copy()
is_test = cust.CustomerName.astype(str).str.contains(TEST_PATTERN, case=False)
reject(cust[is_test], "rejected_customers", "Test / dummy account")
cust = cust[~is_test]
note("Customers", "Removed test accounts", f"{is_test.sum()} rows")

region_of_city = dict(zip(raw["cities"].CityName, raw["cities"].RegionName))
cust = cust.merge(raw["Address"], on="AddressID", how="left")
cust["RegionName"] = cust.CityName.map(region_of_city)
cust = cust.rename(columns={"CityName": "City"})[
    ["CustomerID", "CustomerName", "Segment", "AccountManager", "PaymentTerms",
     "Street", "City", "RegionName"]
]
cust["CustomerID"] = cust.CustomerID.astype(int)
note("Customers", "Joined address, city and region; dropped hash_key/source_id",
     f"{len(cust)} customers")

# ---------------------------------------------------------------------------
# 3. Products (dimension)
# ---------------------------------------------------------------------------
prod = raw["products"].copy()

bad_test = prod.apply(lambda r: r.astype(str).str.contains(TEST_PATTERN, case=False).any(), axis=1)
reject(prod[bad_test], "rejected_products_test", "Test / DO NOT USE product")
prod = prod[~bad_test]
note("Products", "Removed test / DO NOT USE products", f"{bad_test.sum()} rows")

# Duplicate names: keep the row that carries a catalogue price
prod = prod.sort_values("UnitPrice", na_position="last")
dup = prod.ProductName.duplicated(keep="first")
reject(prod[dup], "rejected_products_duplicate", "Duplicate ProductName without a price")
prod = prod[~dup].sort_values("ProductCode")
note("Products", "Removed duplicate product names (copies had no price)", f"{dup.sum()} rows")

# Category from the 'category|subcategory' lookup sheet
sub_map = {
    s.split("|")[1].strip().lower(): s.split("|")[0].strip().title()
    for s in raw["subcategories"].CategorySubcategory.dropna()
}
prod["Category"] = prod.SubcategoryName.str.lower().map(sub_map)
prod = prod.rename(columns={"SubcategoryName": "Subcategory",
                            "UnitPrice": "CatalogPrice",
                            "PrimarySupplier": "Supplier"})
prod["IsRetired"] = False

# Retired SKUs that appear in order lines but not in the catalogue are kept
# (they are real sales) and added as 'Retired' products so totals stay complete.
lines_raw = raw["order_line_items"]
retired_names = sorted(set(lines_raw.ProductName) - set(prod.ProductName))
retired = pd.DataFrame({
    "ProductCode": [f"RET-{i:03d}" for i in range(1, len(retired_names) + 1)],
    "ProductName": retired_names,
    "Brand": "Unknown", "Subcategory": "Retired", "Category": "Retired",
    "CatalogPrice": np.nan, "Supplier": "Unknown", "IsRetired": True,
})
prod = pd.concat([prod, retired], ignore_index=True)[
    ["ProductCode", "ProductName", "Brand", "Category", "Subcategory",
     "CatalogPrice", "Supplier", "IsRetired"]
]
note("Products", "Added retired SKUs found in order lines", ", ".join(retired_names))
note("Products", "Final product table", f"{len(prod)} products")

# ---------------------------------------------------------------------------
# 4. Order line items (fact) - recompute money columns
# ---------------------------------------------------------------------------
li = lines_raw.copy()
li["ProductCode"] = li.ProductName.map(dict(zip(prod.ProductName, prod.ProductCode)))
li["GrossAmount"] = (li.Quantity * li.UnitPrice).round(2)
li["DiscountAmount"] = (li.GrossAmount * li.DiscountPct).round(2)
li["NetAmount"] = (li.GrossAmount - li.DiscountAmount).round(2)
li["CostAmount"] = (li.Quantity * li.UnitCost).round(2)
li["GrossProfit"] = (li.NetAmount - li.CostAmount).round(2)

catalog = dict(zip(prod.ProductName, prod.CatalogPrice))
cat_price = li.ProductName.map(catalog)
li["IsOffCatalogPrice"] = cat_price.notna() & ((li.UnitPrice - cat_price).abs() > MONEY_TOL)
li["IsRetiredSKU"] = li.ProductName.isin(retired_names)

note("Order lines", "Recalculated NetAmount = Qty x UnitPrice x (1 - DiscountPct)",
     f"{(li.DiscountPct > 0).sum():,} discounted lines corrected")
note("Order lines", "Revenue correction (raw LineTotal - NetAmount)",
     f"{li.LineTotal.sum() - li.NetAmount.sum():,.2f}")
note("Order lines", "Flagged off-catalogue prices (kept: actual price paid)",
     f"{li.IsOffCatalogPrice.sum():,} lines")
note("Order lines", "Flagged retired SKUs (kept)", f"{li.IsRetiredSKU.sum():,} lines")

order_items = li[["LineID", "OrderID", "ProductCode", "ProductName", "Quantity",
                  "UnitPrice", "UnitCost", "DiscountPct", "GrossAmount",
                  "DiscountAmount", "NetAmount", "CostAmount", "GrossProfit",
                  "IsOffCatalogPrice", "IsRetiredSKU"]]

# ---------------------------------------------------------------------------
# 5. Shipments - remove near-duplicates
# ---------------------------------------------------------------------------
ship = raw["shipments"].copy()
ship["ShipDate"] = pd.to_datetime(ship.ShipDate)
ship["DeliveryDate"] = pd.to_datetime(ship.DeliveryDate)
ship = ship.sort_values(["OrderID", "ShipDate", "ShipmentID"])
prev = ship.groupby("OrderID")[["ShipMode", "ShipDate"]].shift()
near_dup = (ship.ShipMode == prev.ShipMode) & ((ship.ShipDate - prev.ShipDate).dt.days == 1)
reject(ship[near_dup], "rejected_shipments_near_duplicate",
       "Same order and ship mode as an earlier shipment, ShipDate +1 day")
ship = ship[~near_dup]
note("Shipments", "Removed near-duplicate shipments (kept the earliest)", f"{near_dup.sum():,} rows")
assert ship.OrderID.is_unique, "More than one shipment per order remains"

# ---------------------------------------------------------------------------
# 6. Invoices and payments
# ---------------------------------------------------------------------------
inv = raw["INVOICES"].copy()
inv["InvoiceDate"] = pd.to_datetime(inv.InvoiceDate)
pay = raw["payments"].copy()
pay["PayDate"] = pd.to_datetime(pay.PayDate)

# Mark payments that push an invoice above its amount as excess (data error)
future = pay.PayDate > pd.Timestamp.today().normalize()
note("Payments", "Payments dated in the future (synthetic data artefact, kept and flagged)",
     f"{future.sum():,} payments, latest {pay.PayDate.max():%Y-%m-%d}")
pay["IsFutureDated"] = future

pay = pay.merge(inv[["InvoiceID", "Amount"]].rename(columns={"Amount": "InvoiceAmount"}),
                on="InvoiceID", how="left")
pay = pay.sort_values(["InvoiceID", "PayDate", "PaymentID"])
paid_before = pay.groupby("InvoiceID").Amount.cumsum() - pay.Amount
pay["IsExcessPayment"] = paid_before >= pay.InvoiceAmount - MONEY_TOL
pay["ValidAmount"] = np.where(pay.IsExcessPayment, 0.0, pay.Amount)
note("Payments", "Flagged excess (duplicate half) payments - excluded from collections",
     f"{pay.IsExcessPayment.sum():,} payments, {pay.loc[pay.IsExcessPayment, 'Amount'].sum():,.2f}")

agg = pay.groupby("InvoiceID").agg(AmountPaid=("ValidAmount", "sum"),
                                   LastPayDate=("PayDate", "max"))
inv = inv.merge(agg, on="InvoiceID", how="left")
inv["AmountPaid"] = inv.AmountPaid.fillna(0).round(2)
inv["Outstanding"] = (inv.Amount - inv.AmountPaid).clip(lower=0).round(2)
inv["PaymentStatus"] = np.select(
    [inv.AmountPaid <= 0, inv.Outstanding <= MONEY_TOL],
    ["Unpaid", "Paid"], default="Part-paid")
inv["DaysToPay"] = (inv.LastPayDate - inv.InvoiceDate).dt.days
inv = inv.rename(columns={"Amount": "InvoiceAmount"})
note("Invoices", "Payment status", inv.PaymentStatus.value_counts().to_dict())
note("Invoices", "Note: InvoiceAmount is the gross amount billed in the source and is kept as recorded", "")

invoices = inv[["InvoiceID", "OrderID", "InvoiceDate", "InvoiceAmount", "AmountPaid",
                "Outstanding", "PaymentStatus", "LastPayDate", "DaysToPay"]]
payments = pay[["PaymentID", "InvoiceID", "PayDate", "Amount", "IsExcessPayment",
                "IsFutureDated"]]

# ---------------------------------------------------------------------------
# 7. Orders (fact) - stack both years, add customer key and order measures
# ---------------------------------------------------------------------------
o25, o26 = raw["ORDERS_2025"], raw["ORDERS_2026"]
orders = pd.concat([o25, o26], ignore_index=True)
assert orders.OrderID.is_unique
note("Orders", "Stacked ORDERS_2025 and ORDERS_2026", f"{len(o25):,} + {len(o26):,} = {len(orders):,}")

orders["OrderDateTime"] = pd.to_datetime(orders.OrderDate)
orders["OrderDate"] = orders.OrderDateTime.dt.normalize()
orders["CustomerID"] = orders.CustomerName.map(dict(zip(cust.CustomerName, cust.CustomerID)))
orders["Channel"] = "Channel " + orders.OrderChannel.astype(int).astype(str)
orders["IsOriginalData"] = orders.OrderID.str[3:].astype(int) <= ORIGINAL_ORDER_MAX

line_agg = li.groupby("OrderID").agg(
    LineCount=("LineID", "count"), Units=("Quantity", "sum"),
    GrossAmount=("GrossAmount", "sum"), DiscountAmount=("DiscountAmount", "sum"),
    NetRevenue=("NetAmount", "sum"), CostAmount=("CostAmount", "sum"),
    GrossProfit=("GrossProfit", "sum"))
orders = orders.merge(line_agg.round(2), on="OrderID", how="left")
gap = (orders.OrderTotal - orders.GrossAmount).abs() > MONEY_TOL
note("Orders", "Raw OrderTotal equals sum of gross line amounts", f"{(~gap).sum():,} of {len(orders):,}")

orders = orders.merge(ship[["OrderID", "ShipmentID", "ShipMode", "ShipDate", "DeliveryDate"]],
                      on="OrderID", how="left")
orders["DaysToShip"] = (orders.ShipDate - orders.OrderDate).dt.days
orders["DeliveryDays"] = (orders.DeliveryDate - orders.ShipDate).dt.days
orders["OrderToDeliveryDays"] = (orders.DeliveryDate - orders.OrderDate).dt.days

dropped = ["LegacyRef", "SourceFile", "OrderNotes", "GiftMessage", "OrderChannel", "OrderTotal"]
note("Orders", "Dropped non-analytical columns", ", ".join(dropped))
orders = orders[["OrderID", "CustomerID", "OrderDate", "OrderDateTime", "CustomerCity",
                 "RegionName", "ShipToCity", "BillToCity", "Channel", "Status", "Priority",
                 "LineCount", "Units", "GrossAmount", "DiscountAmount", "NetRevenue",
                 "CostAmount", "GrossProfit", "ShipmentID", "ShipMode", "ShipDate",
                 "DeliveryDate", "DaysToShip", "DeliveryDays", "OrderToDeliveryDays",
                 "IsOriginalData"]]
assert orders.CustomerID.notna().all(), "Order with unknown customer"

# ---------------------------------------------------------------------------
# 8. Sales targets, inventory, calendar
# ---------------------------------------------------------------------------
targets = raw["sales_targets"].rename(columns={"Period": "Month"}).copy()
targets["MonthStart"] = pd.to_datetime(targets.Month + "-01")
targets = targets[["MonthStart", "Month", "TargetRevenue"]]
note("Targets", "Months without a target left missing (2025-01, 2025-08)", f"{len(targets)} months")

inv_raw = raw["inventory"].dropna(subset=["ProductName"])
inv_raw = inv_raw.loc[:, ~inv_raw.columns.astype(str).str.startswith("Unnamed")]
inventory = inv_raw.melt(id_vars="ProductName", var_name="Month", value_name="InventoryUnits")
inventory["MonthStart"] = pd.to_datetime(inventory.Month + "-01")
inventory["ProductCode"] = inventory.ProductName.map(dict(zip(prod.ProductName, prod.ProductCode)))
inventory = inventory[["ProductCode", "ProductName", "MonthStart", "Month", "InventoryUnits"]]
note("Inventory", "Removed blank rows/column; reshaped wide -> long",
     f"{inv_raw.shape[0]} products x 12 months = {len(inventory)} rows")

dates = pd.date_range(orders.OrderDate.min().replace(month=1, day=1),
                      max(orders.OrderDate.max(), orders.DeliveryDate.max(),
                          inv["LastPayDate"].max()).replace(month=12, day=31))
calendar = pd.DataFrame({"Date": dates})
calendar["Year"] = calendar.Date.dt.year
calendar["Quarter"] = "Q" + calendar.Date.dt.quarter.astype(str)
calendar["MonthNumber"] = calendar.Date.dt.month
calendar["MonthName"] = calendar.Date.dt.strftime("%b")
calendar["YearMonth"] = calendar.Date.dt.strftime("%Y-%m")
calendar["MonthStart"] = calendar.Date.dt.to_period("M").dt.to_timestamp()
calendar["WeekdayNumber"] = calendar.Date.dt.weekday + 1
calendar["Weekday"] = calendar.Date.dt.strftime("%a")
note("Calendar", "Date table built", f"{calendar.Date.min():%Y-%m-%d} to {calendar.Date.max():%Y-%m-%d}")

# ---------------------------------------------------------------------------
# 9. Final checks and save
# ---------------------------------------------------------------------------
assert order_items.OrderID.isin(orders.OrderID).all()
assert order_items.ProductCode.notna().all()
assert invoices.OrderID.isin(orders.OrderID).all()
assert abs(order_items.NetAmount.sum() - orders.NetRevenue.sum()) < 1

tables = {
    "customers": cust, "products": prod, "orders": orders,
    "order_items": order_items, "shipments": ship, "invoices": invoices,
    "payments": payments, "sales_targets": targets, "inventory": inventory,
    "calendar": calendar,
}
for name, df in tables.items():
    df = df.copy()
    # Write dates as YYYY-MM-DD, but keep the time of day on OrderDateTime
    for col in df.select_dtypes(include="datetime").columns:
        fmt = "%Y-%m-%d %H:%M:%S" if col == "OrderDateTime" else "%Y-%m-%d"
        df[col] = df[col].dt.strftime(fmt)
    df.to_csv(PROCESSED / f"{name}.csv", index=False)
    note("Save", f"data/processed/{name}.csv", f"{len(df):,} rows x {df.shape[1]} cols")

# Cleaning log (Markdown) for the methodology chapter
summary = [
    "# Data Cleaning Log",
    "",
    f"Source: `{RAW_FILE.name}`. Script: `python/src/02_data_cleaning.py`.",
    "",
    "Decisions: revenue is net of discount; region = customer's region; "
    "channel codes kept as 'Channel 10/20/30/40'.",
    "",
    "## Headline figures after cleaning",
    "",
    f"- Orders: {len(orders):,} ({orders.OrderDate.min():%d %b %Y} to {orders.OrderDate.max():%d %b %Y})",
    f"- Customers: {len(cust):,}; products: {len(prod):,} (incl. {len(retired_names)} retired)",
    f"- Gross sales (raw, before discount): {orders.GrossAmount.sum():,.2f}",
    f"- Net revenue (after discount): {orders.NetRevenue.sum():,.2f}",
    f"- Gross profit: {orders.GrossProfit.sum():,.2f}",
    f"- Original vs synthetic orders: {orders.IsOriginalData.sum():,} original, "
    f"{(~orders.IsOriginalData).sum():,} synthetic",
    "",
    "## Steps",
    "",
    "| Step | Action | Rows / detail |",
    "|---|---|---|",
] + [f"| {s} | {a} | {r} |" for s, a, r in log]
(REPORTS / "cleaning_log.md").write_text("\n".join(summary), encoding="utf-8")
print("\nDone. Clean tables in data/processed/, removed rows in data/rejected/, "
      "log in data/reports/cleaning_log.md")
