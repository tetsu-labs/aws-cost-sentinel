"""Price partial plan inventory with explicit, variant-specific USD rate table."""
from sentinel import number
from decimal import Decimal
from plan_parser import parse_plan

def cost_plan(plan,rates,hours=730):
    parsed=parse_plan(plan,hours)
    totals={"before":Decimal(0),"after":Decimal(0)}
    missing=list(parsed["unpriced_or_unknown"])
    for row in parsed["rows"]:
        key=(row["type"],str(row["variant"]),row["meter"])
        if key not in rates:
            missing.append({**row,"reason":"no rate"})
            continue
        totals[row["side"]]+=number(row["quantity"])*number(rates[key])
    return {"before_usd":str(totals["before"]),"after_usd":str(totals["after"]),
            "partial_delta_usd":str(totals["after"]-totals["before"]),
            "unpriced_or_unknown":missing,"complete":False,
            "warning":"Partial estimate only; omitted meters and resources may change total."}
