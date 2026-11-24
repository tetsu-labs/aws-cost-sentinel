"""Read-only AWS API adapters. Credentials use boto3's standard provider chain."""
import json
from decimal import Decimal

REGIONS = {"Tokyo": "ap-northeast-1", "Osaka": "ap-northeast-3"}

def prices(client, service, region, attributes):
    filters = [{"Type": "TERM_MATCH", "Field": k, "Value": v}
               for k, v in {**attributes, "regionCode": region}.items()]
    paginator = client.get_paginator("get_products")
    rows = []
    for page in paginator.paginate(ServiceCode=service, Filters=filters):
        for raw in page["PriceList"]:
            product = json.loads(raw)
            for term in product.get("terms", {}).get("OnDemand", {}).values():
                for d in term["priceDimensions"].values():
                    if "USD" in d["pricePerUnit"]:
                        rows.append({"sku": product["product"]["sku"],
                                     "unit": d["unit"], "usd": d["pricePerUnit"]["USD"],
                                     "begin": d["beginRange"], "end": d["endRange"],
                                     "description": d["description"]})
    return rows

def billing(client, start, end):
    args = dict(TimePeriod={"Start": start, "End": end}, Granularity="MONTHLY",
                Metrics=["UnblendedCost"], GroupBy=[{"Type":"DIMENSION","Key":"SERVICE"}])
    rows = []
    while True:
        page = client.get_cost_and_usage(**args)
        for period in page["ResultsByTime"]:
            for group in period["Groups"]:
                cost = group["Metrics"]["UnblendedCost"]
                rows.append({"start": period["TimePeriod"]["Start"],
                             "service": group["Keys"][0], "amount": cost["Amount"],
                             "unit": cost["Unit"], "estimated": period["Estimated"]})
        token = page.get("NextPageToken")
        if not token:
            return rows
        args["NextPageToken"] = token

def client(name):
    import boto3
    return boto3.client(name, region_name="us-east-1")
