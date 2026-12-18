# Case study — Product Pricing and Feasibility Study

## The problem

Pricing a product usually starts from a competitor's price and works backwards. The inputs that decide whether it is profitable (commodity cost, waste, delivery) move every month, and the spreadsheet that modelled them once is out of date by the second month.

## The solution

Turns commodity cost series into a pricing decision: cost build-up, break-even, margin at each price point and a sensitivity table for the three inputs that move profit most.

## What was hard

['The break-even and margin calculations have to hold at the boundaries: zero waste, a cost above the price, and a scenario where every unit loses money.', 'The sensitivity table moves three inputs at once, so the model is written once and called with a grid instead of being duplicated per cell.', 'Saved scenarios have to survive a page reload on a host whose filesystem is ephemeral, which is why they live in the database, not in a file.']

## Result

A pricing page where the margin, break-even and sensitivity all come from one tested model over the current cost series. The measured test count, coverage and response time are on the live /status page.

---

Numbers in this case study come from the status page of the live deployment (`/status`), which is written by
the CI pipeline from the real test, coverage and load runs.
