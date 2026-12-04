# Source of the data

`cmo_prices.csv` is extracted from the **World Bank Commodity Markets "Pink Sheet"** monthly price
history.

- **Publisher:** World Bank, Development Prospects Group
- **File:** *CMO-Historical-Data-Monthly.xlsx*, sheet `Monthly Prices`
- **URL:** <https://thedocs.worldbank.org/en/doc/5d903e848db1d1b83e0ec8f744e55570-0350012021/related/CMO-Historical-Data-Monthly.xlsx>
- **Version:** the workbook states "Updated on January 03, 2025"
- **Retrieved:** 2026-12-04
- **Currency:** US dollars, the units the sheet publishes per commodity

## How the extract was made

```python
df = pd.read_excel("cmo.xlsx", sheet_name="Monthly Prices", header=None)
names = df.iloc[4].tolist()   # commodity names live in row 5
units = df.iloc[5].tolist()   # units live in row 6
body  = df.iloc[6:]           # data starts at row 7, column A holds month codes like 1960M01
```

Only the months from `2015M01` to `2024M12` are kept, and only the 16 series the product recipes
consume. Each row is `month, commodity, price, unit` — 1,920 rows, 16 series, 120 months.

| Commodity (as published) | Unit |
| --- | --- |
| Aluminum | $/mt |
| Copper | $/mt |
| Lead | $/mt |
| Nickel | $/mt |
| Zinc | $/mt |
| Iron ore, cfr spot | $/dmtu |
| Crude oil, Brent | $/bbl |
| Natural gas, US | $/mmbtu |
| Cocoa | $/kg |
| Sugar, world | $/kg |
| Cotton, A Index | $/kg |
| Rubber, TSR20 | $/kg |
| Palm oil | $/mt |
| Maize | $/mt |
| Wheat, US HRW | $/mt |
| Urea | $/mt |

Spot checks against the sheet: Aluminum 2024M12 = 2,541.02 $/mt, Cocoa 2024M12 = 10.3205 $/kg,
Copper 2024M12 = 8,916.32 $/mt.

## What is real and what is an assumption

**Real, from the file:** every commodity price, every month, and therefore every material cost the
app reports, the 60-month cost history, and the sensitivity table.

**An assumption of the study, stated in the app:** the bill of materials. How much aluminium, rubber
or cocoa goes into 1,000 units, the labour hours, the energy per batch, the overhead percentage, the
fixed monthly cost and the planned volume are inputs of the feasibility study, not published
figures. They are in `app/recipes.py` and every one of them is editable in the app, so a reader can
replace them with their own plant's numbers and see the answer change.
