"""Explicit opt-in, bounded read-only AWS smoke test. No resource creation."""
import argparse
import json
from datetime import datetime, timezone
from catalog_estimate import resolve
from aws_api import REGIONS

def run_pricing(client, regions):
    results = []
    for region in regions:
        for kind, variant, qty in (("EC2","t3.micro",1),("EBS","gp3",1)):
            try:
                result=resolve(client,region,kind,variant,qty)
                results.append({"region":region,"kind":kind,"status":"ok","sku":result["sku"],
                    "unit":result["unit"],"usd_per_unit":result["usd_per_unit"]})
            except Exception as exc:
                results.append({"region":region,"kind":kind,"status":"failed","error_type":type(exc).__name__})
    return results

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--live",action="store_true",help="Explicitly allow read-only AWS API requests")
    p.add_argument("--profile")
    p.add_argument("--output",default="live-smoke-result.json")
    args=p.parse_args()
    if not args.live:
        p.error("Use --live only after confirming AWS credentials and possible API costs.")
    import boto3
    from botocore.config import Config
    session=boto3.Session(profile_name=args.profile)
    client=session.client("pricing",region_name="us-east-1",config=Config(connect_timeout=5,read_timeout=15,retries={"total_max_attempts":2}))
    results=run_pricing(client,list(REGIONS.values()))
    report={"utc":datetime.now(timezone.utc).isoformat(),"checks":results,
            "scope":"Pricing lookup only; no billing, monitoring or resource changes"}
    with open(args.output,"x",encoding="utf-8") as out:
        json.dump(report,out,indent=2)
    print(json.dumps(report,indent=2))
    return int(any(r["status"]!="ok" for r in results))

if __name__=="__main__":
    raise SystemExit(main())
