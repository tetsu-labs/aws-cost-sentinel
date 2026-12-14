"""Read-only Compute Optimizer recommendations and scoped local scan history."""
import json
import math
import sqlite3
import os
import stat
from contextlib import contextmanager
from datetime import datetime, timezone

def recommendations(client, operation, result_key, account=None, region=None):
    rows = []
    token = None
    seen = set()
    while True:
        args = {"nextToken": token} if token else {}
        if account:
            args["accountIds"] = [account]
        page = getattr(client, operation)(**args)
        if page.get("errors"):
            raise RuntimeError("Compute Optimizer returned resource errors")
        if not isinstance(page.get(result_key), list):
            raise ValueError("Missing or invalid recommendation result")
        for item in page[result_key]:
            arn = item.get("instanceArn") or item.get("volumeArn") or item.get("resourceArn") or item.get("functionArn") or item.get("serviceArn") or item.get("dbInstanceArn")
            if not arn:
                raise ValueError("Missing resource ARN")
            if account or region:
                parts = arn.split(":", 5)
                if len(parts) != 6 or parts[0] != "arn" or (account and parts[4] != account) or (region and parts[3] != region):
                    raise ValueError("Recommendation outside requested account or region")
            options = item.get("recommendationOptions") or item.get("instanceRecommendationOptions") or item.get("serviceRecommendationOptions") or item.get("memorySizeRecommendationOptions") or [{}]
            if "storageRecommendationOptions" in item:
                options = [dict(option, _component="instance") for option in options if option] + [dict(option, _component="storage") for option in item["storageRecommendationOptions"]]
                options = options or [{}]
            for option in options:
                savings = option.get("savingsOpportunity") or {}
                rows.append({"arn": arn, "component": option.get("_component", "resource"), "finding": (item.get("storageFinding") if option.get("_component") == "storage" else item.get("finding") or item.get("instanceFinding")), "rank": option.get("rank"),
                    "target": option.get("storageConfiguration") or option.get("instanceType") or option.get("dbInstanceClass") or option.get("configuration") or option.get("memorySize") or option.get("volumeType") or option.get("volumeConfiguration") or ({"cpu": option.get("cpu"), "memory": option.get("memory")} if "cpu" in option and "memory" in option else option.get("cpu") or option.get("memory")),
                    "risk": option.get("performanceRisk"), "estimated_monthly_savings": savings.get("estimatedMonthlySavings"),
                    "after_discounts": (option.get("savingsOpportunityAfterDiscounts") or {}).get("estimatedMonthlySavings")})
        token = page.get("nextToken")
        if not token:
            return rows
        if token in seen:
            raise RuntimeError("Repeated pagination token")
        seen.add(token)

@contextmanager
def database(path):
    # Create new local databases with owner-only permissions on POSIX.
    if os.fspath(path) != ":memory:":
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        try:
            fd = os.open(path, flags, 0o600)
        except FileExistsError:
            info = os.lstat(path)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                raise ValueError("Unsafe history database path")
            if os.name == "posix" and (info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077):
                raise ValueError("History database must be owner-only; review ownership and chmod 600")
        else:
            os.close(fd)
    db = sqlite3.connect(path, timeout=15)
    db.execute("PRAGMA trusted_schema=OFF")
    try:
        with db:
            yield db
    finally:
        db.close()

def save_scan(path, account, region, scope, rows):
    if not all((account, region, scope)):
        raise ValueError("Account, region and scope are required")
    with database(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, timestamp TEXT, payload TEXT)")
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE INDEX IF NOT EXISTS scans_scope ON scans(account,region,scope,id)")
        previous = db.execute("SELECT payload FROM scans WHERE account=? AND region=? AND scope=? ORDER BY id DESC LIMIT 1", (account,region,scope)).fetchone()
        db.execute("INSERT INTO scans(account,region,scope,timestamp,payload) VALUES(?,?,?,?,?)",
                   (account,region,scope,datetime.now(timezone.utc).isoformat(),json.dumps(rows,default=str)))
    old = {r["arn"] for r in json.loads(previous[0])} if previous else set()
    new = {r["arn"] for r in rows}
    return {"baseline_exists": bool(previous), "new": sorted(new-old), "still_observed": sorted(new&old),
            "not_observed": sorted(old-new), "warning": "Absence is not proof of resolution or realized savings."}

def history(path, account, region, scope):
    with database(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS scans (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, timestamp TEXT, payload TEXT)")
        return [{"id": i, "timestamp": ts, "recommendations": len({r["arn"] for r in json.loads(payload)}), **savings_summary(json.loads(payload))}
                for i,ts,payload in db.execute("SELECT id,timestamp,payload FROM scans WHERE account=? AND region=? AND scope=? ORDER BY id DESC LIMIT 100",(account,region,scope))]

def record_status(path, account, region, scope, arn, status):
    if status not in {"open", "reviewing", "implemented", "dismissed"}:
        raise ValueError("Invalid status")
    if not all((account, region, scope, arn)):
        raise ValueError("Missing scope or resource")
    with database(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS status_events (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, arn TEXT, status TEXT, timestamp TEXT)")
        db.execute("CREATE INDEX IF NOT EXISTS events_scope ON status_events(account,region,scope,id)")
        db.execute("INSERT INTO status_events(account,region,scope,arn,status,timestamp) VALUES(?,?,?,?,?,?)",
                   (account,region,scope,arn,status,datetime.now(timezone.utc).isoformat()))

def status_events(path, account, region, scope):
    with database(path) as db:
        db.execute("CREATE TABLE IF NOT EXISTS status_events (id INTEGER PRIMARY KEY, account TEXT, region TEXT, scope TEXT, arn TEXT, status TEXT, timestamp TEXT)")
        return [{"arn": a, "status": s, "timestamp": t} for a,s,t in db.execute(
            "SELECT arn,status,timestamp FROM status_events WHERE account=? AND region=? AND scope=? ORDER BY id DESC LIMIT 100",
            (account,region,scope))]

def savings_summary(rows):
    """Only unique rank-one USD estimates; unknown or conflicting values excluded."""
    grouped = {}
    for row in rows:
        grouped.setdefault(row["arn"], []).append(row)
    total = 0.0
    covered = 0
    for options in grouped.values():
        # Do not combine overlapping RDS instance and storage estimates.
        if any(r.get("component") == "storage" for r in options):
            continue
        first = [r for r in options if r.get("rank") == 1]
        if len(first) != 1:
            continue
        estimate = first[0].get("estimated_monthly_savings")
        if not isinstance(estimate, dict) or estimate.get("currency") != "USD":
            continue
        value = estimate.get("value")
        if isinstance(value, bool) or not isinstance(value, (int,float)) or not math.isfinite(value) or value < 0:
            continue
        total += value
        covered += 1
    return {"estimated_usd": round(total,2) if covered else None,
            "priced_resources": covered, "total_resources": len(grouped)}
