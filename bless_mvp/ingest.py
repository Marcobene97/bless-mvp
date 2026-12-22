"""CSV telemetry ingestion + synthetic demo data for tests/demos."""
from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta, timezone

ALLOWED = {"activity_min", "rest_hr", "sleep_min", "weight_kg"}


class IngestError(ValueError):
    pass


def norm_ts(raw: str) -> str:
    s = raw.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(s)
    except ValueError as e:
        raise IngestError(f"bad timestamp {raw!r}") from e
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ingest_csv(conn, pet_id: int, path: str) -> dict:
    """Ingest CSV with columns ts,metric,value. Returns counts."""
    ins = skipped = 0
    with open(path, newline="") as f:
        r = csv.DictReader(f)
        required = {"ts", "metric", "value"}
        if not r.fieldnames or not required.issubset(set(r.fieldnames)):
            raise IngestError("CSV must have columns: ts,metric,value")
        for row in r:
            metric = (row.get("metric") or "").strip()
            if metric not in ALLOWED:
                skipped += 1
                continue
            try:
                val = float(row["value"])
            except (TypeError, ValueError):
                skipped += 1
                continue
            try:
                ts = norm_ts(row["ts"])
            except IngestError:
                skipped += 1
                continue
            cur = conn.execute(
                "INSERT OR IGNORE INTO readings(pet_id, ts, metric, value) VALUES(?,?,?,?)",
                (pet_id, ts, metric, val))
            if cur.rowcount:
                ins += 1
            else:
                skipped += 1
    conn.commit()
    return {"inserted": ins, "skipped": skipped}


def make_demo_series(days: int = 30, healthy: bool = True, seed: int = 7) -> list[dict]:
    """Synthetic daily pet metrics. If healthy, stationary around baseline."""
    rng = random.Random(seed)
    base = {"activity_min": 70.0, "rest_hr": 82.0, "sleep_min": 720.0}
    now = datetime.now(timezone.utc).replace(hour=12, minute=0, second=0, microsecond=0)
    rows = []
    for d in range(days):
        ts = (now - timedelta(days=days - 1 - d)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for m, b in base.items():
            v = rng.gauss(b, b * 0.06)
            if not healthy and d >= days - 3:  # last 3 days: activity drop + HR up
                if m == "activity_min":
                    v *= 0.45
                elif m == "rest_hr":
                    v += 18
            rows.append({"ts": ts, "metric": m, "value": round(max(0.0, v), 2)})
    return rows


def write_csv(rows: list[dict], path: str) -> None:
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["ts", "metric", "value"])
        w.writeheader()
        w.writerows(rows)
