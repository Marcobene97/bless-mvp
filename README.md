# bless-mvp

Local-first pet-health pilot MVP: telemetry ingest → per-pet baseline → anomaly
flags → lead capture landing page. Portfolio project #4; Bless startup path
(PLAN.md §7: hypothesis, landing test, price tiers, pilot).

## What it does
- **Storage**: SQLite (`pets`, `readings`, `leads`), no cloud.
- **Ingest**: CSV (`ts,metric,value`) for `activity_min`, `rest_hr`, `sleep_min`,
  `weight_kg`; deduplicated on (pet, ts, metric).
- **Anomaly screen**: median/MAD baseline excluding the last 3 days; flags
  directional deviations (activity↓, sleep↓, resting HR↑) at robust |z| ≥ 3.5.
- **Web app** (loopback `127.0.0.1:8891`):
  - `/` landing page: hypothesis copy, three tiers (Good €9 / Better €19 /
    Best €39 per month), email + species + tier capture → `/api/lead`.
  - `/app` internal dashboard: pets list, per-pet baselines, anomaly list.
  - API: `/api/health`, `/api/pets`, `/api/report/<id>`, `/api/leads`,
    `/api/leads/stats` (aggregated, no emails), `POST /api/lead`, `POST /api/pet`.
- **CLI**: `init`, `add-pet`, `ingest`, `demo [--faulty]`, `report`, `leads`,
  `interview`, `gate`, `stats`, `npv`, `serve`.
- **Hypothesis + interview gate**: `docs/HYPOTHESIS.md` (claim, evidence status,
  falsifiable tests, kill criteria), `docs/INTERVIEW-GUIDE.md` (8-question
  script), `docs/OPERATING-MODEL.md` (roles, 90-day schedule, budget guardrails,
  pilot definition), and `python3 -m bless_mvp interview` / `gate` (GO only when
  owners ≥ 20, pain≥4 ≥ 60%, WTP ≥ €19 ≥ 30%). `stats` prints the landing funnel
  without emails. `npv` computes unit economics / NPV from explicit assumptions
  (`docs/UNIT-ECONOMICS.md`: LTV, CAC payback, break-even, 36-month NPV).

## Run
No Python dependencies.

```bash
python3 -m bless_mvp demo --name Rex --species dog --faulty
python3 -m bless_mvp report 1
python3 -m bless_mvp serve --port 8891
python3 -m unittest discover -s tests -v   # 20 tests
```

## Honest limits
- Simulated demo data only; no real collar/sensor integration yet.
- Anomaly screen is a wellness triage heuristic (robust z on daily aggregates),
  not a veterinary diagnosis; thresholds are untuned on real animals.
- Species options are dog/cat only; leads are plain emails in local SQLite, no
  consent text/versioning, no auth (loopback only by design).
- Prices are hypotheses for the landing test, not validated willingness-to-pay.
