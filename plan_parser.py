"""Extract billable quantities from a limited subset of Terraform plan JSON.
No price is guessed; unmapped resources and unknown fields are reported."""
from sentinel import number

def parse_plan(plan, hours=730):
    hours = number(hours)
    rows = []
    unsupported = []
    for r in plan.get("resource_changes", []):
        if r.get("mode","managed") != "managed":
            continue
        typ = r["type"]
        ch = r["change"]
        for side in ("before","after"):
            v = ch.get(side)
            if v is None:
                continue
            unknown = ch.get("after_unknown",{}) if side=="after" else {}
            fields = {"aws_instance":("instance_type","hours"),"aws_ebs_volume":("size","GB-month"),"aws_nat_gateway":(None,"hours")}
            if typ not in fields:
                unsupported.append({"address":r["address"],"side":side,"reason":"unsupported resource"})
                continue
            key, meter = fields[typ]
            if key and (unknown.get(key) or v.get(key) is None):
                unsupported.append({"address":r["address"],"side":side,"reason":"unknown "+key})
                continue
            qty = number(v[key]) if typ=="aws_ebs_volume" else hours
            rows.append({"address":r["address"],"side":side,"type":typ,"meter":meter,
                         "quantity":str(qty),"variant":v.get(key) if key else None,
                         "volume_type":(None if unknown.get("type") else v.get("type")) if typ=="aws_ebs_volume" else None})
    return {"rows":rows,"unpriced_or_unknown":unsupported,
            "warning":"Partial inventory only; excludes data transfer, IOPS, root disks and other meters."}
