/*
  FIFO inventory aging (T-SQL)

  Matches total deductions per item against the oldest age band first.
  What is left in each band is the aged stock on hand.

  inventory_movement.quantity is positive for additions and negative for
  deductions. cost_amount carries the same sign.
*/
WITH additions AS (
    SELECT
        m.item_no,
        b.band_no,
        b.band_name,
        SUM(m.quantity) AS received
    FROM inventory_movement AS m
    CROSS JOIN report_parameter AS p
    INNER JOIN age_band AS b
        ON  DATEDIFF(DAY, m.posting_date, p.as_of_date) / 30.0 >= b.min_months
        AND (b.max_months IS NULL
             OR DATEDIFF(DAY, m.posting_date, p.as_of_date) / 30.0 < b.max_months)
    WHERE m.nature = 'Addition'
      AND m.posting_date <= p.as_of_date
    GROUP BY m.item_no, b.band_no, b.band_name
),
item_total AS (
    SELECT
        m.item_no,
        -SUM(CASE WHEN m.nature = 'Deduction' THEN m.quantity ELSE 0 END) AS deducted,
        SUM(m.cost_amount) / NULLIF(SUM(m.quantity), 0)                   AS average_cost
    FROM inventory_movement AS m
    CROSS JOIN report_parameter AS p
    WHERE m.posting_date <= p.as_of_date
    GROUP BY m.item_no
),
running AS (
    SELECT
        a.item_no,
        a.band_no,
        a.band_name,
        a.received,
        t.deducted,
        t.average_cost,
        -- Received in this band and every older one
        SUM(a.received) OVER (
            PARTITION BY a.item_no
            ORDER BY a.band_no DESC
            ROWS UNBOUNDED PRECEDING
        ) AS received_to_here
    FROM additions AS a
    INNER JOIN item_total AS t
        ON t.item_no = a.item_no
),
remaining AS (
    SELECT
        item_no,
        band_no,
        band_name,
        average_cost,
        CASE
            WHEN received_to_here <= deducted THEN 0
            WHEN received_to_here - received >= deducted THEN received
            ELSE received_to_here - deducted
        END AS quantity_on_hand
    FROM running
)
SELECT
    item_no,
    band_no,
    band_name,
    quantity_on_hand,
    quantity_on_hand * average_cost AS value_on_hand
FROM remaining
WHERE quantity_on_hand > 0
ORDER BY item_no, band_no;
