# The star schema, exported from the database

Written by `scripts/export_star.py`, which reads the same tables the app queries:

    python -m scripts.export_star            # writes data/star/
    python -m scripts.export_star --out /tmp/star

| file | grain | keys |
| --- | --- | --- |
| `fact_price.csv` | one commodity, one month | `date_key` → `dim_date`, `commodity` → `dim_commodity`; the price and its unit |
| `fact_scenario.csv` | one saved scenario | `date_key` → `dim_date`, `recipe_id` → `dim_recipe`; margin, wage, tariff, packaging, fixed cost, volume, the derived unit cost, price, break-even units, headroom and the verdict. Empty until someone saves a scenario, and it carries its header |
| `dim_date.csv` | one month the model touches | `date_key` in the source's `YYYYMmm` form, with its year and month number |
| `dim_commodity.csv` | one commodity | `commodity`, with the unit the series is quoted in |
| `dim_recipe.csv` | one recipe a scenario was built on | `recipe_id` |

In Power BI: `fact_price[commodity]` → `dim_commodity`, `fact_price[date_key]` → `dim_date`,
`fact_scenario[recipe_id]` → `dim_recipe`. A commodity's price path against a scenario's unit cost,
and the margin each price implies, are then one pivot against the same slicers.

Counts from the World Bank commodity series, not a sample: 1,920 monthly prices across 16 commodities
and 120 months.
