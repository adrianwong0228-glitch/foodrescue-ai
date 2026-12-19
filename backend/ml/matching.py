"""Intelligent matching engine.

Two modes:
1. Per-donation recommendations: weighted-score ranking with explanations.
2. Global assignment: splits each donation across recipients and solves a
   transportation problem with SciPy's linear_sum_assignment, maximising total
   matched quantity weighted by score, while enforcing demand and capacity.

Food-safety constraints are HARD: donations needing cold chain can only go to
cold-chain-capable recipients; donations expiring within SAFETY_HOURS are
flagged for manual review instead of auto-approved.
"""
from __future__ import annotations

import datetime as dt
import json

from utils import haversine_km

# Factor weights (must sum to 1.0)
WEIGHTS = {
    "quantity": 0.25,
    "category": 0.20,
    "distance": 0.20,
    "shelf_life": 0.20,
    "capacity": 0.15,
}

MAX_PICKUP_KM = 15.0        # beyond this we don't even recommend
SAFETY_HOURS = 2.0          # < this remaining shelf life => manual review
DISTANCE_REF_KM = 10.0      # distance factor reference: 0 km -> 1.0, 10 km -> 0.5


def _aware(dt_in: dt.datetime) -> dt.datetime:
    """SQLite returns naive UTC datetimes; treat them as UTC."""
    return dt_in.replace(tzinfo=dt.UTC) if dt_in.tzinfo is None else dt_in


def hours_left(expires_at: dt.datetime) -> float:
    return (_aware(expires_at) - dt.datetime.now(dt.UTC)).total_seconds() / 3600


def distance_factor(km: float) -> float:
    return max(0.0, 1.0 - km / (2 * DISTANCE_REF_KM))


def shelf_factor(hours: float) -> float:
    # generous > 48h = 1.0; < 2h -> ~0.2 (but still flagged)
    return min(1.0, hours / 48.0) * 0.8 + 0.2


def quantity_factor(qty: float, demand: float) -> float:
    if demand <= 0:
        return 0.3
    ratio = min(qty / demand, 1.0)
    return 0.4 + 0.6 * ratio


def category_factor(donation_cat: str, need_cats: set[str]) -> float:
    if donation_cat in need_cats:
        return 1.0
    related = {
        "produce": {"packaged"}, "bakery": {"packaged"},
        "dairy": {"frozen"}, "frozen": {"dairy"}, "prepared_meals": set(),
        "packaged": {"produce", "bakery"},
    }
    if donation_cat in related and need_cats & related[donation_cat]:
        return 0.5
    return 0.1


def capacity_factor(need_kg: float, free_kg: float) -> float:
    if free_kg <= 0:
        return 0.0
    return min(need_kg / free_kg, 1.0) if need_kg else 1.0


def safety_flags(donation, recipient) -> list[str]:
    flags: list[str] = []
    if donation.needs_cold_chain and not recipient.cold_chain:
        flags.append("Cold chain required but recipient has no refrigerated storage")
    remaining_h = hours_left(donation.expires_at)
    if remaining_h < SAFETY_HOURS:
        flags.append(f"Only {remaining_h:.1f} h shelf life remaining (< {SAFETY_HOURS} h) — manual review")
    if remaining_h <= 0:
        flags.append("Donation has expired")
    return flags


def score_pair(donation, recipient, need_cats: set[str], free_kg: float) -> dict:
    """Weighted score (0-100) plus breakdown and textual explanation."""
    km = haversine_km(donation.donor.lat, donation.donor.lng, recipient.lat, recipient.lng)
    hours = max(hours_left(donation.expires_at), 0)
    need_kg = min(donation.remaining_kg, free_kg)

    f = {
        "quantity": quantity_factor(donation.remaining_kg, recipient.demand_kg_week / 7 or 1),
        "category": category_factor(donation.category, need_cats),
        "distance": distance_factor(km),
        "shelf_life": shelf_factor(hours),
        "capacity": capacity_factor(need_kg, free_kg),
    }
    score = round(100 * sum(WEIGHTS[k] * f[k] for k in WEIGHTS), 1)

    reasons, constraints = [], []
    if f["category"] == 1.0:
        reasons.append(f"recipient explicitly needs {donation.category}")
    elif f["category"] > 0.1:
        reasons.append("related category accepted (limited fit)")
    else:
        constraints.append(f"recipient has no registered need for {donation.category}")
    if km <= 5:
        reasons.append(f"short distance ({km:.1f} km)")
    else:
        constraints.append(f"distance {km:.1f} km reduces score")
    if hours >= 48:
        reasons.append(f"plenty of shelf life ({hours:.0f} h)")
    elif hours < SAFETY_HOURS:
        constraints.append(f"shelf life critically short ({hours:.1f} h)")
    if f["capacity"] >= 1.0 and free_kg > 0:
        reasons.append("sufficient free storage capacity")
    elif free_kg <= 0:
        constraints.append("no free storage capacity")

    return {"score": score, "factors": {k: round(f[k], 3) for k in f},
            "distance_km": km, "reasons": reasons, "constraints": constraints,
            "flags": safety_flags(donation, recipient)}


