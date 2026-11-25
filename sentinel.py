import json
import sys
from decimal import Decimal, InvalidOperation

def number(value):
    try:
        n = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("Expected finite nonnegative number") from exc
    if not n.is_finite() or n < 0:
        raise ValueError("Expected finite nonnegative number")
    return n

def estimate(rows):
    result = []
    for row in rows:
        units = number(row["monthly_units"])
        rate = number(row["usd_per_unit"])
        target = number(row.get("target_units", units))
        current = units * rate
        proposed = target * rate
        result.append({"service": row["service"], "meter": row["meter"],
                       "current_usd": current, "proposed_usd": proposed,
                       "savings_usd": current - proposed})
    totals = {k: sum((r[k] for r in result), Decimal(0))
              for k in ("current_usd", "proposed_usd", "savings_usd")}
    return {"items": result, "totals": totals}

if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as f:
        print(json.dumps(estimate(json.load(f)), default=str, indent=2))
