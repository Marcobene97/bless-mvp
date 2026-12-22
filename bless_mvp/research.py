"""Interview log + hypothesis gate for Bless (local JSONL, no cloud)."""
from __future__ import annotations

import datetime
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILE = os.environ.get("BLESS_RESEARCH") or str(ROOT / "data" / "interviews.jsonl")
ROLES = {"owner", "vet", "breeder", "other"}

# Gate thresholds (docs/HYPOTHESIS.md)
GATE = {"owners": 20, "pain_min": 4, "pain_rate": 0.60,
        "wtp_eur": 19.0, "wtp_rate": 0.30}


def add_interview(path: str, *, role: str, pain: int, wtp: float, note: str = "") -> dict:
    if role not in ROLES:
        raise ValueError(f"role must be one of {sorted(ROLES)}")
    if not 0 <= int(pain) <= 5:
        raise ValueError("pain must be 0..5")
    rec = {"ts": datetime.datetime.now().isoformat(timespec="seconds"),
           "role": role, "pain": int(pain), "wtp_eur": float(wtp), "note": note[:500]}
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    return rec


def load_interviews(path: str) -> list[dict]:
    p = Path(path)
    if not p.exists():
        return []
    out = []
    for line in p.open():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def gate(path: str) -> dict:
    rows = [r for r in load_interviews(path) if r.get("role") == "owner"]
    n = len(rows)
    pain = sum(1 for r in rows if r.get("pain", 0) >= GATE["pain_min"])
    wtp = sum(1 for r in rows if r.get("wtp_eur", 0) >= GATE["wtp_eur"])
    pain_rate = pain / n if n else 0.0
    wtp_rate = wtp / n if n else 0.0
    checks = {
        "owners_20": n >= GATE["owners"],
        "pain_60pct": pain_rate >= GATE["pain_rate"],
        "wtp_30pct_at_19": wtp_rate >= GATE["wtp_rate"],
    }
    return {"owners": n, "pain_ge4": pain, "wtp_ge19": wtp,
            "pain_rate": round(pain_rate, 3), "wtp_rate": round(wtp_rate, 3),
            "gate": GATE, "checks": checks,
            "verdict": "GO" if all(checks.values()) else "WAIT"}
