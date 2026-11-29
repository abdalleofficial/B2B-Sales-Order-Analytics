# B2B Sales & Order Management Dataset

## Dataset Source

- **Dataset name:** B2B Sales & Order Management Dataset (Expanded 30K Orders)
- **GitHub repository:** https://github.com/abdiawad/B2B_Sales_Order_Management_Dataset
- **Repository owner:** abdiawad
- **Dataset file:** `dataset_30k.xlsx`
- **Dataset file link:** https://github.com/abdiawad/B2B_Sales_Order_Management_Dataset/blob/main/dataset_30k.xlsx
- **Format:** Microsoft Excel (`.xlsx`)

## Dataset Description

This workbook contains B2B sales and order-management data covering orders, customers, products, invoices, payments, shipments, inventory, marketing campaigns, and sales targets.

The workbook contains **24 worksheets** and **30,080 order records** across the two annual order sheets:

- `ORDERS_2025`: 16,365 rows
- `ORDERS_2026`: 13,715 rows

## Workbook Contents

| Worksheet | Description |
|---|---|
| `ORDERS_2025` | Order records for 2025 |
| `ORDERS_2026` | Order records for 2026 |
| `dim_order` | List of distinct order IDs |
| `order_line_items` | Order product lines, quantities, prices, costs, discounts, and line totals |
| `CUST_MASTER` | Customer master data and customer segments |
| `customer_contacts` | Customer contact information |
| `Address` | Customer address details |
| `user_details` | User details, credit limits, and phone numbers |
| `products` | Product catalogue and supplier information |
| `subcategories` | Product subcategory reference data |
| `cities` | City and region reference data |
| `regions` | Region reference data |
| `INVOICES` | Invoice header records |
| `invoice_lines` | Invoice product lines and amounts |
| `payments` | Payment transactions |
| `shipments` | Shipment and delivery records |
| `Sheet1` | Duplicate of the `shipments` worksheet |
| `inventory` | Monthly product inventory data for 2025 |
| `CAMPAIGN_LOG` | Marketing campaign activity and spending |
| `campaign_skus` | Campaign-to-product mapping |
| `sales_targets` | Revenue targets by period |
| `exchange_rates` | Exchange-rate reference data |
| `security` | User email and assigned region information |
| `_README` | Dataset provenance, generation notes, and data-quality information |

## Dataset Origin and Provenance

According to the repository documentation and the workbook's `_README` worksheet, the dataset contains a mixture of original records and generated synthetic records. Rows beyond the original ID ranges were generated to expand the dataset while matching the original data distributions.

Therefore, the workbook should be described as a **mixed original-and-synthetic analytical dataset**, not as a fully verified real-world transaction database.

## Data Characteristics and Notes

The source documentation identifies the following characteristics and data-quality issues:

- Some order records are synthetic additions.
- `Sheet1` duplicates the `shipments` worksheet.
- The documented `LineTotal` calculation does not account for `DiscountPct`.
- Some order-line prices differ from catalogue prices.
- Some order lines contain product codes not found in the product catalogue.
- Some shipment records are near-duplicates.
- Some shipped orders have missing delivery dates.
- Some invoices are unpaid or have additional partial-payment records.
- The workbook contains test records labelled `TEST ACCOUNT / DO NOT USE`.

These characteristics should be considered when interpreting the dataset.

## Source Reference

abdiawad. (n.d.). *B2B Sales & Order Management Dataset* [Excel dataset]. GitHub. https://github.com/abdiawad/B2B_Sales_Order_Management_Dataset

