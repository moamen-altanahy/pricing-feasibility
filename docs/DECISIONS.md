# Technical decisions — Pricing and feasibility

Format: what was chosen, what was rejected, why, and what it costs. The file that carries each decision is
named so the reader can check it.

## D-001 — Prices come from a published series, not from a number typed in

**Chosen.** Material prices are the World Bank's monthly commodity prices; a line shows the price it was costed
at.
**Rejected.** A single price per material, or a user-entered price with no provenance.
**Why.** A feasibility study is only as good as its cost inputs; a published monthly series can be checked, and
the cost history over 60 months becomes possible.
**Cost.** A material with no published price for a month cannot be costed, and the app has to say that instead
of filling a zero.

## D-002 — Margin to price, not price to margin

**Chosen.** The user gives a target gross margin and the app derives the price from the unit cost.
**Rejected.** Entering a price and reporting the resulting margin.
**Why.** The question a small manufacturer asks is "what should I charge to keep 30%", not "what is my margin
if I charge 45".
**Cost.** A user who already has a market price has to invert the calculation mentally; the sensitivity view
helps, but it is not the same.

## D-003 — A saved scenario stores the server's numbers

**Chosen.** `POST /api/scenarios` recomputes price and break-even on the server before storing, so the row holds
the computed values.
**Rejected.** Storing the client's numbers with the inputs.
**Why.** A saved scenario is a record of a calculation; if the client computed it, the record can disagree with
the app.
**Cost.** The write does the work twice (once for the screen, once for the save), and a change to the rules
means old scenarios were computed under the old rules, which the record cannot show.

## D-004 — The verdict is derived, with its reason

**Chosen.** Feasible / thin / infeasible is computed from break-even against planned volume and from the
headroom, and the reason is shown.
**Rejected.** A score, or a verdict with no explanation.
**Why.** A verdict that cannot be argued with is a verdict nobody uses; the reason is the useful part.
**Cost.** Three inputs have to be set before the verdict means anything, and the thresholds are a judgement
encoded in code.

## D-005 — One SQL dialect for Postgres and SQLite

**Chosen.** `app/db.py` runs the same `?`-placeholder statements on both engines.
**Rejected.** A Postgres-only test setup.
**Why.** The costing rules are what needs testing, and `pytest` should run with nothing installed.
**Cost.** No engine-specific SQL, and each query is checked on both.

## D-006 — Numbers on the status page come from the run

**Chosen.** `status_report.py` writes `status.json` from the test, e2e and load outputs.
**Rejected.** Numbers typed into the page.
**Why.** A generated file exposes a broken run; a typed number hides it.
**Cost.** The current file exposes one: 29 passed and 1 failed in the same run, and a load block with 200 errors
in 200 requests. Until it is regenerated, the page overstates the project.

## Limits of the free tier

- A restore drill runs and its report is committed: `scripts/restore-drill.py` restores a backup into a scratch database and compares every table's row count; the last run compared 2 tables and 1920 rows and they matched (`docs/restore-drill.json`).
- No staging deployment is live yet: the branch and the Vercel project exist and the deploy is scheduled.
- The load numbers in the committed status file come from a failing run.
