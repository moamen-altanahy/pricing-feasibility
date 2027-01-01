"""Pricing and feasibility API."""
import os
import time
import secrets
import csv
import io
import uuid
import json
from datetime import datetime, timezone

from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from . import logic
from . import hardening, recipes
from .db import Database, init_db
from .ui import PAGE
from fastapi.middleware.gzip import GZipMiddleware

app = FastAPI(title="Product pricing and feasibility", version="1.0")


# Fluid CPU is spent on every request that reaches a function. The portfolio and our own monitors
# ask these two endpoints the same question over and over, and the answer is the same for minutes,
# so let the edge answer it instead of waking a function: a cached response is no CPU at all.
_CACHEABLE = ("/api/status", "/api/health")


@app.middleware("http")
async def cache_the_status_answers(request, call_next):
    response = await call_next(request)
    if request.method == "GET" and request.url.path in _CACHEABLE and response.status_code == 200:
        response.headers["Cache-Control"] = "public, s-maxage=300, stale-while-revalidate=600"
    return response

_WRITE_LIMITER = hardening.WindowLimiter(limit=20, window_seconds=3600)
hardening.install(app, write_limiter=_WRITE_LIMITER, write_paths=("/api/scenarios",))
app.add_middleware(GZipMiddleware, minimum_size=600)

# Operations surface (ops/kit_fastapi.py): /health, /status, /status.json and the error sink.
from ops import kit_fastapi as kit  # noqa: E402
from app.demo_probe import rollback_probe  # noqa: E402

def db_check():
    """One check that names the step that failed, so /health says more than "something broke"."""
    try:
        ensure_schema()
    except Exception as exc:  # noqa: BLE001 - the step and its reason are the useful part
        raise RuntimeError("schema step failed: %s" % (str(exc)[:200],))
    try:
        db().query("SELECT COUNT(*) AS n FROM prices")
    except Exception as exc:  # noqa: BLE001
        raise RuntimeError("query step failed: %s" % (str(exc)[:200],))


kit.install(app, app_name="Product Pricing and Feasibility",
            db_check=db_check,
            demo_txn=lambda: rollback_probe(db()))

# The nine-section status page reads one payload: the CI record, the checks this request ran, and
# the axes in docs/axes.json. /status itself is served by the kit above.
from . import status_surface  # noqa: E402

status_surface.install(app, db_check=db_check, app_name="pricing-feasibility")


def db():
    return Database()


# The schema is created on first use, not in a startup hook. A startup hook that raises takes the
# whole app with it: every route answers 500, including /health and /status.json, and the page that
# should explain the outage is the first thing that stops working. Here a failure is remembered and
# reported by /health, and the next request tries again.
_SCHEMA = {"ok": False, "error": None, "at": None}


def ensure_schema():
    if _SCHEMA["ok"]:
        return _SCHEMA
    try:
        init_db(db())
        _SCHEMA.update(ok=True, error=None, at=datetime.now(timezone.utc).isoformat())
    except Exception as exc:  # noqa: BLE001 - the reason is the useful part
        _SCHEMA.update(ok=False, error=str(exc)[:300], at=datetime.now(timezone.utc).isoformat())
        raise
    return _SCHEMA


@app.on_event("startup")
def startup():
    try:
        ensure_schema()
    except Exception:  # noqa: BLE001 - never let the schema kill the process
        pass


@app.get("/api/schema")
def schema_state():
    return dict(_SCHEMA)


@app.get("/", response_class=HTMLResponse)
def index():
    return PAGE


@app.get("/api/health")
def health():
    d = db()
    row = d.query("SELECT COUNT(*) AS n, COUNT(DISTINCT commodity) AS c, COUNT(DISTINCT month) AS m,"
                  " MIN(month) AS first_month, MAX(month) AS last_month FROM prices")[0]
    return {"status": "ok", "rows": int(row["n"]), "commodities": int(row["c"]), "months": int(row["m"]),
            "first_month": row["first_month"], "last_month": row["last_month"]}


# The published price table is a fixed dataset (a handful of commodities over 120 months), and
# reading all of it to draw one page is what put the project over its transfer allowance. It is
# read once per process and reused for a few minutes; a month's prices and the month list are
# derived from the same rows, so a page load costs no query at all once the cache is warm.
_PRICES = {"at": 0.0, "rows": None}
_PRICES_TTL_SECONDS = 300


