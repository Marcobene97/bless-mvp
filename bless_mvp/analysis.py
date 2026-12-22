"""Robust per-pet baselines and anomaly flags.

Baseline = median and MAD over earlier readings, excluding the most recent
`recent_days` window. Flag |robust z| >= threshold on recent readings.
This is a heuristic screen (wellness triage), not a veterinary diagnosis.
"""
from __future__ import annotations

import statistics
from datetime import datetime, timedelta, timezone

METRIC_DIRECTION = {
    "activity_min": "low",
    "rest_hr": "high",
    "sleep_min": "low",
    "weight_kg": "either",
}
THRESHOLD = 3.5


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(timezone.utc)


def pet_report(conn, pet_id: int, recent_days: int = 3, threshold: float = THRESHOLD) -> dict:
    pet = conn.execute("SELECT * FROM pets WHERE id=?", (pet_id,)).fetchone()
    if not pet:
        raise KeyError(f"pet {pet_id} not found")
    rows = conn.execute(
        "SELECT metric, ts, value FROM readings WHERE pet_id=? ORDER BY ts", (pet_id,)).fetchall()
    if not rows:
        return {"pet": dict(pet), "readings": 0, "metrics": {}, "anomalies": [], "status": "no_data"}

    latest = max(parse_ts(r["ts"]) for r in rows)
    cut = latest - timedelta(days=recent_days)
    by_metric: dict[str, list[tuple[datetime, float]]] = {}
    for r in rows:
        by_metric.setdefault(r["metric"], []).append((parse_ts(r["ts"]), float(r["value"])))

    metrics_out = {}
    anomalies = []
    for metric, series in by_metric.items():
        series.sort()
        hist = [v for ts, v in series if ts < cut]
        recent = [(ts, v) for ts, v in series if ts >= cut]
        med = statistics.median(hist) if hist else statistics.median([v for _, v in series])
        devs = [abs(v - med) for v in (hist or [v for _, v in series])]
        mad = statistics.median(devs) if devs else 0.0
        # scale floor: 2% of median so zero-MAD signals don't explode
        scale = max(mad * 1.4826, abs(med) * 0.02, 1e-6)
        metrics_out[metric] = {
            "baseline_median": round(med, 2), "scale": round(scale, 2),
            "recent_n": len(recent),
            "recent_mean": round(statistics.fmean([v for _, v in recent]), 2) if recent else None,
        }
        direction = METRIC_DIRECTION.get(metric, "either")
        for ts, v in recent:
            z = (v - med) / scale
            hit = abs(z) >= threshold
            if metric == "rest_hr" and direction == "high":
                hit = z >= threshold
            elif metric in ("activity_min", "sleep_min"):
                hit = z <= -threshold
            if hit:
                anomalies.append({
                    "ts": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "metric": metric,
                    "value": round(v, 2), "baseline": round(med, 2),
                    "z": round(z, 2),
                    "direction": "high" if z > 0 else "low",
                })
    anomalies.sort(key=lambda a: (-abs(a["z"]), a["ts"]))
    return {
        "pet": dict(pet), "readings": len(rows), "latest": latest.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "metrics": metrics_out, "anomalies": anomalies[:20],
        "status": "alert" if anomalies else "ok",
        "threshold": threshold,
    }
