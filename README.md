# Retail Data Warehouse Portfolio

Two production data warehouses I built for an international retail group operating in three countries.

| Project | Business question | Scale |
|---|---|---|
| [Multi-country retail sales warehouse](projects/01-retail-sales-warehouse/README.md) | How are sales, customers, visitors and baskets performing by country, store, channel and product, against budget and last year? | 96 source tables, 160 warehouse objects, 5 OLAP cubes, 85 measures |
| [FIFO inventory aging warehouse](projects/02-inventory-aging-warehouse/README.md) | How old is the stock on hand, and how much money is tied up in each age band? | 5 ERP connections, 8 age bands, 1 OLAP cube |

[`index.html`](index.html) is a one-page visual version of both architectures. Open it in a browser.

Both follow the same path: ERP and file sources, a staging database, a dimensional warehouse, then SQL Server Analysis Services cubes for reporting.

## Technology

- **Sources:** Microsoft Dynamics NAV and Dynamics 365 Business Central, LS Retail point of sale, SQL Server, Excel
- **Warehouse automation:** TimeXtender / Jet Data Manager
- **Storage:** SQL Server staging and warehouse databases
- **Semantic layer:** SQL Server Analysis Services (multidimensional), MDX
- **Languages:** T-SQL, MDX

## Run the logic

The [`sql`](sql) folder holds clean re-implementations of four patterns used in these warehouses. They are written in T-SQL and run against synthetic data on DuckDB, so no SQL Server is needed.

```bash
pip install -r demo/requirements.txt
python demo/run_demo.py
```

The script prints each result and checks the FIFO query against an independent layer-by-layer calculation.

| File | Pattern |
|---|---|
| [`01_basket_segmentation.sql`](sql/01_basket_segmentation.sql) | Receipt-level basket bands from line-level sales |
| [`02_daily_store_kpis.sql`](sql/02_daily_store_kpis.sql) | Customers, average ticket and conversion rate |
| [`03_like_for_like_364.sql`](sql/03_like_for_like_364.sql) | Weekday-aligned comparison with last year |
| [`04_fifo_inventory_aging.sql`](sql/04_fifo_inventory_aging.sql) | Set-based FIFO stock aging and valuation |
| [`fifo_inventory_aging.mdx`](sql/fifo_inventory_aging.mdx) | The same FIFO logic as a cube script |

## Confidentiality

The client is not named. Object names are generic, and the repository contains no client data, credentials, server names, store codes, price bands or original project files. The SQL and MDX were rewritten for this portfolio, and all demo data is synthetic.
