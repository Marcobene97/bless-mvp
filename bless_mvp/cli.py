"""CLI for bless-mvp."""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

from . import analysis, db, ingest, npv, research, server


def cmd_init(a) -> int:
    conn = db.connect(a.db)
    conn.close()
    print(f"initialised {a.db or db.DEFAULT_DB}")
    return 0


def cmd_add_pet(a) -> int:
    conn = db.connect(a.db)
    pid = db.add_pet(conn, a.name, a.species, a.birth_year, a.weight_kg)
    conn.close()
    print(json.dumps({"id": pid, "name": a.name, "species": a.species}))
    return 0


def cmd_ingest(a) -> int:
    conn = db.connect(a.db)
    try:
        res = ingest.ingest_csv(conn, a.pet, a.csv)
    finally:
        conn.close()
    print(json.dumps(res))
    return 0


def cmd_demo(a) -> int:
    conn = db.connect(a.db)
    pid = db.add_pet(conn, a.name, a.species)
    rows = ingest.make_demo_series(days=30, healthy=not a.faulty, seed=a.seed)
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
        ingest.write_csv(rows, f.name)
        tmp = f.name
    res = ingest.ingest_csv(conn, pid, tmp)
    Path(tmp).unlink(missing_ok=True)
    rep = analysis.pet_report(conn, pid)
    conn.close()
    print(json.dumps({"pet_id": pid, **res, "status": rep["status"],
                      "anomalies": len(rep["anomalies"])}))
    return 0


def cmd_report(a) -> int:
    conn = db.connect(a.db)
    try:
        rep = analysis.pet_report(conn, a.pet, recent_days=a.recent_days)
    except KeyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    conn.close()
    print(json.dumps(rep, indent=2))
    return 0


def cmd_leads(a) -> int:
    conn = db.connect(a.db)
    leads = db.list_leads(conn)
    conn.close()
    print(json.dumps({"count": len(leads), "leads": leads}, indent=2))
    return 0


def cmd_interview(a) -> int:
    rec = research.add_interview(a.file, role=a.role, pain=a.pain, wtp=a.wtp, note=a.note or "")
    print(json.dumps(rec))
    return 0


def cmd_gate(a) -> int:
    print(json.dumps(research.gate(a.file), indent=2))
    return 0


def cmd_stats(a) -> int:
    conn = db.connect(a.db)
    st = db.lead_stats(conn)
    conn.close()
    print(json.dumps(st, indent=2))
    return 0


def cmd_npv(a) -> int:
    kw = {k: v for k, v in vars(a).items() if k in npv.DEFAULTS and v is not None}
    print(json.dumps(npv.run(**kw), indent=2))
    return 0


def cmd_serve(a) -> int:
    server.serve(port=a.port, db_path=a.db)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bless-mvp", description="Local-first pet-health pilot MVP")
    p.add_argument("--version", action="version", version="bless-mvp 0.1.0")
    p.add_argument("--db", default=None, help="sqlite path (default data/bless.sqlite3)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("init"); s.set_defaults(func=cmd_init)

    ap = sub.add_parser("add-pet")
    ap.add_argument("name"); ap.add_argument("species", choices=["dog", "cat"])
    ap.add_argument("--birth-year", type=int); ap.add_argument("--weight-kg", type=float)
    ap.set_defaults(func=cmd_add_pet)

    ing = sub.add_parser("ingest")
    ing.add_argument("pet", type=int); ing.add_argument("csv")
    ing.set_defaults(func=cmd_ingest)

    dm = sub.add_parser("demo")
    dm.add_argument("--name", default="Rex"); dm.add_argument("--species", choices=["dog", "cat"], default="dog")
    dm.add_argument("--faulty", action="store_true"); dm.add_argument("--seed", type=int, default=7)
    dm.set_defaults(func=cmd_demo)

    rp = sub.add_parser("report")
    rp.add_argument("pet", type=int); rp.add_argument("--recent-days", type=int, default=3)
    rp.set_defaults(func=cmd_report)

    ld = sub.add_parser("leads"); ld.set_defaults(func=cmd_leads)

    st = sub.add_parser("stats", help="aggregate lead funnel counts (no emails)")
    st.set_defaults(func=cmd_stats)

    iv = sub.add_parser("interview", help="log one owner/vet interview (JSONL)")
    iv.add_argument("--file", default=research.DEFAULT_FILE)
    iv.add_argument("--role", choices=sorted(research.ROLES), default="owner")
    iv.add_argument("--pain", type=int, required=True, help="0..5")
    iv.add_argument("--wtp", type=float, required=True, help="willingness to pay EUR/month")
    iv.add_argument("--note", default="")
    iv.set_defaults(func=cmd_interview)

    gt = sub.add_parser("gate", help="evaluate the 20-owner hypothesis gate")
    gt.add_argument("--file", default=research.DEFAULT_FILE)
    gt.set_defaults(func=cmd_gate)

    nv = sub.add_parser("npv", help="unit economics / NPV calculator (assumption-driven)")
    for k, v in npv.DEFAULTS.items():
        nv.add_argument(f"--{k.replace('_', '-')}", dest=k, type=type(v), default=None)
    nv.set_defaults(func=cmd_npv)

    sv = sub.add_parser("serve")
    sv.add_argument("--port", type=int, default=8891)
    sv.set_defaults(func=cmd_serve)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
