# FIFO Inventory Aging Warehouse

A focused warehouse and cube that shows how long stock has been held and what it is worth, using first-in, first-out logic.

## The problem

The ERP records every stock movement and the current balance. It does not directly show which receipts the remaining stock came from. Without that, slow-moving stock is hard to see and provisions are hard to support.

This warehouse matches stock going out against the oldest stock coming in. What remains in each age band is the aged stock on hand.

## Scope

| Area | Count |
|---|---|
| Data sources | 2 (current ERP and previous ERP) |
| ERP database connections | 5 |
| Source tables staged | 19 |
| Warehouse tables | 5 |
| OLAP cubes | 1 |
| Dimensions | 6 |
| Measures | 10 (2 visible, 8 supporting) |

## Architecture

```mermaid
flowchart LR
    subgraph SRC[Sources]
        ERP[Business Central<br/>and NAV companies]
    end
    subgraph STG[Staging database]
        VE[Value entries]
        IT[Items and<br/>product hierarchy]
        CO[Companies]
    end
    subgraph DWH[Data warehouse]
        F[Inventory transactions]
        D1[Item]
        D2[Company]
        D3[Date]
        D4[Age band]
    end
    CUBE[Aging cube<br/>FIFO script]
    ERP --> VE --> F
    ERP --> IT --> D1
    ERP --> CO --> D2
    F --> CUBE
    D1 --> CUBE
    D2 --> CUBE
    D3 --> CUBE
    D4 --> CUBE
```

## Data model

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_INVENTORY : "posting date"
    DIM_ITEM ||--o{ FACT_INVENTORY : "item"
    DIM_COMPANY ||--o{ FACT_INVENTORY : "company"
    DIM_AGE_BAND ||--o{ FACT_INVENTORY : "age band"

    FACT_INVENTORY {
        int entry_no
        string company
        string retail_unit
        string item_no
        date posting_date
        date aging_date
        string nature
        int age_days
        int age_band_id
        decimal invoiced_quantity
        decimal cost_posted_to_gl
    }
    DIM_ITEM {
        string item_no
        string description
        string business_area
        string range_area
        string product_area
        string posting_group
    }
    DIM_AGE_BAND {
        int age_band_id
        string age_band
    }
    DIM_COMPANY {
        string company
    }
    DIM_DATE {
        date date
        int fiscal_month
        int fiscal_tertial
        int fiscal_year
    }
```

The fact grain is one ERP value entry. The date dimension supports calendar and fiscal hierarchies, including tertials (four-month periods). The fiscal year starts in September.

## How FIFO aging works

**1. Classify each movement.** Value entries are marked as an addition or a deduction from their ERP entry type.

**2. Age each movement.** Age is the number of days from posting date to the reporting date, divided by 30 to give months.

**3. Assign an age band.** There are eight bands: under 6 months, then three-month steps up to 24 months, then over 24 months.

**4. Allocate deductions to the oldest band first.** The cube totals all deductions for an item. It uses them against the oldest band, carries the balance to the next band, and continues until nothing is left.

**5. Value what remains.** Remaining quantity is multiplied by the item's average unit cost (cost posted to the general ledger / invoiced quantity).

### Worked example

An item has 100 units received in total and 60 sold.

| Age band | Received | Deducted | Remaining |
|---|---:|---:|---:|
| Over 24 months | 40 | 40 | 0 |
| 12–15 months | 35 | 20 | 15 |
| Under 6 months | 25 | 0 | 25 |
| **Total** | **100** | **60** | **40** |

The 40 units on hand are not all recent: 15 of them are more than a year old.

## Implementation

In production, the allocation runs in the cube as an MDX script. Each band depends on what the older bands have already used, and results are calculated at item level before they are added up. The item-level step matters because surplus deductions on one item must not reduce the stock of another.

- [`fifo_inventory_aging.mdx`](../../sql/fifo_inventory_aging.mdx) shows the cube approach.
- [`04_fifo_inventory_aging.sql`](../../sql/04_fifo_inventory_aging.sql) gives the same result with window functions.

## Operations

- Value entries load incrementally using the ERP row version, so each run reads only new or changed rows.
- The load is scheduled once a day.
- The median run took 19 seconds across 1,395 logged runs. 95% finished in about 5 minutes or less.

## Limits

- Age follows posting date. A transfer or adjustment into stock is treated as new stock.
- Valuation uses average cost, not the cost of each receipt layer.
- If deductions exceed additions, the excess is not shown as negative aged stock. It should be checked separately.

## What I would change today

- **Calculate the allocation in SQL.** A set-based query is easier to test than an MDX script, and the results can be stored.
- **Save month-end snapshots.** Aging is calculated as of the current date, so past positions cannot be reproduced without them.
- **Keep band limits in the age band table.** Changing a band would then need no code change.
- **Serve it from Power BI.** One small semantic model could replace the cube.
