"""The star schema is exported from the database, and its keys hold."""
import csv
from pathlib import Path

from app.db import Database
from scripts.export_star import export


def _read(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_the_export_writes_one_row_per_row_in_the_database(tmp_path):
    db = Database()
    counts = export(db, tmp_path)
    assert counts["fact_price"] == db.query("SELECT COUNT(*) AS n FROM prices")[0]["n"]
    assert counts["fact_scenario"] == db.query("SELECT COUNT(*) AS n FROM scenarios")[0]["n"]
    assert counts["dim_commodity"] == db.query("SELECT COUNT(DISTINCT commodity) AS n FROM prices")[0]["n"]
    assert counts["dim_date"] == db.query("SELECT COUNT(DISTINCT month) AS n FROM prices")[0]["n"]


def test_every_fact_key_has_its_dimension_row(tmp_path):
    export(Database(), tmp_path)
    dates = {r["date_key"] for r in _read(tmp_path / "dim_date.csv")}
    commodities = {r["commodity"] for r in _read(tmp_path / "dim_commodity.csv")}
    prices = _read(tmp_path / "fact_price.csv")
    assert prices, "the price fact is empty"
    assert {r["date_key"] for r in prices} <= dates
    assert {r["commodity"] for r in prices} <= commodities


def test_no_value_came_back_as_a_python_bytes_literal(tmp_path):
    counts = export(Database(), tmp_path)
    for name in counts:
        for row in _read(tmp_path / f"{name}.csv"):
            for value in row.values():
                assert not value.startswith("b'") and not value.startswith('b"'), f"{name}.csv carries {value!r}"


def test_the_committed_files_have_the_columns_the_export_writes(tmp_path):
    counts = export(Database(), tmp_path)
    committed = Path(__file__).resolve().parents[1] / "data" / "star"

    def header(file):
        with open(file, newline="", encoding="utf-8") as fh:
            return next(csv.reader(fh))

    for name in counts:
        assert header(committed / f"{name}.csv") == header(tmp_path / f"{name}.csv"), f"data/star/{name}.csv has the wrong columns"