def all_prices():
    """Every published price, cached per process: one read per TTL instead of one per request."""
    fresh = _PRICES["rows"] is not None and (time.monotonic() - _PRICES["at"]) < _PRICES_TTL_SECONDS
    if not fresh:
        _PRICES["rows"] = db().query("SELECT month, commodity, price FROM prices ORDER BY month")
        _PRICES["at"] = time.monotonic()
    return _PRICES["rows"]


def prices_for(month):
    rows = [r for r in all_prices() if r["month"] == month]
    if not rows:
        raise HTTPException(404, "no prices for that month")
    return {r["commodity"]: float(r["price"]) for r in rows}


def months():
    return sorted({r["month"] for r in all_prices()})


def history(recipe, n=60, **kw):
    """Cost per batch for the last n months, recomputed from the published prices."""
    rows = all_prices()
    by_month = {}
    for r in rows:
        by_month.setdefault(r["month"], {})[r["commodity"]] = float(r["price"])
    out = []
    for m in sorted(by_month)[-n:]:
        p = by_month[m]
        if any(i["commodity"] not in p for i in recipe["inputs"]):
            continue
        c = logic.cost_breakdown(recipe, p, kw.get("wage"), kw.get("tariff"), kw.get("packaging"))
        out.append({"month": m, "cost": c["total"]})
    return out


def analyze(recipe_id, month, margin, wage, tariff, packaging, fixed_cost, volume):
    recipe = recipes.get(recipe_id)
    if recipe is None:
        raise HTTPException(404, "unknown product")
    prices = prices_for(month)
    missing = [i["commodity"] for i in recipe["inputs"] if i["commodity"] not in prices]
    if missing:
        raise HTTPException(400, "missing prices for: " + ", ".join(missing))
    result = logic.evaluate(recipe, prices, margin, wage, tariff, packaging, fixed_cost, volume)
    result["month"] = month
    result["recipe"] = recipe
    result["prices"] = {k: v for k, v in prices.items() if k in {i["commodity"] for i in recipe["inputs"]}}
    return result


@app.get("/api/recipes")
def list_recipes():
    available = months()
    if not available:
        # A deployment whose prices have not been loaded yet is an empty state, not a server error.
        # This used to raise IndexError and answer 500, which is how CI found it.
        return {"month": None, "rows": [],
                "note": "no price data has been loaded for this deployment yet"}
    latest = available[-1]
    prices = prices_for(latest)
    out = []
    for r in recipes.RECIPES:
        if any(i["commodity"] not in prices for i in r["inputs"]):
            continue
        e = logic.evaluate(r, prices)
        out.append({"id": r["id"], "name_ar": r["name_ar"], "name_en": r["name_en"], "unit_ar": r["unit_ar"],
                    "cost_unit": e["cost_unit"], "price_unit": e["price_unit"],
                    "breakeven_units": e["breakeven_units"], "volume": e["volume"],
                    "verdict": e["verdict"], "month": latest})
    return {"month": latest, "rows": out}


@app.get("/api/analyze")
def analyze_route(recipe: str = "can", month: str = "", margin: float = None, wage: float = None,
                  tariff: float = None, packaging: float = None, fixed: float = None, volume: int = None,
                  section: str = ""):
    month = month or months()[-1]
    if margin is not None and not (0 <= margin < 95):
        raise HTTPException(400, "margin must be between 0 and 95")
    if volume is not None and volume <= 0:
        raise HTTPException(400, "volume must be positive")
    if fixed is not None and fixed < 0:
        raise HTTPException(400, "fixed cost cannot be negative")
    result = analyze(recipe, month, margin, wage, tariff, packaging, fixed, volume)
    result["months"] = months()
    result["history"] = history(result["recipe"], 60, wage=wage, tariff=tariff, packaging=packaging)
    result["commodities"] = sorted({i["commodity"] for i in result["recipe"]["inputs"]})
    try:
        return hardening.pick_section(result, section)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


