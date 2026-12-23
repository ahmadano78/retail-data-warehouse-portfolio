/*
  Weekday-aligned comparison with last year (T-SQL)

  Retail sales depend heavily on the day of the week. Going back 364 days
  (52 full weeks) compares each day with the same weekday last year.
*/
WITH daily AS (
    SELECT
        country,
        sale_date,
        SUM(net_amount) AS sales
    FROM sales_line
    GROUP BY country, sale_date
)
SELECT
    ty.country,
    ty.sale_date,
    ly.sale_date                                AS last_year_date,
    ty.sales                                    AS sales,
    ly.sales                                    AS sales_last_year,
    (ty.sales - ly.sales) / NULLIF(ly.sales, 0) AS growth
FROM daily AS ty
INNER JOIN daily AS ly
    ON  ly.country = ty.country
    AND ly.sale_date = DATEADD(DAY, -364, ty.sale_date)
ORDER BY ty.country, ty.sale_date;
