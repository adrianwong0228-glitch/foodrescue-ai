# FoodRescue AI — Architecture

## Overview

```
┌────────────────────────────┐        ┌─────────────────────────────────┐
│  Frontend (React 19 + TS)  │  HTTP  │  Backend (FastAPI, port 8000)   │
│  Vite · Tailwind v4        │ ─────► │                                 │
│  Recharts · React Router   │        │  routers/                       │
│  port 5180 (dev)           │        │   ├─ management.py  CRUD        │
└────────────────────────────┘        │   ├─ matching.py    matching    │
                                      │   ├─ impact.py      analytics   │
                                      │   ├─ prediction.py  ML forecast  │
                                      │   ├─ routing.py     VRP          │
                                      │   ├─ whatif.py      simulation   │
                                      │   └─ assistant.py   grounded QA  │
                                      │                                  │
                                      │  ml/                             │
                                      │   ├─ matching.py  scoring+assign │
                                      │   ├─ predict.py   sklearn GB     │
                                      │   └─ routing.py   NN + 2-opt     │
                                      │                                  │
                                      │  SQLite (foodrescue.db)          │
                                      └─────────────────────────────────┘
```

## Data model

| Table | Purpose |
|---|---|
| `organizations` | donors (restaurants/supermarkets) and recipients (charities) with coordinates, storage capacity, cold-chain flag |
| `donations` | surplus food with quantity, remaining_kg, expiry, cold-chain requirement, status |
| `recipient_needs` | category-level demand registered by recipients |
| `assignments` | matches: score, factor breakdown, explanation, status (recommended/accepted/flagged) |
| `impact_logs` | per-assignment rescued kg + meal/CO2e estimates |
| `surplus_history` | 12 weeks of weekly surplus per donor/category — prediction training data |

## Key design decisions

1. **Food safety is a hard constraint, not a score component.** Cold-chain
   mismatch and <2 h shelf life block auto-acceptance at the API layer (409
   `safety_review_required`). The AI never auto-approves; flagged pairs go to
   `manual review`.
2. **Explainability by construction.** Every score carries its factor
   breakdown, textual reasons and constraints; unmatched recipients get an
   explicit `unmatched_reason`.
3. **Chronological train/test split** for prediction — no temporal leakage.
   Baseline (training mean) is always compared against Gradient Boosting so
   judges see honest model value.
4. **What-If recomputes live.** Simulated scenarios run the real matching
   engine over in-memory copies; the database is never mutated (tested).
5. **All derived metrics are labelled estimates.** Conversion factors and
   caveats are exposed at `/api/impact/factors`; no false EPA/WRAP attribution.
6. **Distance is haversine straight-line**, explicitly labelled; road distance
   would require a routing service (future work).
7. **Zero paid APIs.** SQLite, scikit-learn, SciPy, OSM tiles, no external LLM
   — the assistant is retrieval-based over live application data.

## Assignment algorithm

Donations are splittable into 0.5 kg lots. Candidate (donation, recipient)
pairs are sorted by weighted score (ties by distance), then allocated
greedily with hard checks at each step against: recipient free storage,
daily demand, and the donation's remaining quantity. Because each lot is
validated against current counters, capacity/demand violations are
structurally impossible. See `ml/matching.py::global_assignment`.

## Route optimisation

Per vehicle: nearest-neighbour construction then 2-opt improvement (accepted
only when strictly better, so optimised distance ≤ naive). Jobs are packed
first-fit into vehicles by capacity; stops expiring <2 h are forced to the
route front. Duration estimate: 30 km/h urban average + 10 min per stop.

## Testing

52 pytest cases across management, matching, impact, prediction, routing,
what-if and assistant, covering normal / boundary / error / safety paths.
Run: `cd backend && python -m pytest tests/ -q`
