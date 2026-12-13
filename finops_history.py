"""Read-only Compute Optimizer recommendations and scoped local scan history."""
import json
import sqlite3
from datetime import datetime, timezone

def recommendations(client, operation, result_key):
    rows = []
    token = None
    seen = set()
    while True:
        page = getattr(client, operation)(**({"nextToken": token} if token else {}))
        if page.get("errors"):
            raise RuntimeError("Compute Optimizer returned resource errors")
        for item in page.get(result_key, []):
            arn = item.get("instanceArn") or item.get("volumeArn") or item.get("resourceArn") or item.get("functionArn") or item.get("serviceArn")
            if not arn:
                raise ValueError("Missing resource ARN")
            options = item.get("recommendationOptions") or item.get("instanceRecommendationOptions") or [{}]
            for option in options:
                savings = option.get("savingsOpportunity") or {}
                rows.append({"arn": arn, "finding": item.get("finding"), "rank": option.get("rank"),
                    "target": option.get("instanceType") or option.get("dbInstanceClass") or option.get("configuration") or option.get("memorySize") or option.get("volumeType") or option.get("volumeConfiguration"),
                    "risk": option.get("performanceRisk"), "estimated_monthly_savings": savings.get("estimatedMonthlySavings"),
                    "after_discounts": (option.get("savingsOpportunityAfterDiscounts") or {}).get("estimatedMonthlySavings")})
        token = page.get("nextToken")
        if not token:
            return rows
        if token in seen:
            raise RuntimeError("Repeated pagination token")
        seen.add(token)

def save_scan(path, account, region, scope, rows):
    if not all((account, region, scope)):
        raise ValueError("Account, region and scope are required")
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, timestamp TEXT, payload TEXT)")
        previous = db.execute("SELECT payload FROM scans WHERE account=? AND region=? AND scope=? ORDER BY id DESC LIMIT 1", (account,region,scope)).fetchone()
        db.execute("INSERT INTO scans(account,region,scope,timestamp,payload) VALUES(?,?,?,?,?)",
                   (account,region,scope,datetime.now(timezone.utc).isoformat(),json.dumps(rows,default=str)))
    old = {r["arn"] for r in json.loads(previous[0])} if previous else set()
    new = {r["arn"] for r in rows}
    return {"baseline_exists": bool(previous), "new": sorted(new-old), "still_observed": sorted(new&old),
            "not_observed": sorted(old-new), "warning": "Absence is not proof of resolution or realized savings."}

def history(path, account, region, scope):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, timestamp TEXT, payload TEXT)")
        return [{"id": i, "timestamp": ts, "recommendations": len({r["arn"] for r in json.loads(payload)})}
                for i,ts,payload in db.execute("SELECT id,timestamp,payload FROM scans WHERE account=? AND region=? AND scope=? ORDER BY id DESC LIMIT 100",(account,region,scope))]

def record_status(path, account, region, scope, arn, status):
    if status not in {"open", "reviewing", "implemented", "dismissed"}:
        raise ValueError("Invalid status")
    if not all((account, region, scope, arn)):
        raise ValueError("Missing scope or resource")
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS status_events (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, arn TEXT, status TEXT, timestamp TEXT)")
        db.execute("INSERT INTO status_events(account,region,scope,arn,status,timestamp) VALUES(?,?,?,?,?,?)",
                   (account,region,scope,arn,status,datetime.now(timezone.utc).isoformat()))

def status_events(path, account, region, scope):
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS status_events (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, arn TEXT, status TEXT, timestamp TEXT)")
        return [{"arn": a, "status": s, "timestamp": t} for a,s,t in db.execute(
            "SELECT arn,status,timestamp FROM status_events WHERE account=? AND region=? AND scope=? ORDER BY id DESC LIMIT 100",
            (account,region,scope))]
