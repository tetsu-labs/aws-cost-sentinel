"""Explicit catalog selectors and progressive tier pricing.
Selectors are intentionally narrow; live AWS catalog compatibility is unverified."""
from decimal import Decimal
from aws_api import prices
from sentinel import number

def tier_cost(rows,quantity,unit):
    q=number(quantity)
    selected=[r for r in rows if r["unit"]==unit]
    if not selected or len({r["sku"] for r in selected})!=1:
        raise ValueError("Expected one SKU for the requested meter")
    tiers=sorted(selected,key=lambda r:number(r["begin"]))
    cursor=Decimal(0)
    cost=Decimal(0)
    for i,r in enumerate(tiers):
        lo=number(r["begin"])
        hi=None if r["end"]=="Inf" else number(r["end"])
        if lo!=cursor or (hi is not None and hi<=lo):
            raise ValueError("Overlapping or incomplete tier schedule")
        if hi is None and i!=len(tiers)-1:
            raise ValueError("Infinite tier must be last")
        used=max(Decimal(0),q-lo) if hi is None else max(Decimal(0),min(q,hi)-lo)
        cost+=used*number(r["usd"])
        if hi is None:
            return {"sku":r["sku"],"unit":unit,"quantity":str(q),"monthly_usd":str(cost)}
        cursor=hi
    raise ValueError("Missing final unlimited tier")

def lookup(client,region,kind,quantity,variant=""):
    prefix={"ap-northeast-1":"APN1","ap-northeast-3":"APN3"}.get(region)
    if not prefix:
        raise ValueError("Unsupported region")
    selectors={
        "S3 Standard":("AmazonS3",{"usagetype":prefix+"-TimedStorage-ByteHrs","storageClass":"General Purpose"},"GB-Mo"),
        "NAT hours":("AmazonEC2",{"usagetype":prefix+"-NatGateway-Hours"},"Hrs"),
        "NAT GB":("AmazonEC2",{"usagetype":prefix+"-NatGateway-Bytes"},"GB"),
        "ALB hours":("AWSELB",{"usagetype":prefix+"-LoadBalancerUsage","productFamily":"Load Balancer-Application"},"Hrs"),
        "ALB LCU":("AWSELB",{"usagetype":prefix+"-LCUUsage","productFamily":"Load Balancer-Application"},"LCU-Hrs"),
        "RDS MySQL":("AmazonRDS",{"instanceType":variant,"databaseEngine":"MySQL","deploymentOption":"Single-AZ","productFamily":"Database Instance"},"Hrs"),
    }
    if kind not in selectors:
        raise ValueError("Unsupported meter")
    service,attrs,unit=selectors[kind]
    result=tier_cost(prices(client,service,region,attrs),quantity,unit)
    return {**result,"kind":kind,"region":region,"scope":"Selected meter only; excludes discounts, tax and other charges"}
