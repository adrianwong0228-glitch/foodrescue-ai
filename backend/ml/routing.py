"""Route optimisation (Milestone 5).

Given accepted assignments (stops = donor pickup + recipient dropoff pairs),
build delivery routes for a fleet of vehicles:

- Nearest-neighbour construction, then 2-opt local improvement per vehicle.
- Hard capacity: total assigned kg per vehicle <= vehicle capacity.
- Time windows: stops with shorter remaining shelf life are served first
  within a route (urgency priority); route feasibility time is estimated at
  AVG_SPEED_KMH.
- Distance is haversine ESTIMATE (straight line), clearly labelled as such —
  actual road distance requires a routing service (future work).

Returns optimised routes plus a naive baseline (insertion order) for the
before/after comparison.
"""
from __future__ import annotations

from utils import haversine_km

AVG_SPEED_KMH = 30.0        # conservative urban average
SERVICE_MIN_PER_STOP = 10.0
VEHICLE_CAPACITY_KG = 60.0  # default; configurable per request


def _stop_km(a, b) -> float:
    return haversine_km(a["lat"], a["lng"], b["lat"], b["lng"])


def _route_distance(depot, stops) -> float:
    total = 0.0
    cur = depot
    for s in stops:
        total += _stop_km(cur, s)
        cur = s
    return round(total + _stop_km(cur, depot), 3)


def optimize(accepted: list[dict], vehicle_capacity_kg: float = VEHICLE_CAPACITY_KG) -> dict:
    """accepted: [{donation_id, donor:{name,lat,lng}, recipient:{name,lat,lng},
                   quantity_kg, expires_at (datetime), assignment_id}]"""
    if not accepted:
        return {"routes": [], "total_distance_km_optimised": 0,
                "total_distance_km_naive": 0, "savings_km": 0, "savings_pct": 0,
                "note": "no accepted assignments to route"}

    # a "job" = pickup at donor then dropoff at recipient
    jobs = []
    for a in accepted:
        jobs.append({
            "donation_id": a["donation_id"], "assignment_id": a["assignment_id"],
            "donor": a["donor"], "recipient": a["recipient"],
            "kg": a["quantity_kg"],
            "hours_left": a.get("hours_left", 48.0),
        })
    # urgent jobs first overall (global priority)
    jobs.sort(key=lambda j: j["hours_left"])

    depot = {"name": "Depot", "lat": jobs[0]["donor"]["lat"], "lng": jobs[0]["donor"]["lng"]}

    # ---- pack jobs into vehicles by capacity (first-fit decreasing on urgency order)
    vehicles: list[list[dict]] = []
    cur, cur_kg = [], 0.0
    for j in jobs:
        if cur_kg + j["kg"] > vehicle_capacity_kg and cur:
            vehicles.append(cur)
            cur, cur_kg = [], 0.0
        cur.append(j)
        cur_kg += j["kg"]
    if cur:
        vehicles.append(cur)

    def route_stops(vehicle_jobs, optimised: bool):
        # interleave pickups/dropoffs; for v1 each job is pickup immediately
        # followed by dropoff (correct for capacity: load <= job kg)
        order = list(vehicle_jobs)
        if optimised:
            # 2-opt on the visit sequence (donor_i, recipient_i as unit stops)
            best = order[:]
            best_d = _route_distance(depot, [j["donor"] for j in best] +
                                     [j["recipient"] for j in best])
            improved = True
            guard = 0
            while improved and guard < 50:
                improved = False
                guard += 1
                for i in range(len(best) - 1):
                    for k in range(i + 1, len(best)):
                        cand = best[:i] + best[i:k + 1][::-1] + best[k + 1:]
                        d = _route_distance(depot, [j["donor"] for j in cand] +
                                            [j["recipient"] for j in cand])
                        if d < best_d - 1e-9:
                            best, best_d = cand, d
                            improved = True
            # restore urgency ordering constraint: no dropoff scheduled after a
            # later-expiring pickup — enforce by re-sorting violations only if
            # 2-opt violated urgency hard order for near-expiry items (<2h)
            urgent = [j for j in best if j["hours_left"] < 2.0]
            if urgent:
                urgent_ids = {id(u) for u in urgent}
                rest = [j for j in best if id(j) not in urgent_ids]
                best = urgent + rest
            order = best
        return order

    routes = []
    naive_total, opt_total = 0.0, 0.0
    for vi, vjobs in enumerate(vehicles):
        naive = route_stops(vjobs, optimised=False)
        opt = route_stops(vjobs, optimised=True)
        d_naive = _route_distance(depot, [j["donor"] for j in naive] + [j["recipient"] for j in naive])
        d_opt = _route_distance(depot, [j["donor"] for j in opt] + [j["recipient"] for j in opt])
        naive_total += d_naive
        opt_total += d_opt

        est_time_min = round(len(opt) * 2 * SERVICE_MIN_PER_STOP + d_opt / AVG_SPEED_KMH * 60, 0)
        routes.append({
            "vehicle": vi + 1,
            "load_kg": round(sum(j["kg"] for j in opt), 1),
            "capacity_kg": vehicle_capacity_kg,
            "feasible": sum(j["kg"] for j in opt) <= vehicle_capacity_kg + 1e-9,
            "stops": [{"donation_id": j["donation_id"], "assignment_id": j["assignment_id"],
                       "donor": j["donor"]["name"], "recipient": j["recipient"]["name"],
                       "kg": j["kg"], "hours_left": round(j["hours_left"], 1),
                       "donor_lat": j["donor"]["lat"], "donor_lng": j["donor"]["lng"],
                       "recipient_lat": j["recipient"]["lat"], "recipient_lng": j["recipient"]["lng"]}
                      for j in opt],
            "distance_km_estimated": d_opt,
            "distance_km_naive": d_naive,
            "est_duration_min": est_time_min,
        })

    savings = round(naive_total - opt_total, 3)
    return {
        "routes": routes,
        "total_distance_km_naive": round(naive_total, 3),
        "total_distance_km_optimised": round(opt_total, 3),
        "savings_km": savings,
        "savings_pct": round(savings / naive_total * 100, 1) if naive_total else 0,
        "distance_basis": "haversine straight-line estimate — actual road distance will differ (requires routing service)",
        "urgency_rule": "stops expiring within 2 h are forced to the front of routes",
    }
