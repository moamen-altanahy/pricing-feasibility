"""A real transaction that fails on purpose, so a visitor can see a rollback rather than read about one.

The probe writes a row into the prices table, raises immediately after the insert, rolls back, and
reports the row count before and after. If the rollback did not work the two numbers would differ.
"""

PROBE_MONTH = "1999-01"
PROBE_COMMODITY = "demo-probe"


def rollback_probe(database):
    con = database._connect()
    try:
        cur = con.cursor()

        def count():
            cur.execute(database._sql("SELECT COUNT(*) AS n FROM prices"))
            row = cur.fetchone()
            return row["n"] if isinstance(row, dict) else list(row)[0]

        before = count()
        failed = None
        try:
            cur.execute(
                database._sql("INSERT INTO prices (month, commodity, price, unit) VALUES (?, ?, ?, ?)"),
                (PROBE_MONTH, PROBE_COMMODITY, 1, "kg"),
            )
            raise RuntimeError("the demo fails on purpose, right after the insert")
        except RuntimeError as exc:
            failed = str(exc)
            con.rollback()
        after = count()
        return {
            "table": "prices",
            "before": before,
            "after": after,
            "inserted": False,
            "error": failed,
            "note": "a real transaction: the insert ran, then failed, then rolled back",
        }
    finally:
        con.close()
