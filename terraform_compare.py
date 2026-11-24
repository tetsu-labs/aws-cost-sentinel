"""Compare explicitly supplied usage manifests; not a Terraform plan parser."""
from sentinel import estimate

def compare(before, after):
    a = estimate(before)["totals"]["current_usd"]
    b = estimate(after)["totals"]["current_usd"]
    return {"before_usd": str(a), "after_usd": str(b), "delta_usd": str(b-a)}
