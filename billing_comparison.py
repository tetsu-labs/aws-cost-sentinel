"""Compare equal-length historical billing windows; not causal savings attribution."""
from datetime import date, timedelta
from decimal import Decimal

def compare_cost(client, account, service, change_date, days=14, usage_type=None):
    if not isinstance(days,int) or not 1 <= days <= 90 or not account or not service:
        raise ValueError("Invalid comparison scope")
    change = date.fromisoformat(change_date)
    start, end = change-timedelta(days=days), change+timedelta(days=days)
    if end > date.today():
        raise ValueError("Both windows must be historical")
    def window(a,z):
        args = {"TimePeriod":{"Start":a.isoformat(),"End":z.isoformat()},
                "Granularity":"DAILY","Metrics":["UnblendedCost"] + (["UsageQuantity"] if usage_type else []),
                "Filter":{"And":[{"Dimensions":{"Key":"LINKED_ACCOUNT","Values":[account]}},
                                 {"Dimensions":{"Key":"SERVICE","Values":[service]}}]}}
        if usage_type:
            args["Filter"]["And"].append({"Dimensions":{"Key":"USAGE_TYPE","Values":[usage_type]}})
        totals = {}
        quantities = {}
        units = set()
        seen = set()
        while True:
            page = client.get_cost_and_usage(**args)
            for p in page["ResultsByTime"]:
                day = date.fromisoformat(p["TimePeriod"]["Start"])
                if not a <= day < z or day in totals or p.get("Estimated",True):
                    raise ValueError("Incomplete, duplicate or estimated billing data")
                metric = p["Total"]["UnblendedCost"]
                value = Decimal(metric["Amount"])
                if metric["Unit"] != "USD" or not value.is_finite():
                    raise ValueError("Invalid billing amount or currency")
                totals[day] = value
                if usage_type:
                    usage = p["Total"]["UsageQuantity"]
                    quantity = Decimal(usage["Amount"])
                    if not quantity.is_finite() or quantity < 0 or not usage.get("Unit") or usage["Unit"] == "N/A":
                        raise ValueError("Unknown or invalid usage unit")
                    quantities[day] = quantity
                    units.add(usage["Unit"])
            token = page.get("NextPageToken")
            if not token:
                break
            if token in seen:
                raise ValueError("Repeated billing pagination token")
            seen.add(token)
            args["NextPageToken"] = token
        if len(totals) != days:
            raise ValueError("Missing billing days")
        if usage_type and len(units) != 1:
            raise ValueError("Mixed usage units")
        return sum(totals.values(),Decimal(0)), sum(quantities.values(),Decimal(0)), next(iter(units),None)
    before, bu, unit = window(start,change)
    after, au, after_unit = window(change,end)
    result = {"before_usd":str(before),"after_usd":str(after),"observed_difference_usd":str(before-after),
            "days_per_window":days,"account":account,"service":service,
            "warning":"Observed cost difference only; usage, pricing, credits and other changes may explain it."}
    if usage_type:
        if unit != after_unit:
            raise ValueError("Usage unit changed between windows")
        result.update({"usage_type":usage_type,"before_usage":str(bu),"after_usage":str(au),
                       "normalization":normalize_usage(before,after,bu,au,unit)})
    return result

def normalize_usage(before_cost, after_cost, before_usage, after_usage, unit):
    """Decompose observed difference using a baseline unit cost, not causal attribution."""
    values = [Decimal(str(v)) for v in (before_cost,after_cost,before_usage,after_usage)]
    if not unit or any(not v.is_finite() or v < 0 for v in values):
        raise ValueError("Invalid costs, usage or unit")
    bc, ac, bu, au = values
    if bu <= 0 or au <= 0:
        raise ValueError("Both usage quantities must be positive")
    baseline = bc / bu
    expected = baseline * au
    return {"usage_unit":unit,"baseline_unit_cost":str(baseline),
            "after_unit_cost":str(ac/au),"expected_cost_at_baseline_rate":str(expected),
            "usage_effect_usd":str(bc-expected),"unit_cost_effect_usd":str(expected-ac),
            "observed_difference_usd":str(bc-ac),
            "warning":"Requires comparable homogeneous usage; not proof of causal savings."}
