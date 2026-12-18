"""Plan execution endpoint (v1.1): commit an optimiser plan as accepted assignments.

Re-validates every hard constraint at execution time (donation remaining,
recipient free storage, daily demand, cold chain, expiry) inside one DB
transaction, and skips/rejects pairs that became invalid since the plan was
generated. Duplicate protection: a donation-recipient pair already accepted
or flagged cannot be accepted again via the plan.
"""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, get_db
from ml.matching import hours_left
from utils import co2e_from_kg, meals_from_kg

router = APIRouter(prefix="/api/plan", tags=["plan"])


class PlanItem(BaseModel):
    donation_id: int
    recipient_id: int
    quantity_kg: float = Field(gt=0)


class PlanRequest(BaseModel):
    items: list[PlanItem] = Field(min_length=1)


@router.post("/execute")
def execute_plan(req: PlanRequest, db: Session = Depends(get_db)):
    """Execute an allocation plan with full re-validation.

    Returns per-item results (executed / skipped with reason) so the UI can
    show exactly what committed and what was rejected. All executed items are
    committed atomically; any item that fails validation is skipped, not a
    rollback (partial execution is the safe default for perishable food).
    """
    results = []
    executed_kg = 0.0
    seen_pairs: set[tuple[int, int]] = set()

    # precompute per-recipient consumption within this plan (respect demand+storage)
    plan_demand: dict[int, float] = {}
    plan_storage: dict[int, float] = {}

    for item in req.items:
        key = (item.donation_id, item.recipient_id)
        d = db.get(Donation, item.donation_id)
        r = db.get(Organization, item.recipient_id)

        if key in seen_pairs:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": "duplicate pair within the same plan"})
            continue
        seen_pairs.add(key)

        if not d or not r or r.role != "recipient":
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": "donation or recipient not found"})
            continue

        # duplicate protection: existing active assignment for this pair
        dup = db.query(Assignment).filter(
            Assignment.donation_id == item.donation_id,
            Assignment.recipient_id == item.recipient_id,
            Assignment.status.in_(["recommended", "accepted", "flagged_manual_review"]),
        ).first()
        if dup is not None:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": f"pair already has an assignment (#{dup.id}, {dup.status})"})
            continue

        # safety re-validation
        if hours_left(d.expires_at) <= 0:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": "donation expired since plan generation"})
            continue
        if d.needs_cold_chain and not r.cold_chain:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": "cold-chain mismatch — manual review required"})
            continue
        if hours_left(d.expires_at) < 2.0:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": "shelf life < 2 h — manual review required"})
            continue

        free = r.storage_capacity_kg - r.storage_used_kg - plan_storage.get(r.id, 0.0)
        demand = max(r.demand_kg_week / 7, 1.0) - plan_demand.get(r.id, 0.0)

        if item.quantity_kg > d.remaining_kg + 1e-9:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": f"exceeds donation remaining ({d.remaining_kg} kg)"})
            continue
        if item.quantity_kg > free + 1e-9:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": f"exceeds recipient free storage ({round(free,1)} kg)"})
            continue
        if item.quantity_kg > demand + 1e-9:
            results.append({**item.model_dump(), "status": "skipped",
                            "reason": f"exceeds recipient daily demand ({round(demand,1)} kg)"})
            continue

        # commit
        a = Assignment(donation_id=d.id, recipient_id=r.id,
                       quantity_kg=item.quantity_kg,
                       match_score=0.0,  # scores live on the recommendation; execution records quantity
                       explanation="executed from optimiser plan",
                       status="accepted")
        db.add(a)
        d.remaining_kg = round(d.remaining_kg - item.quantity_kg, 1)
        if d.remaining_kg <= 0:
            d.status = "fully_matched"
        else:
            d.status = "partially_matched"
        r.storage_used_kg = round(r.storage_used_kg + item.quantity_kg, 1)
        plan_storage[r.id] = plan_storage.get(r.id, 0.0) + item.quantity_kg
        plan_demand[r.id] = plan_demand.get(r.id, 0.0) + item.quantity_kg
        executed_kg += item.quantity_kg
        results.append({**item.model_dump(), "status": "executed",
                        "assignment_id": a.id,
                        "donation_remaining_kg": d.remaining_kg})

    db.commit()
    return {
        "executed_count": sum(1 for x in results if x["status"] == "executed"),
        "skipped_count": sum(1 for x in results if x["status"] == "skipped"),
        "executed_kg": round(executed_kg, 1),
        "meals_equivalent_estimate": meals_from_kg(executed_kg),
        "co2e_kg_avoided_estimate": co2e_from_kg(executed_kg),
        "items": results,
        "note": "estimates use disclosed demo factors; all quantities re-validated at execution time",
    }
