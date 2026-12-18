# Algorithms

## 1. Intelligent Matching (`ml/matching.py`)

### Weighted score (0–100)

| Factor | Weight | Normalisation |
|---|---|---|
| Quantity | 0.25 | ratio of donation size to recipient daily demand, floored at 0.4 |
| Category | 0.20 | 1.0 exact registered need; 0.5 related category; 0.1 otherwise |
| Distance | 0.20 | linear 1.0 → 0.0 over 0–20 km haversine (estimate) |
| Shelf life | 0.20 | 0.2 + 0.8·min(hours/48, 1) |
| Capacity | 0.15 | fit of min(remaining, need) into free storage |

Every recommendation returns `{score, factors, reasons[], constraints[], flags[],
distance_km}`. Recipients that cannot receive a donation at all get an explicit
`unmatched_reason` (inactive, no free storage).

### Food-safety hard constraints

- Cold-chain donation → only cold-chain recipients. Violation = flag +
  API-level 409 on accept; nothing is auto-approved.
- Remaining shelf life < 2 h → "manual review" flag; accept returns 409 with
  `safety_review_required`. The `/matching/review` endpoint records the pair
  as `flagged_manual_review` for a human decision.
- Expired donations are excluded from matching entirely.

### Global assignment

All open donations × eligible recipients. Donations are splittable into 0.5 kg
lots. Pairs are sorted by score (ties: distance), then each lot is assigned
greedily with three hard checks at that instant: recipient free storage,
recipient daily demand, donation remaining quantity. Counters decrement as
lots are placed, so no allocation can ever exceed capacity or demand.
Re-running the global assignment updates existing `recommended` rows instead
of duplicating them.

## 2. Surplus prediction (`ml/predict.py`)

- Features: `[week_index, donor_id, category_id]`
- Split: **chronological** first 75 % train / last 25 % test — the model never
  sees test-window rows during training (no temporal leakage).
- Baseline: `DummyRegressor(strategy="mean")` on training data.
- Model: `GradientBoostingRegressor(n_estimators=150, max_depth=3, lr=0.08)`.
- Metrics MAE / RMSE / R² reported as computed on the held-out weeks.
  Current synthetic dataset: baseline MAE 8.87 kg (R² −0.01), GB MAE 1.83 kg,
  RMSE 2.63, R² 0.945. If GB does not beat the baseline, the UI says so
  instead of hiding it.
- Forecast: next 4 weeks per donor × category; recommendations generated from
  the model's own output (e.g. peak-surplus week).

## 3. Route optimisation (`ml/routing.py`)

- Input: accepted assignments (pickup at donor → dropoff at recipient), a
  vehicle capacity, urgency = remaining shelf life.
- Packing: first-fit into vehicles by capacity, urgency-ordered.
- Routing: nearest-neighbour order, then 2-opt improvement; a swap is kept
  only if strictly shorter, so optimised ≤ naive by construction.
- Urgency rule: any stop expiring <2 h is forced to the front of its route
  after optimisation.
- Duration estimate: 30 km/h urban average + 10 min service per stop.
- Distance basis: **haversine straight-line estimate**, labelled in the API
  response and UI. Actual road distance requires a routing service (future).

## 4. What-If (`routers/whatif.py`)

Levers: deactivate a recipient · surplus multiplier · demand multiplier ·
storage reduction. The engine copies donations/recipients/needs into memory,
applies the scenario, and runs the **same** `global_assignment` used for the
baseline. Both sides are recomputed per request; nothing is cached or
hardcoded, and the database is never written (covered by an automated test).

## 5. Assistant (`routers/assistant.py`)

Intent keywords → retrieval templates. Every number in an answer comes from a
live SQLAlchemy query executed at ask-time; answers cite their source tables.
Out-of-scope questions get an explicit "I can't answer questions outside the
application data" response. No external LLM, no invented statistics (tested).
