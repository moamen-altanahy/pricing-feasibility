"""Pricing and feasibility engine. Pure functions: no HTTP, no database.

All money is per BATCH = 1,000 finished units, matching the recipes.
"""

MARGIN_FLOOR = 10.0  # a price is only sustainable if the margin holds at least this


def material_cost(recipe, prices):
    """prices: {commodity: price}. Returns (total, lines). Missing prices raise KeyError."""
    total = 0.0
    lines = []
    for inp in recipe["inputs"]:
        price = float(prices[inp["commodity"]])
        amount = inp["qty"] * price
        total += amount
        lines.append({"commodity": inp["commodity"], "qty": inp["qty"], "price": price, "cost": amount})
    return total, lines


def cost_breakdown(recipe, prices, wage=None, tariff=None, packaging=None):
    wage = recipe.get("wage") if wage is None else wage
    wage = 3.5 if wage is None else float(wage)
    tariff = 0.12 if tariff is None else float(tariff)
    packaging = recipe["packaging"] if packaging is None else float(packaging)
    materials, lines = material_cost(recipe, prices)
    labor = float(recipe["labor_hours"]) * wage
    energy = float(recipe["energy_kwh"]) * tariff
    direct = materials + labor + energy + packaging
    overhead = direct * float(recipe["overhead_pct"]) / 100.0
    return {
        "materials": materials,
        "labor": labor,
        "energy": energy,
        "packaging": packaging,
        "overhead": overhead,
        "total": direct + overhead,
        "lines": lines,
    }


def price_from_margin(cost, margin_pct):
    """Gross margin is a share of the selling price, so price = cost / (1 - margin)."""
    margin_pct = float(margin_pct)
    if margin_pct >= 100:
        raise ValueError("margin must be below 100%")
    return cost / (1.0 - margin_pct / 100.0)


def margin_at(cost, price):
    if price <= 0:
        return None
    return (price - cost) / price * 100.0


def breakeven_units(price_batch, variable_batch, fixed_month):
    """Units per month at which contribution covers fixed costs. None if price cannot cover variable cost."""
    contribution = price_batch - variable_batch
    if contribution <= 0:
        return None
    return fixed_month / contribution * 1000.0


def headroom_pct(cost_total, materials, price_batch, floor=MARGIN_FLOOR):
    """How far material prices can rise, in %, before the margin falls to `floor` at the current price."""
    if materials <= 0:
        return None
    max_cost = price_batch * (1.0 - floor / 100.0)
    return (max_cost - cost_total) / materials * 100.0


def sensitivity(recipe, prices, margin_pct, wage, tariff, packaging, price_batch):
    """Margin at the quoted price if every material price moves by -20% / 0 / +20%."""
    out = []
    for shift in (-20, 0, 20):
        scaled = {k: float(v) * (1 + shift / 100.0) for k, v in prices.items()}
        c = cost_breakdown(recipe, scaled, wage, tariff, packaging)
        out.append({"shift": shift, "cost": c["total"], "margin": margin_at(c["total"], price_batch)})
    return out


def verdict(breakeven, volume, headroom):
    """Three-way call: can the plan carry the fixed cost, and can it survive an input shock?"""
    if breakeven is None:
        return "infeasible", "السعر لا يغطي التكلفة المتغيرة"
    if breakeven > volume:
        return "infeasible", "حجم التعادل أكبر من الحجم المخطط"
    if headroom is None or headroom < 10:
        return "thin", "هامش ضيق: ارتفاع بسيط في أسعار المدخلات يمحو الربح"
    if breakeven > volume * 0.85:
        return "thin", "حجم التعادل قريب جداً من الحجم المخطط"
    return "feasible", "الحجم المخطط يغطي التعادل ولدى السعر متسع لارتفاع المدخلات"


def evaluate(recipe, prices, margin_pct=None, wage=None, tariff=None, packaging=None,
             fixed_cost=None, volume=None):
    """The whole calculation for one product, one month, one set of assumptions."""
    margin_pct = recipe.get("margin", 25.0) if margin_pct is None else float(margin_pct)
    fixed_cost = recipe.get("fixed_cost", 12000.0) if fixed_cost is None else float(fixed_cost)
    volume = recipe.get("volume", 300000) if volume is None else int(volume)
    cost = cost_breakdown(recipe, prices, wage, tariff, packaging)
    price_batch = price_from_margin(cost["total"], margin_pct)
    be = breakeven_units(price_batch, cost["total"], fixed_cost)
    head = headroom_pct(cost["total"], cost["materials"], price_batch)
    status, reason = verdict(be, volume, head)
    return {
        "cost": cost,
        "price_batch": price_batch,
        "price_unit": price_batch / 1000.0,
        "cost_unit": cost["total"] / 1000.0,
        "breakeven_units": be,
        "volume": volume,
        "fixed_cost": fixed_cost,
        "margin": margin_pct,
        "headroom": head,
        "verdict": status,
        "reason": reason,
        "sensitivity": sensitivity(recipe, prices, margin_pct, wage, tariff, packaging, price_batch),
        "monthly_profit": (price_batch - cost["total"]) * volume / 1000.0 - fixed_cost,
    }
