"""Export the pricing model's star schema from the database, as CSV a BI tool can load.

The prices are already in the database (app/seed.py loads the World Bank series into it); this writes
them out as a star: a fact per commodity-month price, a fact per saved scenario, and the dimensions
you filter by. Nothing here is typed by hand.

    python -m scripts.export_star            # writes data/star/
    python -m scripts.export_star --out /tmp/star
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # so `python scripts/export_star.py` works as well as -m
    sys.path.insert(0, str(ROOT))

from app.db import Database  # noqa: E402

DEFAULT_OUT = ROOT / "data" / "star"

# Dimensions first, then the facts that point at them. Each dimension is written from what the
# facts reference, so the model never carries a key with no row behind it.
FILES: list[tuple[str, str]] = [
    ("dim_date", """
        SELECT d AS date_key,
               CAST(NULLIF(SUBSTR(d, 1, 4), '') AS INTEGER) AS year,
               CAST(NULLIF(SUBSTR(d, 6, 2), '') AS INTEGER) AS month_num
        FROM (SELECT month AS d FROM prices UNION SELECT month FROM scenarios) AS dates
        ORDER BY 1
    """),
    ("dim_commodity", "SELECT DISTINCT commodity, unit FROM prices ORDER BY commodity"),
    ("dim_recipe", "SELECT DISTINCT recipe_id FROM scenarios ORDER BY recipe_id"),
    ("fact_price", """
        SELECT month AS date_key, commodity, price, unit FROM prices ORDER BY month, commodity
    """),
    ("fact_scenario", """
        SELECT id AS scenario_id, name, recipe_id, month AS date_key, margin, wage, tariff,
               packaging, fixed_cost, volume, unit_cost, price_unit, breakeven_units, headroom, verdict
        FROM scenarios ORDER BY month, id
    """),
]

# A table that happens to be empty still gets its header, so a BI tool sees the columns.
EMPTY_HEADERS = {
    "fact_scenario": ["scenario_id", "name", "recipe_id", "date_key", "margin", "wage", "tariff",
                      "packaging", "fixed_cost", "volume", "unit_cost", "price_unit",
                      "breakeven_units", "headroom", "verdict"],
    "dim_recipe": ["recipe_id"],
}


def _cell(value):
    """A driver can hand back bytes on a database whose encoding it cannot read; CSV needs text."""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def export(db: Database, out: Path) -> dict:
    """Write every file above and return the row count written for each."""
    out.mkdir(parents=True, exist_ok=True)
    counts: dict[str, int] = {}
    for name, sql in FILES:
        rows = db.query(sql)
        with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            if rows:
                writer.writerow(list(rows[0].keys()))
                for row in rows:
                    writer.writerow([_cell(row[k]) for k in rows[0].keys()])
            elif name in EMPTY_HEADERS:
                writer.writerow(EMPTY_HEADERS[name])
        counts[name] = len(rows)
    return counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export the pricing star schema as CSV")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args(argv)
    counts = export(Database(), Path(args.out))
    for name, n in counts.items():
        print(f"{name}: {n} rows")
    if not counts.get("fact_price"):
        print("no prices: the database is empty", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
