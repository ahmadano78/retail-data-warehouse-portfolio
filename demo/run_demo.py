"""Run the T-SQL samples on synthetic data with DuckDB and check the results."""

import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import duckdb
import sqlglot

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
AS_OF = date(2025, 8, 31)

AGE_BANDS = [
    (10, "Under 6 months", 0, 6),
    (20, "6-9 months", 6, 9),
    (30, "9-12 months", 9, 12),
    (40, "12-15 months", 12, 15),
    (50, "15-18 months", 15, 18),
    (60, "18-21 months", 18, 21),
    (70, "21-24 months", 21, 24),
    (80, "Over 24 months", 24, None),
]


def create_sales(con, rng):
    con.execute(
        """CREATE TABLE sales_line (
            country VARCHAR, sale_date DATE, store_no VARCHAR, terminal_no VARCHAR,
            transaction_no INTEGER, business_area VARCHAR, sales_type VARCHAR,
            is_return INTEGER, net_amount DECIMAL(18, 2), quantity INTEGER)"""
    )
    con.execute("CREATE TABLE store_visitors (country VARCHAR, visit_date DATE, visitors INTEGER)")
    con.execute(
        """CREATE TABLE basket_band (
            country VARCHAR, band_no INTEGER, band_name VARCHAR,
            lower_bound DECIMAL(18, 2), upper_bound DECIMAL(18, 2))"""
    )

    lines, visitors = [], []
    this_year = [date(2025, 8, 25) + timedelta(days=i) for i in range(7)]
    days = [d - timedelta(days=364) for d in this_year] + this_year
    for country, price_level in (("Country A", 1), ("Country B", 4)):
        for day in days:
            receipts = 0
            for terminal in ("T01", "T02"):
                # Numbers restart on each till, so they repeat across tills.
                for transaction in range(1, rng.randint(15, 30)):
                    receipts += 1
                    for _ in range(rng.randint(1, 4)):
                        lines.append((
                            country, day, "S1", terminal, transaction,
                            rng.choice(["Living", "Bedroom", "Kitchen"]),
                            "General merchandise", 0,
                            round(rng.uniform(5, 120) * price_level, 2),
                            rng.randint(1, 3),
                        ))
            visitors.append((country, day, receipts * rng.randint(3, 5)))
        bounds = [0, 50, 100, 200, None]
        for i, (low, high) in enumerate(zip(bounds, bounds[1:]), start=1):
            low *= price_level
            high = high * price_level if high else None
            con.execute(
                "INSERT INTO basket_band VALUES (?, ?, ?, ?, ?)",
                [country, i, f"{low}-{high}" if high else f"{low}+", low, high],
            )
    con.executemany("INSERT INTO sales_line VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", lines)
    con.executemany("INSERT INTO store_visitors VALUES (?, ?, ?)", visitors)


def create_inventory(con, rng):
    con.execute(
        """CREATE TABLE inventory_movement (
            item_no VARCHAR, posting_date DATE, nature VARCHAR,
            quantity INTEGER, cost_amount DECIMAL(18, 2))"""
    )
    con.execute("CREATE TABLE report_parameter (as_of_date DATE)")
    con.execute("INSERT INTO report_parameter VALUES (?)", [AS_OF])
    con.execute(
        "CREATE TABLE age_band (band_no INTEGER, band_name VARCHAR, min_months INTEGER, max_months INTEGER)"
    )
    con.executemany("INSERT INTO age_band VALUES (?, ?, ?, ?)", AGE_BANDS)

    # EXAMPLE matches the worked example in the project documentation.
    rows = [
        ("EXAMPLE", AS_OF - timedelta(days=800), "Addition", 40, 400),
        ("EXAMPLE", AS_OF - timedelta(days=400), "Addition", 35, 350),
        ("EXAMPLE", AS_OF - timedelta(days=30), "Addition", 25, 250),
        ("EXAMPLE", AS_OF - timedelta(days=10), "Deduction", -60, -600),
    ]
    for n in range(1, 41):
        item, cost, received = f"ITEM{n:03}", rng.randint(2, 50), 0
        for _ in range(rng.randint(2, 12)):
            quantity = rng.randint(5, 100)
            received += quantity
            day = AS_OF - timedelta(days=rng.randint(0, 1100))
            rows.append((item, day, "Addition", quantity, quantity * cost))
        sold = rng.randint(0, received)
        if sold:
            rows.append((item, AS_OF, "Deduction", -sold, -sold * cost))
    con.executemany("INSERT INTO inventory_movement VALUES (?, ?, ?, ?, ?)", rows)
    return rows


def fifo_by_layer(rows):
    """Independent check: consume individual receipts from the oldest onwards."""
    layers, sold = defaultdict(list), defaultdict(int)
    for item, day, nature, quantity, _ in rows:
        if nature == "Addition":
            layers[item].append((day, quantity))
        else:
            sold[item] -= quantity
    result = defaultdict(int)
    for item, receipts in layers.items():
        to_deduct = sold[item]
        for day, quantity in sorted(receipts):
            used = min(quantity, to_deduct)
            to_deduct -= used
            if quantity > used:
                months = (AS_OF - day).days / 30
                band = next(b for b, _, low, high in AGE_BANDS
                            if months >= low and (high is None or months < high))
                result[item, band] += quantity - used
    return dict(result)


def run(con, file_name):
    source = (SQL_DIR / file_name).read_text(encoding="utf-8")
    return con.sql(sqlglot.transpile(source, read="tsql", write="duckdb")[0])


def main():
    rng = random.Random(7)
    con = duckdb.connect()
    create_sales(con, rng)
    movements = create_inventory(con, rng)

    results = {}
    for path in sorted(SQL_DIR.glob("*.sql")):
        relation = run(con, path.name)
        results[path.name[:2]] = relation.fetchall()
        print(f"\n{path.name}")
        relation.show(max_rows=12)

    # 1. Every basket lands in exactly one band.
    receipts = con.sql(
        "SELECT COUNT(*) FROM (SELECT DISTINCT country, sale_date, store_no, terminal_no, transaction_no FROM sales_line)"
    ).fetchall()[0][0]
    assert sum(row[3] for row in results["01"]) == receipts

    # 2. KPI customers match the receipt count and exceed a naive count.
    assert sum(row[3] for row in results["02"]) == receipts
    naive = con.sql(
        "SELECT SUM(n) FROM (SELECT COUNT(DISTINCT transaction_no) AS n FROM sales_line GROUP BY country, sale_date)"
    ).fetchall()[0][0]
    assert naive < receipts

    # 3. Each day is compared with the same weekday.
    assert len(results["03"]) == 14
    assert all(row[1].weekday() == row[2].weekday() for row in results["03"])

    # 4. The set-based FIFO result equals the layer-by-layer calculation.
    actual = {(row[0], row[1]): row[3] for row in results["04"]}
    assert actual == fifo_by_layer(movements)
    assert {k[1]: v for k, v in actual.items() if k[0] == "EXAMPLE"} == {40: 15, 10: 25}

    print("\nAll checks passed.")


if __name__ == "__main__":
    main()
