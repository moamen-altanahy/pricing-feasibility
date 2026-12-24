"""Tiny database layer: Postgres in production, SQLite for local dev and tests.

The same SQL is written with `?` placeholders; on Postgres they are rewritten to `%s`.
Every query returns plain dicts so the logic layer never touches a driver object.
"""
import os
import sqlite3


class Database:
    def __init__(self, url=None, sqlite_path=None):
        self.url = url if url is not None else os.environ.get("DATABASE_URL", "")
        self.pg = self.url.startswith(("postgres://", "postgresql://"))
        self.sqlite_path = sqlite_path or os.environ.get("SQLITE_PATH", "pricing.db")

    def _connect(self):
        if self.pg:
            import psycopg
            from psycopg.rows import dict_row

            return psycopg.connect(self.url, row_factory=dict_row, connect_timeout=15)
        con = sqlite3.connect(self.sqlite_path)
        con.row_factory = sqlite3.Row
        return con

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.pg else sql

    def query(self, sql, params=()):
        con = self._connect()
        try:
            cur = con.cursor()
            cur.execute(self._sql(sql), params)
            return [dict(row) for row in cur.fetchall()]
        finally:
            con.close()

    def execute(self, sql, params=()):
        con = self._connect()
        try:
            cur = con.cursor()
            cur.execute(self._sql(sql), params)
            con.commit()
        finally:
            con.close()

    def executemany(self, sql, rows):
        rows = list(rows)
        if not rows:
            return
        con = self._connect()
        try:
            cur = con.cursor()
            cur.executemany(self._sql(sql), rows)
            con.commit()
        finally:
            con.close()


SCHEMA = [
    """CREATE TABLE IF NOT EXISTS audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL,
        action TEXT NOT NULL,
        request_id TEXT,
        detail TEXT
    )""",
    """CREATE TABLE IF NOT EXISTS prices (
        month TEXT NOT NULL,
        commodity TEXT NOT NULL,
        price DECIMAL(14,4) NOT NULL,
        unit TEXT,
        PRIMARY KEY (month, commodity)
    )""",
    """CREATE TABLE IF NOT EXISTS scenarios (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        recipe_id TEXT NOT NULL,
        month TEXT NOT NULL,
        margin DECIMAL(6,2) NOT NULL,
        wage DECIMAL(10,4) NOT NULL,
        tariff DECIMAL(10,4) NOT NULL,
        packaging DECIMAL(10,4) NOT NULL,
        fixed_cost DECIMAL(14,2) NOT NULL,
        volume INTEGER NOT NULL,
        unit_cost DECIMAL(14,4),
        price_unit DECIMAL(14,4),
        breakeven_units INTEGER,
        headroom DECIMAL(8,2),
        verdict TEXT,
        created_at TEXT NOT NULL
    )""",
    "CREATE INDEX IF NOT EXISTS idx_scenarios_recipe ON scenarios(recipe_id, month)",
    "CREATE INDEX IF NOT EXISTS idx_scenarios_verdict ON scenarios(verdict)",
    "CREATE INDEX IF NOT EXISTS idx_prices_commodity ON prices(commodity)",
]


def _for_dialect(statement, pg):
    """The same schema in each dialect: SQLite spells an auto number AUTOINCREMENT, Postgres SERIAL.

    The first version of this file shipped the SQLite spelling to a Postgres deployment, so creating
    the schema raised 'syntax error at or near AUTOINCREMENT' on every cold start and the app died at
    startup. Nothing else in the schema differs between the two.
    """
    if pg:
        return statement.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
    return statement


def init_db(db):
    for statement in SCHEMA:
        db.execute(_for_dialect(statement, getattr(db, "pg", False)))
