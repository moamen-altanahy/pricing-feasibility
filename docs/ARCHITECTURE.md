# Architecture — Product pricing and feasibility

**What it is.** A costing and feasibility workbench for a small manufacturer. Pick a product and a month; the app
prices its bill of materials from the World Bank's published commodity prices, adds labour, energy, packaging and
overhead, sets a selling price from the margin you ask for, and answers three questions: how many units you must
sell to break even, how far material prices can rise before the margin collapses, and whether the plan is
feasible at all.

**Live.** https://pricing-feasibility.vercel.app · **API docs.** https://pricing-feasibility.vercel.app/docs ·
**Health.** https://pricing-feasibility.vercel.app/api/health ·
**Code.** https://github.com/moamen-altanahy/pricing-feasibility

## Components

| Layer | Technology | Why |
| --- | --- | --- |
| API | FastAPI on Python 3.11 (`app/main.py`) | one small surface, OpenAPI for free, next to the costing rules |
| Costing rules | `app/logic.py`, no HTTP and no database | BOM cost, margin to price, break-even, headroom and sensitivity are pure functions |
| Data | `app/db.py`: Postgres in production, SQLite in tests | the suite runs without a container |
| Hardening | `app/hardening.py` and `app/portfolio_kit.py` | request id, headers, write budget, JSON logs, error sink, status page |
| UI | server-rendered HTML from `app/ui.py`, Arabic RTL | one deploy unit, usable on a phone |
| Hosting | Vercel Python runtime; Neon Postgres through `DATABASE_URL` | the repo is the deployment |

## The costing model

```
material cost per batch = Σ (quantity × published price for that month)
batch cost              = materials + labour + energy + packaging + overhead
price per unit          = unit cost / (1 - target gross margin)
break-even units        = fixed cost per month / (price - variable cost per unit)
headroom                = how far material prices rise before the margin falls to 10% at that price
sensitivity             = cost and margin at -20% / 0 / +20% on every material price
verdict                 = feasible / thin / infeasible, with the reason
```

Prices are the World Bank's published commodity prices for the chosen month; the cost history recomputes the
batch for each of the last 60 months from that month's real prices.

## Data model

| Table | Carries |
| --- | --- |
| `recipes` | a product and its bill of materials (material, quantity per batch) |
| `prices` | published commodity prices by material and month |
| `scenarios` | a saved product, month and assumption set, with the price and break-even the server computed |
| `audit_log` | every scenario written, with actor and request id |
| `error_events` | browser and server errors with the request id |

Invariants: a saved scenario stores the numbers the server computed, never the client's; a material without a
published price for the month is reported as missing rather than costed at zero; the verdict follows from the
computed break-even and headroom.

## Routes

- `GET /` the app, `GET /api/health`, `GET /api/recipes`, `GET /api/analyze`, `GET /api/analyze.csv`
- `GET /api/scenarios`, `POST /api/scenarios`, `DELETE /api/scenarios/{sid}`
- `POST /api/errors`, `GET /api/errors/summary`, `GET /status`

## Where the numbers on the status page come from

CI runs the pipeline and API tests with coverage, runs `tests/e2e_http.py` against the started app, runs the
load test, and `status_report.py` writes `status.json`. The committed file (run of 19 December 2026) records
29 tests with 29 passed **and** 1 failed, and a load block of 200 requests with 200 errors. Neither can be
quoted as a result: the file needs a clean run before its test count and its p95 mean anything.

## Known limits

- The status file contradicts itself (29 passed, 1 failed) and its load block records an error on every request;
  the numbers are reported here as they are, not repaired by hand.
- A restore drill runs (scripts/restore-drill.py) and its report is committed at `docs/restore-drill.json`: 2 tables and 1920 rows matched after restoring a backup into a scratch database.
- The World Bank price series is monthly; a product whose material has no published price for the chosen month
  cannot be costed, and the app says so instead of guessing.
- No staging deployment is live yet: the branch and the Vercel project exist and the deploy is scheduled.

## Audit log (added 22 Dec 2026)

Saving a scenario writes one row to `audit`: the action, the request id that the response carries, and
the new scenario id — no prices, no names. `GET /api/audit` returns the newest rows and is public, so
the Security row on the status page points at something a stranger can open. A refused save (bad
margin, negative cost, validation) writes no row because nothing changed.
