# تسعير المنتج ودراسة الجدوى — Product Pricing and Feasibility

A costing and feasibility workbench for a small manufacturer. Pick a product and a month; the app
prices its bill of materials from the World Bank's published commodity prices, adds labour, energy,
packaging and overhead, sets the selling price from the margin you ask for, and tells you how many
units you must sell to break even, how much room the price has before the margin collapses, and
whether the plan is feasible.

**Live app:** <https://pricing-feasibility.vercel.app> · **API docs:** <https://pricing-feasibility.vercel.app/docs>

**فيديو عربي (دقيقتان):** [docs/walkthrough-video.mp4](docs/walkthrough-video.mp4) · **دراسة الحالة (عربي/إنجليزي):** [docs/case-study.pdf](docs/case-study.pdf)

**Two-minute Arabic walkthrough:** [docs/walkthrough-video.mp4](docs/walkthrough-video.mp4) · **One-page case study (Arabic + English):** [docs/case-study.pdf](docs/case-study.pdf)

## What it does

| Area | What you get |
| --- | --- |
| Cost per batch | Every material line with the quantity, the published price it was costed at, and the cost; then labour, energy, packaging and overhead, and the total for 1,000 units. |
| Price | Selling price from the target gross margin, per unit and per batch. |
| Break-even | Units per month needed to cover fixed costs, next to the volume you plan. |
| Price headroom | How far material prices can rise before the margin falls to 10% at the quoted price. |
| Sensitivity | Cost and margin if every material price moves -20% / 0 / +20%. |
| Cost history | The batch cost recomputed for each of the last 60 months from that month's real prices. |
| Verdict | Feasible, thin or infeasible, with the reason. |
| Scenarios | Save a scenario (product, month, assumptions); the server recomputes the price and break-even before storing, so the saved numbers are the computed ones. |

## The calculation

```
materials  = sum over inputs of (quantity x published price for the chosen month)
direct     = materials + labour hours x wage + kWh x tariff + packaging
total cost = direct x (1 + overhead %)
price      = total cost / (1 - margin)          margin is a share of the price
break-even = fixed monthly cost / (price - total cost) x 1000 units
headroom   = (price x 0.90 - total cost) / materials x 100     % rise before the 10% floor
verdict    = infeasible if break-even > planned volume
             thin       if break-even > 85% of the plan, or headroom < 10%
             feasible   otherwise
```

Every quantity is per **1,000 finished units**, in the unit the World Bank publishes that commodity
in, so a material line is just quantity x price.

## Data

World Bank Commodity Markets "Pink Sheet", monthly prices, workbook updated 2025-01-03: 16 series
from 2015M01 to 2024M12 (1,920 monthly values). Extraction and the exact commodity names are in
[`data/SOURCE.md`](data/SOURCE.md).

The prices are real. The bill of materials per product is an assumption of the study and every
number in it is editable on the page, so it can be replaced with a real plant's numbers.

## Products in the study

Aluminium beverage can, copper cable 2.5 mm2, bicycle tire, palm oil soap bar, chocolate bar,
cotton rope. At December 2024 prices with the default assumptions, four come out feasible, the
tire comes out thin, and the cotton rope does not break even at the planned volume.

## Architecture

```
browser (Arabic RTL) --> FastAPI (app/main.py) --> app/logic.py   costing, margin, break-even, headroom, verdict
                              |                        |
                              +--> app/db.py ----------+--> Postgres (Neon) / SQLite (tests)
```

`app/logic.py` has no HTTP and no database: costing, pricing, break-even, headroom, sensitivity and
the verdict are pure functions, which is why the tests run without a server.

## Run it locally

```bash
pip install -r requirements.txt
python -m app.seed data/cmo_prices.csv
uvicorn app.main:app --reload
```

## Tests

```bash
pytest -q
```

Ten checks: material cost from quantity x price, overhead applied to direct cost, price from margin
and back, break-even arithmetic and the no-contribution case, the headroom formula, all three
verdict paths, sensitivity direction, every recipe producing a coherent result, the real price file
carrying the published values, and the API serving an analysis and saving a scenario.

## API

| Endpoint | What it returns |
| --- | --- |
| `GET /api/health` | series count, month count, first and last month |
| `GET /api/recipes` | products with their cost, price, break-even and verdict at the latest month |
| `GET /api/analyze?recipe=&month=&margin=&wage=&tariff=&packaging=&fixed=&volume=` | the full calculation, the 60-month cost history, the month list |
| `GET /api/scenarios` · `POST /api/scenarios` · `DELETE /api/scenarios/{id}` | saved scenarios |

## Production status

This deployment reports its own numbers. `GET /status` is a page inside the app that shows the test
count, coverage, the last CI run, a live health probe and the measured p95 response time; the same
numbers are available as JSON at `GET /status.json`. They are written by the CI pipeline from the
test, coverage and load runs and committed back, never typed by hand.

- `GET /health` — dependency check, 200 when everything answers, 503 when one does not; no login.
- `GET /status` — the status page; `GET /status.json` — the raw numbers.
- `POST /api/errors` — browser error reports; `GET /api/errors/summary` — the count and the last few.
- `GET /api/metrics` — requests served, 5xx count and p50/p95/p99 latency for this process since it started (per instance, not fleet-wide).
- `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/RUNBOOK.md`, `docs/CASE-STUDY.md`.
