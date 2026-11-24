"""Resolve narrowly scoped AWS catalog meters; never guess an ambiguous rate."""
from aws_api import prices
from sentinel import number

def specification(kind, variant):
    if kind == "EC2":
        return "AmazonEC2", {"instanceType":variant,"operatingSystem":"Linux","tenancy":"Shared",
            "preInstalledSw":"NA","capacitystatus":"Used","licenseModel":"No License required","operation":"RunInstances"}, "Hrs"
    if kind == "EBS":
        return "AmazonEC2", {"volumeApiName":variant,"productFamily":"Storage"}, "GB-Mo"
    raise ValueError("Unsupported automatic meter")

def resolve(client, region, kind, variant, quantity):
    service, attrs, unit = specification(kind, variant)
    rows = prices(client, service, region, attrs)
    matching = [r for r in rows if r["unit"] == unit]
    if len(matching) != 1 or matching[0]["begin"] != "0" or matching[0]["end"] != "Inf":
        raise ValueError("No unique flat rate; manual verification required")
    row = matching[0]
    rate, qty = number(row["usd"]), number(quantity)
    return {"kind":kind,"variant":variant,"region":region,"sku":row["sku"],"unit":unit,
            "usd_per_unit":str(rate),"quantity":str(qty),"monthly_usd":str(rate*qty),
            "scope":"Linux shared on-demand compute or EBS capacity only; excludes other meters"}
