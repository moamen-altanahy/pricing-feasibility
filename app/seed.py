"""Load the World Bank monthly commodity prices into the database."""
import csv
import sys

from .db import Database, init_db


def run(csv_path):
    db = Database()
    init_db(db)
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append((row["month"], row["commodity"], float(row["price"]), row["unit"]))
    db.execute("DELETE FROM prices")
    db.executemany("INSERT INTO prices (month, commodity, price, unit) VALUES (?, ?, ?, ?)", rows)
    return len(rows)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "data/cmo_prices.csv"
    n = run(path)
    print(f"seeded {n} monthly prices")
