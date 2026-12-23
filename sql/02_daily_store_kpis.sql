/*
  Daily KPIs by country (T-SQL)

  A customer is one receipt. Transaction numbers repeat across tills, so a
  receipt is identified by store + till + transaction number within a date.
  Counting transaction_no alone would undercount.
*/
WITH receipts AS (
    SELECT
        country,
        sale_date,
        store_no,
        terminal_no,
        transaction_no,
        SUM(net_amount) AS receipt_amount
    FROM sales_line
    WHERE is_return = 0
    GROUP BY country, sale_date, store_no, terminal_no, transaction_no
),
daily AS (
    SELECT
        country,
        sale_date,
        COUNT(*)            AS customers,
        SUM(receipt_amount) AS sales
    FROM receipts
    GROUP BY country, sale_date
)
SELECT
    d.country,
    d.sale_date,
    d.sales,
    d.customers,
    v.visitors,
    d.sales / NULLIF(d.customers, 0)          AS average_ticket,
    1.0 * d.customers / NULLIF(v.visitors, 0) AS conversion_rate
FROM daily AS d
LEFT JOIN store_visitors AS v
    ON  v.country = d.country
    AND v.visit_date = d.sale_date
ORDER BY d.country, d.sale_date;
