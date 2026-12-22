# Bless — one-page hypothesis (v0.1, 2026-12-22)

**Claim.** Owners of senior or chronically ill dogs will pay €19–39/month for
early-warning health-drift alerts from a collar sensor that tracks nightly
resting heart rate, activity and sleep against the individual dog's baseline.
The wedge is the *drift alert* ("your dog's resting HR is up 18 bpm and activity
down 55% for three nights — call your vet"), not GPS tracking or a smart bowl.

## Who / what / how much
| Question | Hypothesis | Status |
|---|---|---|
| Which pet | Dogs, 8+ years or chronic condition (arthritis, cardiac, renal) | **Assumption** |
| Which signal | Resting HR trend + activity drop + sleep change vs 30-day baseline | **Assumption**; simulator only |
| Which buyer | The owner (subscription); vet as referral channel later | **Assumption** |
| What they pay | Good €9 / Better €19 / Best €39 per month | **Assumption**; tiers drafted on board (`ADD-20261102-161914-1374`) |
| Why now / why us | Tractive = GPS/gates, PETMIO = bowl/nutrition, OURA = human ring; no owner-facing drift screen for dogs | Competitor notes are pending on the board (`...-1362/1363/1365/1366`) |

## Operating model
See `docs/OPERATING-MODEL.md` for roles, 90-day schedule, budget guardrails and
pilot definition that this hypothesis runs inside.

## What is evidence today
- Board Bless track: Tractive feedback, PETMIO feedback sheet, OURA marketing
  research, competitor/SWOT, small-pet data-collection studies, owner
  questionnaire, operating model, NPV, tiers draft — **all pending** as of
  2026-12-22. Every row above is a hypothesis until those land.
- Working software exists: `bless-mvp` ingests activity / rest HR / sleep CSVs,
  builds a robust per-pet baseline and flags directional drift (11 tests).

## Falsifiable tests (next 14 days)
1. **20 owner interviews** (Giulia + Marco) — 12/20 describe a recent health
   scare where earlier warning would have changed when they called the vet;
   6/20 would pay ≥ €19/month. Track with
   `python3 -m bless_mvp interview ...` and `python3 -m bless_mvp gate`.
2. **Landing test** — drive 200 targeted visits to `/`; ≥ 30 valid emails and
   ≥ 15% pick Better/Best.
3. **One vet conversation** — would a vet act on a printed drift report? If no,
   the alert threshold/copy changes before any hardware spend.

## Kill criteria (write down, obey)
- < 5/20 owners report the pain, or < 20% would pay ≥ €19 → stop or re-scope
  (e.g. cat-only, or vet-clinic dashboard).
- No vet would look at a drift report → alert product is not viable as designed.
- BOM + monthly cost > €15 at 50 units with no hardware partner → park hardware,
  test software-only on existing collar exports.

## Open risks
- Regulatory: it is a wellness screen, **not a diagnosis** — no medical claims.
- Data: pet + owner emails are personal data; local-first, consent text/version
  needed before any pilot; GDPR retention.
- Sensor accuracy unknown — we own no hardware data yet; the simulator is not
  evidence of field performance.

## Gate
`python3 -m bless_mvp gate` returns **GO** only when all three hold:
owners ≥ 20, pain≥4 rate ≥ 60%, WTP ≥ €19 rate ≥ 30%. Otherwise **WAIT**.
