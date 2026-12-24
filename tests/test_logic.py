import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import logic  # noqa: E402
from app.recipes import get  # noqa: E402

PRICES = {"Aluminum": 2541.02, "Natural gas, US": 3.0229, "Copper": 8916.32,
          "Crude oil, Brent": 73.833, "Rubber, TSR20": 1.9937, "Palm oil": 1189.7321,
          "Cocoa": 10.3205, "Sugar, world": 0.4363, "Cotton, A Index": 1.7624}


def test_material_cost_multiplies_quantity_by_published_price():
    total, lines = logic.material_cost(get("can"), PRICES)
    assert lines[0]["cost"] == pytest.approx(0.0145 * 2541.02)
    assert lines[1]["cost"] == pytest.approx(1.8 * 3.0229)
    assert total == pytest.approx(0.0145 * 2541.02 + 1.8 * 3.0229)


def test_breakdown_adds_labour_energy_packaging_and_overhead():
    c = logic.cost_breakdown(get("can"), PRICES, wage=4.0, tariff=0.10, packaging=5.0)
    assert c["labor"] == pytest.approx(6.0 * 4.0)
    assert c["energy"] == pytest.approx(30.0 * 0.10)
    direct = c["materials"] + c["labor"] + c["energy"] + 5.0
    assert c["overhead"] == pytest.approx(direct * 0.08)
    assert c["total"] == pytest.approx(direct * 1.08)


def test_price_from_margin_puts_margin_on_the_price():
    assert logic.price_from_margin(75.0, 25.0) == pytest.approx(100.0)
    assert logic.margin_at(75.0, logic.price_from_margin(75.0, 40.0)) == pytest.approx(40.0)
    with pytest.raises(ValueError):
        logic.price_from_margin(10.0, 100.0)


def test_breakeven_is_fixed_cost_over_contribution():
    assert logic.breakeven_units(100.0, 70.0, 12000.0) == pytest.approx(400000.0)
    assert logic.breakeven_units(70.0, 100.0, 12000.0) is None


def test_headroom_is_how_far_materials_can_rise_before_the_floor():
    assert logic.headroom_pct(80.0, 60.0, 100.0) == pytest.approx(16.6667, abs=1e-3)
    assert logic.headroom_pct(80.0, 0.0, 100.0) is None


def test_verdict_covers_the_three_outcomes():
    assert logic.verdict(None, 1000, 50)[0] == "infeasible"
    assert logic.verdict(2000, 1000, 50)[0] == "infeasible"
    assert logic.verdict(500, 1000, 5)[0] == "thin"
    assert logic.verdict(880, 1000, 50)[0] == "thin"
    assert logic.verdict(500, 1000, 50)[0] == "feasible"


def test_sensitivity_moves_cost_with_input_prices_and_keeps_price():
    e = logic.evaluate(get("cable"), PRICES, margin_pct=22)
    down, base, up = e["sensitivity"]
    assert down["cost"] < base["cost"] < up["cost"]
    assert down["margin"] > base["margin"] > up["margin"]
    assert base["margin"] == pytest.approx(22.0, abs=1e-6)


def test_evaluate_reports_a_real_verdict_for_every_recipe():
    seen = set()
    for rid in ("can", "cable", "tire", "soap", "chocolate", "rope"):
        e = logic.evaluate(get(rid), PRICES)
        assert e["price_unit"] > 0
        assert e["cost_unit"] < e["price_unit"]
        seen.add(e["verdict"])
    assert seen <= {"feasible", "thin", "infeasible"}


def test_the_real_price_file_loads_with_the_published_values():
    import csv
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "cmo_prices.csv")
    rows = list(csv.DictReader(open(path, encoding="utf-8")))
    assert len({r["commodity"] for r in rows}) == 16
    assert len({r["month"] for r in rows}) == 120
    alu = [r for r in rows if r["commodity"] == "Aluminum" and r["month"] == "2024M12"][0]
    assert float(alu["price"]) == pytest.approx(2541.02)
    cocoa = [r for r in rows if r["commodity"] == "Cocoa" and r["month"] == "2024M12"][0]
    assert float(cocoa["price"]) == pytest.approx(10.3205)


def test_api_serves_the_analysis_and_saves_a_scenario():
    from fastapi.testclient import TestClient

    from app import main, seed

    tmp = tempfile.mkdtemp()
    os.environ["SQLITE_PATH"] = os.path.join(tmp, "test.db")
    os.environ.pop("DATABASE_URL", None)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    seed.run(os.path.join(root, "data", "cmo_prices.csv"))
    c = TestClient(main.app)

    h = c.get("/api/health").json()
    assert h["commodities"] == 16 and h["months"] == 120 and h["last_month"] == "2024M12"

    a = c.get("/api/analyze?recipe=can&month=2024M12&margin=25&volume=600000").json()
    assert a["month"] == "2024M12"
    assert a["cost"]["total"] > 0 and a["price_batch"] > a["cost"]["total"]
    assert len(a["history"]) == 60 and a["history"][-1]["month"] == "2024M12"

    assert c.get("/api/analyze?recipe=can&margin=120").status_code == 400

    saved = c.post("/api/scenarios", json={"name": "خط الأساس", "recipe_id": "can", "month": "2024M12",
                                           "margin": 25, "wage": 3.5, "tariff": 0.12, "packaging": 4,
                                           "fixed_cost": 12000, "volume": 600000})
    assert saved.status_code == 200
    rows = c.get("/api/scenarios").json()["rows"]
    assert len(rows) == 1 and rows[0]["name"] == "خط الأساس"
    assert c.delete("/api/scenarios/" + rows[0]["id"]).status_code == 204
    assert c.get("/api/scenarios").json()["rows"] == []


def test_the_schema_uses_the_right_spelling_for_each_dialect():
    """Postgres has no AUTOINCREMENT, and shipping the SQLite spelling killed the app at startup."""
    from app.db import SCHEMA, _for_dialect

    for statement in SCHEMA:
        pg = _for_dialect(statement, True)
        sq = _for_dialect(statement, False)
        assert "AUTOINCREMENT" not in pg.upper(), pg
        assert "AUTOINCREMENT" in sq.upper() or "AUTOINCREMENT" not in statement.upper(), sq
    assert any("SERIAL PRIMARY KEY" in _for_dialect(s, True) for s in SCHEMA)
