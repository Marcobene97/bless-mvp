# Bless — owner interview guide (v0.1)

Goal: 20 owner interviews in 14 days. 15 minutes each. Record answers in the
`interview` log — one line per interview. Do not pitch the product until the
last question; you are testing whether the pain exists, not selling.

## Screen (2 min)
1. What pets do you have, and how old are they? Any ongoing condition?
2. When did your pet last see a vet? Why?

## Pain (7 min)
3. Tell me about the last time you worried something was wrong with your pet
   before a vet visit. What did you notice first? What did you do?
4. How did you decide whether to wait or call the vet? How long did that take?
5. What would have helped you decide sooner?
6. Have you ever used a tracker, camera or smart bowl? Which, and did it help?
7. On a scale of 0–5: how much did that uncertainty cost you (stress, money,
   a late diagnosis)? Record as `pain`.

## Purchase (4 min)
8. If a collar-based service flagged "resting heart rate up and activity down
   for 3 nights — call your vet", what would you pay per month?
   Record `wtp` (EUR). Ask: why that number?

## Wrap (2 min)
- Ask for one referral to another owner of a senior/chronic-condition pet.
- Do not promise availability, a device, or medical accuracy.

## Scoring
- `pain` = 0–5 from Q7. `wtp` = EUR/month from Q8.
- Gate (`python3 -m bless_mvp gate`): GO when owners ≥ 20 AND pain≥4 rate
  ≥ 60% AND WTP ≥ €19 rate ≥ 30%. Else WAIT and re-scope.
- Example:
  `python3 -m bless_mvp interview --role owner --pain 4 --wtp 19 --note "quote"`
