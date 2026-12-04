"""Product recipes and the commodity inputs each one consumes.

Every quantity is expressed per BATCH = 1,000 finished units, in the same unit the
World Bank series is published in ($/mt, $/kg, $/bbl, $/mmbtu), so a batch's
material cost is just quantity x published price.
"""

DEFAULTS = {
    "margin": 25.0,        # target gross margin, % of price
    "wage": 3.5,           # $ per direct labour hour
    "tariff": 0.12,        # $ per kWh
    "packaging": 8.0,      # $ per batch
    "fixed_cost": 12000.0, # $ per month
    "volume": 300000,      # planned units per month
}

RECIPES = [
    {
        "id": "can",
        "name_ar": "عبوة ألمنيوم 330 مل",
        "name_en": "Aluminium beverage can, 330 ml",
        "unit_ar": "لكل 1,000 عبوة",
        "inputs": [
            {"commodity": "Aluminum", "qty": 0.0145},
            {"commodity": "Natural gas, US", "qty": 1.8},
        ],
        "labor_hours": 6.0,
        "energy_kwh": 30.0,
        "packaging": 4.0,
        "overhead_pct": 8.0,
        "fixed_cost": 12000.0,
        "volume": 600000,
        "margin": 25.0,
    },
    {
        "id": "cable",
        "name_ar": "كابل نحاس 2.5 مم²",
        "name_en": "Copper cable 2.5 mm2",
        "unit_ar": "لكل 1,000 متر",
        "inputs": [
            {"commodity": "Copper", "qty": 0.022},
            {"commodity": "Crude oil, Brent", "qty": 0.03},
        ],
        "labor_hours": 8.0,
        "energy_kwh": 40.0,
        "packaging": 12.0,
        "overhead_pct": 10.0,
        "fixed_cost": 9000.0,
        "volume": 200000,
        "margin": 22.0,
    },
    {
        "id": "tire",
        "name_ar": "إطار دراجة",
        "name_en": "Bicycle tire",
        "unit_ar": "لكل 1,000 إطار",
        "inputs": [
            {"commodity": "Rubber, TSR20", "qty": 700.0},
            {"commodity": "Crude oil, Brent", "qty": 5.0},
        ],
        "labor_hours": 40.0,
        "energy_kwh": 120.0,
        "packaging": 25.0,
        "overhead_pct": 12.0,
        "fixed_cost": 15000.0,
        "volume": 17000,
        "margin": 30.0,
    },
    {
        "id": "soap",
        "name_ar": "صابون زيت نخيل 100 غ",
        "name_en": "Palm oil soap bar, 100 g",
        "unit_ar": "لكل 1,000 قطعة",
        "inputs": [
            {"commodity": "Palm oil", "qty": 0.1},
            {"commodity": "Natural gas, US", "qty": 0.5},
        ],
        "labor_hours": 12.0,
        "energy_kwh": 25.0,
        "packaging": 30.0,
        "overhead_pct": 9.0,
        "fixed_cost": 6000.0,
        "volume": 150000,
        "margin": 35.0,
    },
    {
        "id": "chocolate",
        "name_ar": "شوكولاتة 100 غ",
        "name_en": "Chocolate bar, 100 g",
        "unit_ar": "لكل 1,000 قطعة",
        "inputs": [
            {"commodity": "Cocoa", "qty": 30.0},
            {"commodity": "Sugar, world", "qty": 40.0},
        ],
        "labor_hours": 10.0,
        "energy_kwh": 20.0,
        "packaging": 45.0,
        "overhead_pct": 10.0,
        "fixed_cost": 8000.0,
        "volume": 120000,
        "margin": 30.0,
    },
    {
        "id": "rope",
        "name_ar": "حبل قطني",
        "name_en": "Cotton rope",
        "unit_ar": "لكل 1,000 متر",
        "inputs": [
            {"commodity": "Cotton, A Index", "qty": 60.0},
        ],
        "labor_hours": 14.0,
        "energy_kwh": 18.0,
        "packaging": 8.0,
        "overhead_pct": 8.0,
        "fixed_cost": 5000.0,
        "volume": 60000,
        "margin": 28.0,
    },
]

BY_ID = {r["id"]: r for r in RECIPES}


def get(recipe_id):
    return BY_ID.get(recipe_id)
