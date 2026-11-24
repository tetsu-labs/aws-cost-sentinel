"""Scenario savings, not a recommendation to delete infrastructure."""
from sentinel import number

def scenario(current_quantity, proposed_quantity, rate, additional_monthly_cost=0):
    current = number(current_quantity)*number(rate)
    proposed = number(proposed_quantity)*number(rate)+number(additional_monthly_cost)
    return {"current_usd":str(current),"proposed_usd":str(proposed),
            "net_monthly_savings_usd":str(current-proposed),
            "annualized_usd":str((current-proposed)*12),
            "assumption":"User-supplied quantities and costs; verify dependencies and replacement costs."}
