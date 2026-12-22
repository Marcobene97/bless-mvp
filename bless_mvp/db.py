"""SQLite storage for pets, readings and leads. No cloud, no external deps."""
from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS pets (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  species TEXT NOT NULL CHECK(species IN ('dog','cat')),
  birth_year INTEGER,
  weight_kg REAL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS readings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  pet_id INTEGER NOT NULL REFERENCES pets(id),
  ts TEXT NOT NULL,
  metric TEXT NOT NULL CHECK(metric IN ('activity_min','rest_hr','sleep_min','weight_kg')),
  value REAL NOT NULL,
  UNIQUE(pet_id, ts, metric)
);
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  species TEXT,
  tier TEXT CHECK(tier IN ('good','better','best')),
  created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_readings_pet_ts ON readings(pet_id, ts);
"""

DEFAULT_DB = os.environ.get("BLESS_DB") or os.path.join(
    os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "data", "bless.sqlite3")


def now_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def connect(path: str | None = None) -> sqlite3.Connection:
    p = path or DEFAULT_DB
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    conn = sqlite3.connect(p)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def add_pet(conn, name: str, species: str, birth_year: int | None = None,
            weight_kg: float | None = None) -> int:
    cur = conn.execute(
        "INSERT INTO pets(name, species, birth_year, weight_kg, created_at) VALUES(?,?,?,?,?)",
        (name, species, birth_year, weight_kg, now_stamp()))
    conn.commit()
    return int(cur.lastrowid)


def list_pets(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM pets ORDER BY id")]


def add_lead(conn, email: str, species: str | None, tier: str | None) -> None:
    conn.execute(
        "INSERT INTO leads(email, species, tier, created_at) VALUES(?,?,?,?) "
        "ON CONFLICT(email) DO UPDATE SET species=excluded.species, tier=excluded.tier",
        (email.strip().lower(), species, tier, now_stamp()))
    conn.commit()


def list_leads(conn) -> list[dict]:
    return [dict(r) for r in conn.execute("SELECT * FROM leads ORDER BY id DESC")]


def lead_stats(conn) -> dict:
    """Aggregated funnel counts (no emails)."""
    total = conn.execute("SELECT COUNT(*) FROM leads").fetchone()[0]
    by_tier = {r[0] or "none": r[1] for r in conn.execute(
        "SELECT tier, COUNT(*) FROM leads GROUP BY tier")}
    by_species = {r[0] or "none": r[1] for r in conn.execute(
        "SELECT species, COUNT(*) FROM leads GROUP BY species")}
    by_day = {r[0]: r[1] for r in conn.execute(
        "SELECT substr(created_at,1,10) AS d, COUNT(*) FROM leads GROUP BY d ORDER BY d DESC LIMIT 14")}
    return {"total": total, "by_tier": by_tier, "by_species": by_species,
            "by_day": by_day, "email_verified": False}
