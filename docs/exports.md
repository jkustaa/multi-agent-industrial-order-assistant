# Orders and PDF exports

Install ReportLab with `uv add reportlab`. Run the API and Streamlit locally.
GET /v1/orders returns the latest 50 committed orders by default (maximum 100).
The Orders view offers a confirmation PDF. A clear, undecided quote offers
a draft PDF. Both files are generated in memory for up to five lines.
Stored prices, discounts, delivery costs and tax snapshots are reconciled on read.
Customer and product labels are current master data. Long fields are shortened
and the built-in PDF fonts target Finnish and English. Use fictional data only.
The development API exposes addresses to local callers without authentication.

## Mac verification before this change

The attached EML fixture produced EUR 1,120.78 in 209.5 s. A separate Finnish
one-unit request produced EUR 156.12 in 167.6 s. The local operator confirmed it.
SQLite showed one committed order, net goods EUR 85.40, shipping EUR 39.00,
VAT EUR 31.72, 50 units on hand, 3 reserved and 47 available. Integrity check
returned ok and foreign key check returned no rows. Offline tests passed 73
with one opt-in live test skipped.
