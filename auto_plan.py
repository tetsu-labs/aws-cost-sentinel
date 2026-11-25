"""Restricted, explicit-assumption plan estimates."""
from decimal import Decimal
from catalog_estimate import resolve
from extended_catalog import lookup
from plan_parser import parse_plan

def estimate_plan(client,region,plan,linux_shared_confirmed=False,hours=730):
    parsed=parse_plan(plan,hours)
    missing=list(parsed["unpriced_or_unknown"])
    totals={"before":Decimal(0),"after":Decimal(0)}
    evidence=[]
    for row in parsed["rows"]:
        try:
            if row["type"]=="aws_instance" and linux_shared_confirmed:
                quote=resolve(client,region,"EC2",row["variant"],row["quantity"])
            elif row["type"]=="aws_ebs_volume" and row.get("volume_type") in ("gp2","gp3","io1","io2","st1","sc1"):
                quote=resolve(client,region,"EBS",row["volume_type"],row["quantity"])
            elif row["type"]=="aws_nat_gateway":
                quote=lookup(client,region,"NAT hours",row["quantity"])
            elif row["type"]=="aws_db_instance":
                quote=lookup(client,region,"RDS MySQL",row["quantity"],row["variant"])
            elif row["type"] in ("aws_lb","aws_alb"):
                quote=lookup(client,region,"ALB hours",row["quantity"])
            else:
                raise ValueError("Meter needs explicit configuration or manual rate")
            totals[row["side"]]+=Decimal(quote["monthly_usd"])
            evidence.append({**row,"quote":quote})
        except ValueError as ex:
            missing.append({**row,"reason":str(ex)})
    return {"before_usd":str(totals["before"]),"after_usd":str(totals["after"]),
            "partial_delta_usd":str(totals["after"]-totals["before"]),"complete":False,
            "evidence":evidence,"unpriced_or_unknown":missing}
