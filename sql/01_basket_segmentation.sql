/*
  Basket segmentation (T-SQL)

  Rolls receipt lines up to receipt + business area, attaches the full basket
  value to every row, and assigns a country-specific value band.

  receipt_row = 1 marks one row per receipt. Filter on it for whole-basket
  analysis; leave it out for business-area analysis.
*/
WITH receipt_area AS (
    SELECT
        country,
        sale_date,
        store_no,
        terminal_no,
        transaction_no,
        business_area,
        SUM(net_amount) AS area_amount,
        SUM(SUM(net_amount)) OVER (
            PARTITION BY country, sale_date, store_no, terminal_no, transaction_no
        ) AS basket_amount,
        SUM(SUM(quantity)) OVER (
            PARTITION BY country, sale_date, store_no, terminal_no, transaction_no
        ) AS basket_quantity,
        ROW_NUMBER() OVER (
            PARTITION BY country, sale_date, store_no, terminal_no, transaction_no
            ORDER BY business_area
        ) AS receipt_row
    FROM sales_line
    WHERE is_return = 0
      AND sales_type = 'General merchandise'
    GROUP BY
        country, sale_date, store_no, terminal_no, transaction_no, business_area
)
SELECT
    r.country,
    b.band_no,
    b.band_name,
    COUNT(*)               AS baskets,
    SUM(r.basket_amount)   AS sales,
    SUM(r.basket_quantity) AS units
FROM receipt_area AS r
INNER JOIN basket_band AS b
    ON  b.country = r.country
    AND r.basket_amount >= b.lower_bound
    AND (b.upper_bound IS NULL OR r.basket_amount < b.upper_bound)
WHERE r.receipt_row = 1
GROUP BY r.country, b.band_no, b.band_name
ORDER BY r.country, b.band_no;
