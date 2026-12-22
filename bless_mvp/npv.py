"""Bless unit-economics / NPV calculator — explicit assumptions, no hidden magic.

Everything is driven by the named assumptions passed in. It is a planning tool
for testing pricing/churn hypotheses, not a forecast.
"""
from __future__ import annotations

DEFAULTS = {
    "price_eur": 19.0,           # monthly subscription per owner
    "new_subs_m0": 10,           # new subscribers in month 1
    "growth": 0.15,              # month-over-month growth in new subs
    "churn": 0.04,               # monthly churn rate
    "unit_cost_eur": 45.0,       # hardware + shipping per new subscriber
    "support_eur": 1.5,          # monthly variable cost per active subscriber
    "cac_eur": 60.0,             # customer acquisition cost per new subscriber
    "fixed_monthly_eur": 500.0,  # tools, hosting, admin
    "capex_eur": 3000.0,         # one-off setup (certification, tooling, etc.)
    "months": 36,
    "discount_monthly": 0.01,    # discount rate per month (~12.7%/yr)
}


def run(**kw) -> dict:
    a = {**DEFAULTS, **{k: kw[k] for k in kw if k in DEFAULTS}}
    months = int(a["months"])
    price = float(a["price_eur"])
    churn = float(a["churn"])
    growth = float(a["growth"])
    new = float(a["new_subs_m0"])
    unit = float(a["unit_cost_eur"])
    support = float(a["support_eur"])
    cac = float(a["cac_eur"])
    fixed = float(a["fixed_monthly_eur"])
    capex = float(a["capex_eur"])
    r = float(a["discount_monthly"])

    subs = 0.0
    npv = 0.0
    cum = 0.0
    rows = []
    for m in range(1, months + 1):
        new_m = new * ((1 + growth) ** (m - 1))
        subs = subs * (1 - churn) + new_m
        revenue = subs * price
        variable = subs * support + new_m * (unit + cac)
        cf = revenue - variable - fixed - (capex if m == 1 else 0.0)
        npv += cf / ((1 + r) ** m)
        cum += cf
        rows.append({"month": m, "new": round(new_m, 1), "subs": round(subs, 1),
                     "revenue": round(revenue, 1), "costs": round(variable + fixed, 1),
                     "cashflow": round(cf, 1), "cum": round(cum, 1)})

    gross_margin = (price - support) / price if price > 0 else 0.0
    ltv = (price - support) / churn if churn > 0 else float("inf")
    cac_payback_m = (unit + cac) / (price - support) if price > support else float("inf")
    breakeven_subs = fixed / (price - support) if price > support else float("inf")
    return {
        "assumptions": a,
        "npv_eur": round(npv, 2),
        "month36_subs": round(subs, 1),
        "month36_revenue": round(subs * price, 1),
        "month36_cum_cash_eur": round(cum, 1),
        "gross_margin": round(gross_margin, 3),
        "ltv_eur": round(ltv, 1),
        "cac_payback_months": round(cac_payback_m, 1) if cac_payback_m != float("inf") else None,
        "breakeven_subs": round(breakeven_subs, 1) if breakeven_subs != float("inf") else None,
        "cash_positive_month": next((x["month"] for x in rows if x["cashflow"] > 0), None),
        "verdict": "POSITIVE" if npv > 0 else "NEGATIVE",
    }
