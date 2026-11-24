"""Offline, advisory-only analysis of supplied CloudWatch summaries."""
from decimal import Decimal
from sentinel import number

def review(resources):
    results = []
    for r in resources:
        kind = r["kind"]
        cost = number(r["monthly_usd"])
        days = number(r.get("observed_days", 0))
        if days < 30:
            continue
        reason = None
        if kind in ("EC2", "RDS") and r.get("cpu_p95") is not None and number(r["cpu_p95"]) < 10:
            reason = "Low CPU: review memory, peak demand and dependencies before rightsizing"
        elif kind == "EBS" and r.get("state") == "available":
            reason = "Unattached at observation: verify retention and backups"
        elif kind == "ALB" and r.get("requests") == 0:
            reason = "No observed requests: verify routing and monitoring coverage"
        elif kind == "NAT Gateway" and r.get("bytes") == 0:
            reason = "No observed traffic: verify route dependencies"
        if reason:
            results.append({"id": r["id"], "kind": kind, "reason": reason,
                            "reviewable_monthly_usd": str(cost), "action": "manual_review"})
    return results

def forecast(spend, elapsed_days, month_days, budget):
    spend, elapsed, days, budget = map(number, (spend, elapsed_days, month_days, budget))
    if elapsed == 0 or elapsed > days:
        raise ValueError("Invalid elapsed days")
    projected = spend / elapsed * days
    return {"projected_usd": str(projected), "over_budget": projected > budget,
            "method": "linear extrapolation; not a statistical forecast"}
