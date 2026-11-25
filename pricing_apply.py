"""Strict selection of a single non-tiered USD rate."""
from sentinel import number

def quote(rows, sku, unit, quantity):
    matches = [r for r in rows if r["sku"] == sku and r["unit"] == unit
               ]
    if len(matches) != 1 or matches[0]["begin"] != "0" or matches[0]["end"] != "Inf":
        raise ValueError("Exactly one non-tiered rate required; refine SKU and unit.")
    rate = number(matches[0]["usd"])
    qty = number(quantity)
    return {"sku":sku,"unit":unit,"usd_per_unit":str(rate),"monthly_units":str(qty),
            "monthly_usd":str(rate*qty)}
