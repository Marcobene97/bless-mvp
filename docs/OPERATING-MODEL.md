# Bless — operating model (v0.1, 2026-12-22)

Scope: the next **90 days** to a **GO / WAIT** decision on the senior-dog
drift-alert hypothesis (`docs/HYPOTHESIS.md`). No hardware spend before GO.

## 1. Objective for the window
Prove or kill three numbers from real owners and one vet: pain ≥ 4/5 in ≥ 60%
of 20 interviewed owners, willingness to pay ≥ €19/mo in ≥ 30%, and a vet who
would act on a printed drift report. Everything else is secondary.

## 2. Roles
| Role | Owner | Deliverables in the 90 days |
|---|---|---|
| Product / engineering / numbers | Marco | `bless-mvp` pipeline + demo, interview tooling, NPV, landing page and funnel, weekly metrics |
| Market / competitor research | Giulia | Tractive / PETMIO / OURA teardown (target, price, positioning), SWoT, small-pet data-collection studies, landing-page test ideas |
| Shared | Marco + Giulia | Owner questionnaire (Giulia drafts, Marco reviews), 20 owner interviews (10 each), ad-hoc interview review every Friday |

Decisions need both on the GO/WAIT call, but only Marco spends money.

## 3. Weekly cadence (minimum viable)
- **Mon 30 min** — plan: book interviews, set the week's 2 deliverables, read last
  week's funnel numbers (`bless_mvp stats`).
- **Wed 60 min** — interview block (2 owners) + log each with
  `bless_mvp interview`; check `bless_mvp gate`.
- **Fri 30 min** — review: tests still green (`unittest`), open PR/issues, deck
  refresh, write 3 lines in the weekly note (what moved, what stalled, next).
- Miss two consecutive Fridays → drop scope, not the habit.

## 4. 90-day schedule
| Weeks | Focus | Exit criterion |
|---|---|---|
| 1–2 | Competitor teardown; finalise questionnaire + guide; landing page live via current app; domain/analytics | 5 interviews booked; landing live |
| 3–6 | 20 owner interviews (10 each); 1 vet interview; log every one | 20 interviews logged, `gate` evaluated |
| 7–8 | Landing test: 200 targeted visits; analyse `stats`; adjust copy/tiers once | ≥ 30 valid emails, ≥ 15% pick Better/Best |
| 9–10 | GO / WAIT review against `bless_mvp gate`; update NPV with real churn/WTP | Written decision note |
| 11–12 | If GO: 5-owner soft pilot, software-only (owner uploads existing collar CSV, no new hardware); consent text + retention | 5 pilot owners, consent signed, weekly drift report sent |

## 5. Budget guardrails (before GO)
| Line | Amount | Notes |
|---|---|---|
| One-off capex cap | €3,000 | matches NPV `capex_eur`; tooling/certification/legal only |
| Fixed monthly | €500 | hosting, domain, misc. tools |
| Interview incentives | €200 total | €10 × 20 owners, optional |
| Hardware BOM | **€0** | only after GO, and only with a hardware partner quote |
| Per-customer economics | unit €45, support €1.50, CAC €60 | as in `docs/UNIT-ECONOMICS.md` |

Spend above €500/month or any hardware order requires a written GO decision.

## 6. Pilot definition (only after GO)
- 5 owners, free, 30 days, **software-only**: owner uploads a collar export
  (activity/rest HR/sleep) → weekly drift report from the existing pipeline.
- Consent version recorded per owner; no vet medical claims; explicit
  "wellness screen, not a diagnosis".
- Success: 4/5 remain active 30 days and ≥ 2 say they'd pay ≥ €19.
- Failure: owners stop uploading by week 2 → stop and re-scope.

## 7. Reporting
- One page weekly: interviews logged / 20, leads `/api/leads/stats` totals,
  gate verdict, tests pass, spend vs budget, one blocking question.
- Kill rule: if no interview is logged two weeks in a row, pause competitors work
  and book 3 interviews that week — the gate depends on them.

## 8. Open dependencies
- Board still pending: Tractive feedback, PETMIO sheet, OURA research, owner
  questionnaire, landing-page test ideas on Giulia's side.
- A vet contact for the report question (board item: veterinary research
  employee questions).
