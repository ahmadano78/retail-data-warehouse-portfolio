# Data Model: Retail Sales Warehouse

Names below are generic equivalents of the production objects. Only the main tables are listed.

## Core model

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES_LINE : "sale date"
    DIM_ITEM ||--o{ FACT_SALES_LINE : "item"
    DIM_CHANNEL ||--o{ FACT_SALES_LINE : "till"
    DIM_DATE ||--o{ AGG_SALES : "date"
    DIM_DATE ||--o{ AGG_CUSTOMERS : "date"
    DIM_DATE ||--o{ FACT_STORE_VISITORS : "date"
    DIM_DATE ||--o{ FACT_WEB_VISITORS : "date"
    DIM_DATE ||--o{ FACT_BUDGET : "date"
    FACT_SALES_LINE }o--|| AGG_SALES : "summarised to"
    FACT_SALES_LINE }o--|| AGG_CUSTOMERS : "summarised to"

    FACT_SALES_LINE {
        string company
        date sale_date
        string store_no
        string terminal_no
        int transaction_no
        string line_no
        string item_no
        string sales_type
        string sales_channel
        string business_type
        decimal net_amount
        decimal cost_amount
        decimal discount_amount
        decimal quantity
        decimal volume
        boolean is_return
        string customer_key
    }
    DIM_ITEM {
        string item_no
        string description
        string business_area
        string range_area
        string product_area
        string style
        string price_quality_level
        string item_family
        decimal unit_price
        decimal unit_cost
        decimal unit_volume
    }
    DIM_CHANNEL {
        string terminal_no
        string store_no
        string sales_channel
    }
    DIM_DATE {
        date date
        int week
        int month
        int year
        int fiscal_week
        int fiscal_month
        int fiscal_year
    }
```

## Fact tables

| Table | Grain | Main measures |
|---|---|---|
| `fact_sales_line` | One row per receipt line. One physical table per country. | Net amount, cost, discount, tax, quantity, volume |
| `agg_sales` | Date, country, company, store, channel, sales type, posting group and product hierarchy | Net amount, cost, quantity, volume |
| `agg_customers` | Date, country, till, channel and sales type | Distinct receipts |
| `fact_store_visitors` | Date, country and channel | Store visitors |
| `fact_web_visitors` | Date and country | Web visitors |
| `fact_budget` | Date, country and channel | Goods, food and services sales; customers; visitors; quantity; volume |
| `fact_basket_segment` | Receipt and business area | Net sales, basket value, basket quantity, basket volume, basket cost |
| `fact_item_sales` | Date, country, channel, sales type, business type and item | Net sales, cost, sales at list price, cost at yearly cost, price difference |
| `fact_payment` | Receipt and payment method | Net amount, payment amount, quantity, volume, cost |
| `fact_order_intake` | Web order | Order amount, quantity, assembly |
| `fact_stock_planning` | Item, store and planning period | Expected weekly sales, average weekly sales, actual sales |
| `fact_buyback` | Receipt line linked to a buy-back voucher | Net amount, quantity, cost, voucher amount |

**Adding up customers.** Receipt counts are held by sales type. A receipt with both general merchandise and food appears under each, so counts should be read within a sales type rather than added across them.

## Dimensions

| Dimension | Key attributes |
|---|---|
| Date | Calendar and fiscal day, week, month, quarter and year. The fiscal year starts in September. |
| Item | Business area, range area, product area, item, style, price and quality level, family |
| Sales channel | Store, e-commerce, pop-up |
| Sales type | General merchandise, food, services, non-stock |
| Business type | Retail, business to business |
| Company and store | Legal entity, store |
| Basket segment | Ordered value bands, by country |
| Department | Area of the store |

## Key measures

| Measure | Definition |
|---|---|
| Gross profit | Sales + cost, because cost is stored as a negative value |
| Gross margin % | Gross profit / sales |
| Average ticket | Revenue / customers |
| Conversion rate | Customers / visitors |
| Volume | Quantity × unit volume |
| Sales last year | The same weekday 364 days earlier at day level, or the prior fiscal period at higher levels |
| Sales budget | Goods + food + services budget |
| Price difference | (Quantity × yearly list price) − net sales |
