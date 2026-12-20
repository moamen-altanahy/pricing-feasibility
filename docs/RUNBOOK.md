# Runbook — Pricing and feasibility

## 1. Check the service

```bash
curl -s https://pricing-feasibility.vercel.app/api/health | jq .
curl -s https://pricing-feasibility.vercel.app/api/recipes | jq '.products | length'
```

`/api/health` checks the database and answers 503 when it cannot reach it. `/api/recipes` lists the products and
their bills of materials, which is the fastest way to see that the seed landed.

## 2. Run it locally

```bash
pip install -r requirements.txt
python -m app.seed                    # loads the recipes and the published price series
uvicorn app.main:app --reload         # http://127.0.0.1:8000
```

With `DATABASE_URL` set the same commands write to Postgres instead of SQLite.

## 3. Environment

| Variable | Meaning |
| --- | --- |
| `DATABASE_URL` | Postgres connection string; unset means SQLite |
| `RATE_LIMIT` | writes per client in the rolling window |
| `APP_VERSION` | reported on `/api/health` |

## 4. Tests, the way CI runs them

```bash
python -m app.seed
pytest -q                             # logic, API and ops tests
python tests/e2e_http.py              # end-to-end against a running app
node scripts/load-test.mjs            # 200 requests; read the error count, not only the p95
python status_report.py               # writes status.json from those outputs
```

## 5. Deploy

Push to `main`; Vercel builds with the Python runtime and `DATABASE_URL` comes from the project settings. The
status file is committed by CI.

## 6. Rollback

Revert the commit and push; Vercel redeploys the previous build. Data lives in Postgres and `app/db.py` only
creates tables, so a rollback does not touch it.

## 7. Data refresh

The price series is the World Bank's monthly commodity data, loaded by the seed. A new month means re-running
the seed; the cost history for a product then includes it.

## 8. When something looks wrong

1. `curl -s <base>/api/health | jq .` — the database check.
2. `GET /api/recipes` — a missing product means the seed did not run.
3. `GET /api/analyze?product=...&month=...` — the calculation, with the price each material was costed at.
4. Take `X-Request-ID` from the header and grep the logs for it.
5. Read the load block in `status.json` including its error count before believing its p95.

| Symptom | Likely cause | What to do |
| --- | --- | --- |
| A material line is missing | no published price for that month | the app refuses to cost it at zero; choose another month or add the price |
| Break-even looks impossible | fixed cost or margin set out of range | they are inputs; check them first |
| Saved scenario numbers differ from the screen | the server recomputed with newer rules | expected: the stored row is the server's calculation |
| Status page numbers contradict each other | the committed file came from a bad run | re-run the pipeline; the file is generated |