def _csv_response(rows, name, columns=None):
    cols = columns or []
    for r in rows:
        for k in r:
            if k not in cols and not isinstance(r[k], (dict, list)):
                cols.append(k)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c, "") for c in cols])
    return Response("\ufeff" + out.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="%s"' % name})


@app.get("/api/analyze.csv")
def analyze_csv(recipe: str = "can", month: str = "", margin: float = None, wage: float = None,
                tariff: float = None, packaging: float = None, fixed: float = None, volume: int = None):
    r = analyze_route(recipe, month, margin, wage, tariff, packaging, fixed, volume)
    rows = [{"section": "cost", "item": l["commodity"], "quantity": l["qty"], "price": l["price"], "amount": l["cost"]}
            for l in r["cost"]["lines"]]
    for k in ("materials", "labor", "energy", "packaging", "overhead", "total"):
        rows.append({"section": "cost", "item": k, "quantity": "", "price": "", "amount": r["cost"][k]})
    for k in ("month", "price_batch", "price_unit", "cost_unit", "breakeven_units", "volume", "fixed_cost",
              "margin", "headroom", "verdict", "monthly_profit"):
        rows.append({"section": "result", "item": k, "quantity": "", "price": "", "amount": r[k]})
    for s_ in r["sensitivity"]:
        rows.append({"section": "sensitivity", "item": "input prices %+d%%" % s_["shift"], "quantity": "",
                     "price": s_["cost"], "amount": s_["margin"]})
    return _csv_response(rows, "pricing-%s-%s.csv" % (r["recipe"]["id"], r["month"]),
                         ["section", "item", "quantity", "price", "amount"])


class Scenario(BaseModel):
    name: str
    recipe_id: str
    month: str
    margin: float
    wage: float
    tariff: float
    packaging: float
    fixed_cost: float
    volume: int


@app.get("/api/scenarios")
def list_scenarios():
    rows = db().query("SELECT * FROM scenarios ORDER BY created_at DESC LIMIT 50")
    return {"rows": rows}


@app.get("/api/audit")
def audit(limit: int = 25, x_audit_key: str = Header(default="")):
    """The newest audit rows, free of scenario contents.

    Not public: the rows carry request ids and times of real changes. A caller presents AUDIT_KEY in
    the x-audit-key header. With no key configured on the deployment it answers 503 rather than
    quietly going public, and a wrong or missing key is 401.
    """
    key = os.environ.get("AUDIT_KEY", "")
    if not key:
        raise HTTPException(503, "the audit log is not exposed: AUDIT_KEY is not configured on this deployment")
    if not secrets.compare_digest(x_audit_key, key):
        raise HTTPException(401, "audit log requires the x-audit-key header")
    n = max(1, min(int(limit), 100))
    rows = db().query("SELECT id, ts, action, request_id FROM audit ORDER BY id DESC LIMIT ?", (n,))
    return {"count": len(rows), "rows": rows}


@app.post("/api/scenarios")
def save_scenario(s: Scenario, request: Request = None):
    name = s.name.strip()
    if not (1 <= len(name) <= 60):
        raise HTTPException(400, "name must be 1-60 characters")
    if s.volume <= 0:
        raise HTTPException(400, "volume must be positive")
    if not (0 <= s.margin < 95):
        raise HTTPException(400, "margin must be between 0 and 95")
    if s.fixed_cost < 0 or s.wage < 0 or s.tariff < 0 or s.packaging < 0:
        raise HTTPException(400, "costs cannot be negative")
    r = analyze(s.recipe_id, s.month, s.margin, s.wage, s.tariff, s.packaging, s.fixed_cost, s.volume)
    sid = uuid.uuid4().hex[:12]
    db().execute(
        "INSERT INTO scenarios (id, name, recipe_id, month, margin, wage, tariff, packaging, fixed_cost, volume,"
        " unit_cost, price_unit, breakeven_units, headroom, verdict, created_at)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (sid, name, s.recipe_id, s.month, s.margin, s.wage, s.tariff, s.packaging, s.fixed_cost, s.volume,
         round(r["cost_unit"], 4), round(r["price_unit"], 4),
         int(r["breakeven_units"]) if r["breakeven_units"] is not None else None,
         round(r["headroom"], 2) if r["headroom"] is not None else None, r["verdict"],
         datetime.now(timezone.utc).isoformat(timespec="seconds")))
    # One row per saved scenario, with the request id the response carries, so the audit log can be
    # checked from outside rather than taken on trust.
    db().execute("INSERT INTO audit (ts, action, request_id, detail) VALUES (?,?,?,?)",
                 (datetime.now(timezone.utc).isoformat(timespec="seconds"), "POST /api/scenarios",
                  getattr(request.state, "request_id", None) if request else None,
                  json.dumps({"scenario": sid})))
    return {"saved": sid, "verdict": r["verdict"]}


@app.delete("/api/scenarios/{sid}")
def delete_scenario(sid: str):
    db().execute("DELETE FROM scenarios WHERE id = ?", (sid,))
    return Response(status_code=204)
