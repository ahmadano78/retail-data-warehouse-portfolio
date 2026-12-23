# Multi-Country Retail Sales Warehouse

A central warehouse that brings point-of-sale, e-commerce, visitor, budget and pricing data from three countries into one reporting model.

## The problem

Each country ran its own ERP databases, with separate companies for the main store, the food business and smaller-format stores. Visitor counts, budgets and price lists sat outside the ERP, some of them in Excel. Comparing countries meant reconciling different systems, currencies and store setups.

The warehouse gives all three countries the same definitions of sales, customer, channel and fiscal period.

## Scope

| Area | Count |
|---|---|
| Data source connections | 7 |
| ERP database connections | 8 |
| Source tables staged | 96 |
| Warehouse tables | 103 |
| Aggregate tables | 9 |
| Warehouse views | 48 |
| OLAP cubes | 5 |
| Cube dimensions defined | 83 |
| Measures | 85 |

## Architecture

```mermaid
flowchart LR
    subgraph SRC[Sources]
        ERP[ERP and POS databases<br/>3 countries]
        VIS[Visitor counters<br/>and web traffic]
        XLS[Excel budgets<br/>and price lists]
    end
    subgraph STG[Staging database]
        RAW[96 source tables]
    end
    subgraph DWH[Data warehouse]
        LINE[Sales lines<br/>one table per country]
        AGG[Country aggregates]
        UNI[Cross-country tables]
        SEG[Basket and price<br/>analysis tables]
    end
    subgraph OLAP[Analysis Services]
        C1[3 country sales cubes]
        C2[Daily sales report cube]
        C3[Retail performance cube]
    end
    ERP --> RAW
    VIS --> RAW
    XLS --> RAW
    RAW --> LINE
    LINE --> AGG --> UNI
    LINE --> SEG
    LINE --> C1
    UNI --> C2
    UNI --> C3
    SEG --> C3
```

The [data model](data-model.md) describes the tables, their grain and their measures.

## How data moves

1. **Extract.** ERP, visitor and file data is copied to staging. Sales and stock-planning tables load incrementally by date. Smaller tables are reloaded in full.
2. **Build sales lines.** Each country has its own transaction-line table with the same business columns: sales type, channel, product hierarchy, customer key, volume and cost.
3. **Aggregate.** Sales and customer counts are summarised per country.
4. **Unify.** Country aggregates are inserted into shared tables with a country column. These feed the cross-country cubes.
5. **Analyse.** Views build basket, food, pop-up, fulfilment, payment and price analyses, which are saved as tables for reporting.
6. **Process cubes.** The cubes are refreshed from the finished tables.

## Business logic

### Customer count
A customer is one receipt. Transaction numbers repeat across tills, so the key must combine store, till and transaction number. Basket keys also include the date. The basket and unique-customer views exclude returns.

### Sales type and channel
Item posting groups are mapped to four sales types: general merchandise, food, services and non-stock. Till numbers are mapped to channels such as store, e-commerce and pop-up. Every country then reports on the same terms.

### Basket segmentation
Line-level sales are rolled up to the receipt with window functions, then placed in an ordered value band. Bands differ by country because currencies and price levels differ. The table keeps one row per business area within a receipt and flags the first row, so it supports both product-area and whole-basket analysis without double counting.

See [`01_basket_segmentation.sql`](../../sql/01_basket_segmentation.sql).

### Conversion rate
Conversion is customers divided by visitors. The daily sales report cube uses store and web visitors together. The retail performance cube uses store visitors only.

See [`02_daily_store_kpis.sql`](../../sql/02_daily_store_kpis.sql).

### Comparison with last year
At day level, the comparison goes back 364 days (52 full weeks), so each weekday is compared with the same weekday. At month and year level, it uses the same period in the previous fiscal year. The fiscal year starts in September.

See [`03_like_for_like_364.sql`](../../sql/03_like_for_like_364.sql).

### Price and margin analysis
Actual sales are compared with the yearly list price and yearly cost of each item. The gap between list value and net sales shows the effect of price changes and promotions. List prices are converted to net of tax using each country's rate.

### Prepaid orders
Some orders are paid at one store and fulfilled by another company in the group. The payment appears as a single deposit line. The payment analysis replaces that line with the value, quantity, volume and cost of the real order, linked by document number.

### Pop-up stores
Pop-ups trade under a parent store's number. Their receipts are identified by till and linked order, reported as their own channel, and removed from the parent store so sales are counted once.

### Fulfilment
Service items on an order show how it was fulfilled: home delivery, click and collect, parcel or cash and carry. Assembly is tracked separately.

## Cubes

| Cube | Purpose | Main measures |
|---|---|---|
| Country sales (one per country) | Item-level sales analysis | Sales, cost, gross profit, gross margin, quantity, volume, customers |
| Daily sales report | Daily view across countries | Revenue, customers, average ticket, visitors, conversion rate |
| Retail performance | Performance against budget and last year | Sales, budget, last year, conversion, basket segments |

## Operations

- The main load runs every morning, with up to 2 retries and a 10-minute wait.
- A lighter package refreshes visitors and the daily sales report several times each morning.
- Email notification is set up for the load.
- The main load took a median of 57 minutes across 688 logged runs. The visitor refresh took a median of 37 seconds.

## What I would change today

- **Use one sales table with a country key.** Separate country tables mean each logic change is made three times.
- **Move mappings into reference tables.** Till-to-channel, basket band and service-item rules belong in data that the business can maintain, not in SQL.
- **Generate dates from the fiscal calendar.** Rolling periods remove the need to update date filters each year.
- **Move to a lakehouse and tabular model.** Microsoft Fabric with a Power BI semantic model would replace staging, cubes and per-country measures with one governed model.
- **Add automated tests.** Row counts, duplicate keys and sales reconciliation to the ERP should run with every load.
