"""Read-only inventory and conservative daily metric coverage checks."""
from datetime import datetime, timedelta, timezone

def metric_review(cw, namespace, metric, dimensions, days=30, now=None, threshold=0):
    if not isinstance(days,int) or not 1 <= days <= 30:
        raise ValueError("Days must be 1–30")
    end=(now or datetime.now(timezone.utc)).replace(hour=0,minute=0,second=0,microsecond=0)
    start=end-timedelta(days=days)
    points=cw.get_metric_statistics(Namespace=namespace,MetricName=metric,Dimensions=dimensions,
        StartTime=start,EndTime=end,Period=86400,Statistics=["Maximum"])["Datapoints"]
    daily={}
    for p in points:
        if start <= p["Timestamp"] < end:
            day=p["Timestamp"].date()
            daily[day]=max(daily.get(day,0),p["Maximum"])
    peak=max(daily.values()) if daily else None
    return {"observed_days":len(daily),"requested_days":days,"peak":peak,
            "candidate":len(daily)==days and peak is not None and peak<=threshold}

def inventory(ec2,rds,elb,cw,days=30):
    rows=[]
    def inspect(kind,ident,ns,metric,dim,threshold=0):
        result=metric_review(cw,ns,metric,[{"Name":dim,"Value":ident}],days,threshold=threshold)
        rows.append({"kind":kind,"id":ident,**result,"action":"manual review only"})
    for page in ec2.get_paginator("describe_volumes").paginate(Filters=[{"Name":"status","Values":["available"]}]):
        for v in page["Volumes"]:
            rows.append({"kind":"EBS","id":v["VolumeId"],"volume_type":v["VolumeType"],"size_gib":v["Size"],"candidate":True,
                         "action":"currently unattached; check retention and backups"})
    for page in rds.get_paginator("describe_db_instances").paginate():
        for db in page["DBInstances"]:
            if db["DBInstanceStatus"]=="available":
                inspect("RDS",db["DBInstanceIdentifier"],"AWS/RDS","CPUUtilization","DBInstanceIdentifier",10)
    for page in elb.get_paginator("describe_load_balancers").paginate():
        for lb in page["LoadBalancers"]:
            if lb["Type"]=="application" and lb["State"]["Code"]=="active":
                ident=lb["LoadBalancerArn"].split("loadbalancer/",1)[1]
                inspect("ALB",ident,"AWS/ApplicationELB","RequestCount","LoadBalancer")
    for page in ec2.get_paginator("describe_nat_gateways").paginate(Filter=[{"Name":"state","Values":["available"]}]):
        for nat in page["NatGateways"]:
            ident=nat["NatGatewayId"]
            metrics=[metric_review(cw,"AWS/NATGateway",m,[{"Name":"NatGatewayId","Value":ident}],days)
                     for m in ("BytesInFromSource","BytesInFromDestination","BytesOutToSource","BytesOutToDestination")]
            rows.append({"kind":"NAT Gateway","id":ident,"candidate":all(m["candidate"] for m in metrics),
                         "observed_days":min(m["observed_days"] for m in metrics),"action":"verify routes manually"})
    return rows
