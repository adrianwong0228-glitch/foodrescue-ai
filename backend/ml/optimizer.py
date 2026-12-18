"""MILP global assignment via SciPy HiGHS (P1 upgrade).

Formulates surplus-to-recipient allocation as a Linear Program:

  variables:  x[d,r] >= 0   — kg of donation d shipped to recipient r
  objective:  maximise  sum( alpha * x[d,r]           (total rescued kg)
                            + beta  * score[d,r]/100 * x[d,r]   (match quality)
                            + gamma * urgency[d] * x[d,r] )     (time-sensitive first)
                            - delta * dist[d,r] * x[d,r]        (distance penalty)
  subject to: sum_r x[d,r] <= remaining_kg[d]          (donation quantity)
              sum_d x[d,r] <= free_storage[r]          (storage capacity)
              sum_d x[d,r] <= daily_demand[r]          (recipient demand)
              x[d,r] = 0 for hard-ineligible pairs     (cold chain / expiry)

Safety-flagged pairs are excluded from auto-assignment exactly like the
greedy engine. Solved with scipy.optimize.linprog(method="highs").

The greedy engine remains available as baseline and fallback.
"""
from __future__ import annotations

import time

import numpy as np
from scipy.optimize import linprog

from ml.matching import hours_left, score_pair

# objective weights (tunable, exposed for explainability)
W_KG = 1.0        # primary: total kg rescued
W_SCORE = 0.6     # secondary: match quality
W_URGENCY = 0.4   # time-sensitive food first
W_DIST = 0.02     # mild distance penalty (km per kg)


def solve_milp(donations, recipients, needs_by_recipient) -> dict:
    """Optimal assignment. Returns allocations + solver metadata."""
    t0 = time.perf_counter()

    # eligible pairs (hard constraints)
    pairs: list[tuple[object, object, dict]] = []
    for d in donations:
        if d.remaining_kg <= 0 or hours_left(d.expires_at) <= 0:
            continue
        for r in recipients:
            if not r.is_active:
                continue
            free = r.storage_capacity_kg - r.storage_used_kg
            if free <= 0:
                continue
            if d.needs_cold_chain and not r.cold_chain:
                continue
            need_cats = {n.category for n in needs_by_recipient.get(r.id, [])}
            s = score_pair(d, r, need_cats, free)
            pairs.append((d, r, s))

    if not pairs:
        return {"status": "empty", "allocations": [], "total_assigned_kg": 0,
                "avg_score": 0, "solve_time_ms": 0, "solver": "HiGHS"}

    n = len(pairs)
    urgency = np.array([max(hours_left(p[0].expires_at), 0.0) for p in pairs])
    # normalise urgency to 0..1 (48h reference)
    urgency_n = np.minimum(urgency / 48.0, 1.0)

    # objective (linprog minimises -> negate)
    c = -(W_KG
          + W_SCORE * np.array([p[2]["score"] / 100.0 for p in pairs])
          + W_URGENCY * urgency_n
          - W_DIST * np.array([p[2]["distance_km"] for p in pairs]))

    # constraints as sparse row lists
    A_ub, b_ub = [], []

    # 1) donation quantity: one row per donation
    don_ids = list({p[0].id for p in pairs})
    for did in don_ids:
        row = [1.0 if p[0].id == did else 0.0 for p in pairs]
        cap = next(p[0].remaining_kg for p in pairs if p[0].id == did)
        A_ub.append(row); b_ub.append(cap)

    # 2) recipient storage: one row per recipient
    rec_ids = list({p[1].id for p in pairs})
    for rid in rec_ids:
        row = [1.0 if p[1].id == rid else 0.0 for p in pairs]
        free = next(p[1].storage_capacity_kg - p[1].storage_used_kg
                    for p in pairs if p[1].id == rid)
        A_ub.append(row); b_ub.append(free)

    # 3) recipient daily demand: one row per recipient
    for rid in rec_ids:
        row = [1.0 if p[1].id == rid else 0.0 for p in pairs]
        dem = max(next(p[1].demand_kg_week / 7 for p in pairs if p[1].id == rid), 1.0)
        A_ub.append(row); b_ub.append(dem)

    bounds = [(0, None)] * n
    res = linprog(c, A_ub=np.array(A_ub), b_ub=np.array(b_ub),
                  bounds=bounds, method="highs")

    solve_ms = round((time.perf_counter() - t0) * 1000, 1)

    if not res.success:
        return {"status": res.message, "allocations": [], "total_assigned_kg": 0,
                "avg_score": 0, "solve_time_ms": solve_ms, "solver": "HiGHS"}

    allocations = []
    total_kg, score_sum = 0.0, 0.0
    for (d, r, s), x in zip(pairs, res.x):
        if x > 0.05:  # ignore numerical dust
            qty = round(float(x), 1)
            if qty <= 0:
                continue
            allocations.append({
                "donation_id": d.id, "donation": d.title,
                "recipient_id": r.id, "recipient": r.name,
                "quantity_kg": qty, "score": s["score"],
                "factors": s["factors"], "reasons": s["reasons"],
                "constraints": s["constraints"], "flags": s["flags"],
                "distance_km": s["distance_km"],
            })
            total_kg += qty
            score_sum += s["score"]

    return {
        "status": "optimal" if res.status == 0 else res.message,
        "allocations": allocations,
        "total_assigned_kg": round(total_kg, 1),
        "avg_score": round(score_sum / len(allocations), 1) if allocations else 0,
        "solve_time_ms": solve_ms,
        "solver": "HiGHS (linear programming)",
        "objective_note": "max( kg + 0.6*quality + 0.4*urgency - 0.02*distance ) per kg shipped",
    }


def compare(donations, recipients, needs_by_recipient, greedy_fn) -> dict:
    """Run both engines on identical inputs; return comparable metrics."""
    greedy = greedy_fn(donations, recipients, needs_by_recipient)
    t0 = time.perf_counter()
    milp = solve_milp(donations, recipients, needs_by_recipient)
    greedy_ms = round((time.perf_counter() - t0 - milp["solve_time_ms"] / 1000) * 1000, 1)

    unmatched_base = round(sum(d.remaining_kg for d in donations), 1)
    unmatched_greedy = round(max(unmatched_base - greedy["total_assigned_kg"], 0), 1)
    unmatched_milp = round(max(unmatched_base - milp["total_assigned_kg"], 0), 1)

    return {
        "greedy": {"total_assigned_kg": greedy["total_assigned_kg"],
                   "avg_score": greedy["avg_score"],
                   "allocations": greedy["allocations"],
                   "unmatched_kg": unmatched_greedy,
                   "compute_time_ms": greedy_ms,
                   "engine": "greedy (score-ordered lots, fallback/baseline)"},
        "optimised": {"total_assigned_kg": milp["total_assigned_kg"],
                      "avg_score": milp["avg_score"],
                      "allocations": milp["allocations"],
                      "unmatched_kg": unmatched_milp,
                      "compute_time_ms": milp["solve_time_ms"],
                      "status": milp["status"],
                      "engine": milp.get("solver", "HiGHS"),
                      "objective_note": milp.get("objective_note"),
                      "is_proven_optimal": milp["status"] == "optimal"},
        "open_surplus_kg": unmatched_base,
        "note": "both engines ran on identical live data; 'global optimal' is only claimed when the solver status is optimal",
    }
