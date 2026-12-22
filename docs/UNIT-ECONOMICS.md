# Bless — unit economics (assumption-driven)

Run `python3 -m bless_mvp npv` (or pass any assumption as `--kebab-case`).
Nothing here is evidence; every number is a lever to test against the interview
and landing-page results.

## Default assumptions (2026-12-22)
| Assumption | Default |
|---|---|
| Price / month | €19 (Better tier) |
| New subscribers in month 1 | 10 |
| Month-over-month growth in new subs | 15% (compounds) |
| Monthly churn | 4% |
| Hardware + shipping per new sub | €45 |
| Support / month / active sub | €1.50 |
| CAC per new sub | €60 |
| Fixed monthly | €500 |
| One-off capex | €3,000 |
| Horizon / discount | 36 months / 1% per month (~12.7%/yr) |

## Measured defaults (one run, 2026-12-22)
- Gross margin 92.1% · LTV €437.5 · CAC payback 6.0 months · break-even 28.6 subs.
- Default run: NPV **−€25,888.81** (NEGATIVE); month 36: 8,048 subs, €152.9k/mo
  revenue, cash-positive at month 33. Reason: 15% compounding in *new* subs
  against €105 per new subscriber, with churn 4%.
- Higher-price test (`--price-eur 39 --churn 0.02 --new-subs-m0 20 --growth 0.2`):
  NPV €5.09M (POSITIVE), break-even 13.3 subs, payback 2.8 months.

## Honest limits
- Compounding growth in new subscribers is very sensitive — a 15% rate over 36
  months produces 8k subscribers from 10; that is a stress test, not a forecast.
- No seasonality, no refunds, no VAT, no vet-channel cut, no hardware returns.
- LTV assumes constant churn and price forever; payback ignores discounting.
- Use `npv --growth 0` for a steady-state base case before believing any upside.
