# Case study — Product Pricing and Feasibility Study

## The problem

Pricing a product usually starts from a competitor's price and works backwards. The inputs that decide whether it is profitable (commodity cost, waste, delivery) move every month, and the spreadsheet that modelled them once is out of date by the second month.

## The solution

Turns commodity cost series into a pricing decision: cost build-up, break-even, margin at each price point and a sensitivity table for the three inputs that move profit most.

## What was hard

['The break-even and margin calculations have to hold at the boundaries: zero waste, a cost above the price, and a scenario where every unit loses money.', 'The sensitivity table moves three inputs at once, so the model is written once and called with a grid instead of being duplicated per cell.', 'Saved scenarios have to survive a page reload on a host whose filesystem is ephemeral, which is why they live in the database, not in a file.']

## Result

Measured on the deployment itself, from the run the status page links to:

- **29 tests passing** (22 unit/integration, 7 end-to-end), 1 failing.
- **88.7% line coverage**, 88.7% branch coverage, measured by the runner with the exclusions written in the config.
- **60.3 ms p95** over 200 requests at concurrency 10, 200 failed and 0 rate-limited.
- Run 50283954093 on commit e42b111759, 2026-12-18T11:16:38.154378+00:00.

These numbers are written by CI into `status.json` and rendered at `/status`; none of them is typed by hand.

---

Numbers in this case study come from the status page of the live deployment (`/status`), which is written by
the CI pipeline from the real test, coverage and load runs.
