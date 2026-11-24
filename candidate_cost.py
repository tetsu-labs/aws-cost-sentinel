"""Price review candidates, not guaranteed savings. No mutations."""
from catalog_estimate import resolve
from extended_catalog import lookup
from sentinel import number

def price_candidates(client,region,rows,hours=730):
    hours=number(hours)
    results=[]
    for row in rows:
        if row.get("candidate") is not True:
            continue
        kind=row["kind"]
        item={"id":row["id"],"kind":kind,"status":"unpriced","potential_usd":None}
        try:
            if kind=="EBS":
                quote=resolve(client,region,"EBS",row["volume_type"],row["size_gib"])
                scope="Capacity only; retention, snapshots and replacement costs excluded."
            elif kind=="ALB":
                quote=lookup(client,region,"ALB hours",hours)
                scope="Hourly charge only; verify routing and replacement."
            elif kind=="NAT Gateway":
                quote=lookup(client,region,"NAT hours",hours)
                scope="Hourly charge only; verify routes, gateway mode and replacement."
            else:
                raise ValueError("Rightsizing requires a validated target configuration.")
            item.update(status="reviewable_cost",potential_usd=quote["monthly_usd"],quote=quote,scope=scope)
        except (ValueError,KeyError) as ex:
            item["reason"]=str(ex)
        results.append(item)
    return results