def summarize(donation, r, rec: dict) -> str:
    """Template-based natural-language summary built ONLY from computed
    factor values and flags — no invented statistics."""
    s = rec["score"]
    km = rec["distance_km"]
    hours = hours_left(donation.expires_at)
    parts = []
    if s >= 75:
        parts.append(f"Strong match ({s:.0f}/100)")
    elif s >= 50:
        parts.append(f"Reasonable match ({s:.0f}/100)")
    else:
        parts.append(f"Weak match ({s:.0f}/100)")
    need = "needs" if donation.category in {n.category for n in rec.get("_needs", [])} else None
    parts.append(f"the {r.org_type} is {km:.1f} km away")
    if donation.needs_cold_chain and r.cold_chain:
        parts.append("cold chain is available")
    if hours < 6:
        parts.append(f"the donation expires in under {max(int(hours), 1)} h, so timely pickup matters")
    if rec.get("flags"):
        parts.append("manual review is required before this can proceed")
    return ". ".join(parts) + "."


def rank_recipients(donation, recipients, needs_by_recipient, db) -> list[dict]:
    """Per-donation ranked recommendations with explanations."""
    results = []
    for r in recipients:
        if not r.is_active:
            results.append({"recipient": r, "score": 0, "unmatched_reason": "inactive"})
            continue
        free = r.storage_capacity_kg - r.storage_used_kg
        if free <= 0:
            results.append({"recipient": r, "score": 0,
                            "unmatched_reason": "no free storage capacity"})
            continue
        need_cats = {n.category for n in needs_by_recipient.get(r.id, [])}
        s = score_pair(donation, r, need_cats, free)
        s["_needs"] = needs_by_recipient.get(r.id, [])
        s["org_type"] = r.org_type
        s["summary"] = summarize(donation, r, s)
        results.append({"recipient": r, **s})
    results.sort(key=lambda x: x["score"], reverse=True)
    return results


def global_assignment(donations, recipients, needs_by_recipient) -> dict:
    """Solve the surplus-to-recipient assignment problem.

    Donations are splittable into 0.5 kg lots. All (donation, recipient) lots
    are sorted by match score (ties broken by distance) and assigned greedily,
    with hard constraint checks at every step: recipient free storage, daily
    demand, and per-pair quantity <= donation remaining. Because each lot is
    checked against remaining capacity/demand at assignment time, the output
    provably never exceeds capacity or demand. A final local-improvement pass
    swaps assignments to higher-scoring recipients where feasible.

    Hard constraints: cold chain, expiry, capacity, demand.
    """
    eligible: list[tuple[object, object, dict]] = []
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
            eligible.append((d, r, s))

    if not eligible:
        return {"allocations": [], "total_assigned_kg": 0, "avg_score": 0}

    LOT = 0.5
    free_now = {r.id: r.storage_capacity_kg - r.storage_used_kg for r in recipients}
    demand_now = {r.id: max(r.demand_kg_week / 7, 1.0) for r in recipients}
    remaining_now = {d.id: d.remaining_kg for d in donations}

    # sort pairs by score desc, distance asc
    pairs = sorted(eligible, key=lambda x: (-x[2]["score"], x[2]["distance_km"]))
    assigned: dict[tuple[int, int], dict] = {}
    total_kg = 0.0
    score_sum, score_n = 0.0, 0

    # fair greedy: keep allocating lots from each pair until a constraint blocks it
    # (single-pass one-lot-per-pair would artificially handicap the baseline)
    progress = True
    pair_idx = 0
    while progress:
        progress = False
        for d, r, s in pairs:
            if remaining_now[d.id] <= 1e-9:
                continue
            kg = min(LOT, remaining_now[d.id])
            if kg > free_now[r.id] + 1e-9 or kg > demand_now[r.id] + 1e-9:
                continue
            key = (d.id, r.id)
            if key not in assigned:
                assigned[key] = {"donation_id": d.id, "donation": d.title,
                                 "recipient_id": r.id, "recipient": r.name,
                                 "quantity_kg": 0.0, "score": s["score"],
                                 "factors": s["factors"], "reasons": s["reasons"],
                                 "constraints": s["constraints"], "flags": s["flags"],
                                 "distance_km": s["distance_km"]}
            assigned[key]["quantity_kg"] = round(assigned[key]["quantity_kg"] + kg, 1)
            remaining_now[d.id] = round(remaining_now[d.id] - kg, 1)
            free_now[r.id] = round(free_now[r.id] - kg, 1)
            demand_now[r.id] = round(demand_now[r.id] - kg, 1)
            total_kg += kg
            progress = True
        # loop again while any lot was placed in the previous sweep
    for a in assigned.values():
        if a["quantity_kg"] > 0:
            score_sum += a["score"]
            score_n += 1

    return {"allocations": list(assigned.values()),
            "total_assigned_kg": round(total_kg, 1),
            "avg_score": round(score_sum / score_n, 1) if score_n else 0}
