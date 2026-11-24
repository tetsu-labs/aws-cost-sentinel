"""Read-only 30-day EC2 scan; missing data is never treated as zero."""
from datetime import datetime, timedelta, timezone
from math import ceil

def scan_ec2(ec2, cw, now=None):
    end = (now or datetime.now(timezone.utc)).replace(hour=0,minute=0,second=0,microsecond=0)
    start = end - timedelta(days=30)
    result = []
    for page in ec2.get_paginator("describe_instances").paginate(Filters=[{"Name":"instance-state-name","Values":["running"]}]):
        for reservation in page["Reservations"]:
            for instance in reservation["Instances"]:
                ident = instance["InstanceId"]
                data = cw.get_metric_statistics(Namespace="AWS/EC2", MetricName="CPUUtilization",
                    Dimensions=[{"Name":"InstanceId","Value":ident}], StartTime=start, EndTime=end,
                    Period=86400, Statistics=["Maximum"])["Datapoints"]
                daily = {d["Timestamp"].date():d["Maximum"] for d in data if start <= d["Timestamp"] < end}
                values = sorted(daily.values())
                peak = values[-1] if values else None
                result.append({"id":ident,"type":instance["InstanceType"],"days":len(values),
                    "max_daily_cpu":peak,"candidate":len(values)==30 and peak<10,
                    "note":"Review memory, demand and dependencies; never automatically stop or delete."})
    return result
