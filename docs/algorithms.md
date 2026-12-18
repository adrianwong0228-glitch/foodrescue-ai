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

### Plan execution (`routers/plan.py`)

The optimiser's allocations can be committed as accepted assignments via
`POST /api/plan/execute`. Every item is **re-validated at execution time**
(donation remaining, recipient free storage incl. intra-plan consumption,
daily demand, cold chain, expiry, duplicate pairs) and invalid items are
skipped with an explicit reason; valid items commit atomically. This makes
plan generation and plan execution independent, which is the safe order for
perishable food.

## 2b. Fairness benchmark (`tests/benchmark_fairness.py`)

32 synthetic scenarios (seed 123) covering tight/loose capacity, low/high
demand, urgent perishables, cold-chain mismatches, inactive and zero-capacity
recipients. Both engines receive deep-copied identical inputs and are scored
by the same post-hoc metrics. Results after a fairness audit fixed a greedy implementation bug (the
baseline had been allocating only one 0.5 kg lot per donation-recipient
pair; it now allocates lots until a constraint blocks it — 68 tests still
pass, and the *reported* solver advantage dropped dramatically):

- solver proven optimal in **32/32** scenarios
- aggregate rescued kg: greedy 838.3 vs solver 848.2 — **+1.2 %**
- per-scenario: solver better in 11/32, ties 21/32, greedy wins 0/32
- mean per-scenario kg improvement +1.1 % (median 0 %), best case +10.3 %
- average match-score delta **+5.8 points** (solver consistently picks
  equal-quantity plans with higher match quality)
- earlier "+446 % / +151 %" figures were artefacts of the unfair baseline
  and are retracted

**Wording rule:** "optimal" refers to the solver's proven optimum of *this
objective function* (kg + 0.6·quality + 0.4·urgency − 0.02·distance per kg).
It does NOT claim the maximum theoretically rescuable food — a different
weighting could trade score for raw kg. All percentages are synthetic-data
results.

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
