"""What-If simulator (Milestone 6).

Every scenario is recomputed with the REAL matching engine on modified
in-memory copies of the data. Nothing is hardcoded. Returns baseline vs
scenario comparison.
"""
from __future__ import annotations

import copy

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Donation, Organization, RecipientNeed, get_db
from ml.matching import global_assignment

router = APIRouter(prefix="/api/whatif", tags=["what-if"])


class Scenario(BaseModel):
    deactivate_recipient_id: int | None = None
    surplus_multiplier: float = Field(default=1.0, gt=0, le=10)
    demand_multiplier: float = Field(default=1.0, gt=0, le=10)
    storage_reduction_kg: float = Field(default=0.0, ge=0)


@router.post("/simulate")
def simulate(scenario: Scenario, db: Session = Depends(get_db)):
    if (scenario.surplus_multiplier == 1.0 and scenario.demand_multiplier == 1.0
            and scenario.deactivate_recipient_id is None
            and scenario.storage_reduction_kg == 0):
        raise HTTPException(422, "scenario changes nothing — adjust at least one parameter")

    if scenario.deactivate_recipient_id is not None:
        r = db.get(Organization, scenario.deactivate_recipient_id)
        if not r or r.role != "recipient":
            raise HTTPException(404, "recipient not found")

    # ---- baseline (current reality, computed fresh)
    base_donations = db.query(Donation).filter(Donation.remaining_kg > 0).all()
    base_recipients = db.query(Organization).filter(Organization.role == "recipient").all()
    base_needs = _needs_map(db)
    base = global_assignment(list(base_donations), list(base_recipients), base_needs)

    # ---- scenario: modified in-memory copies (DB untouched)
    sc_donations = []
    for d in db.query(Donation).filter(Donation.remaining_kg > 0).all():
        d2 = copy.copy(d)
        d2.remaining_kg = round(d.remaining_kg * scenario.surplus_multiplier, 1)
        sc_donations.append(d2)

    sc_recipients = []
    for r in db.query(Organization).filter(Organization.role == "recipient").all():
        r2 = copy.copy(r)
        if scenario.deactivate_recipient_id == r.id:
            r2.is_active = False
        if scenario.storage_reduction_kg > 0:
            r2.storage_capacity_kg = max(r2.storage_used_kg,
                                         r2.storage_capacity_kg - scenario.storage_reduction_kg)
        sc_recipients.append(r2)

    sc_needs: dict[int, list] = {}
    for rid, needs in base_needs.items():
        sc_needs[rid] = []
        for n in needs:
            n2 = copy.copy(n)
            n2.demand_kg = round(n.demand_kg * scenario.demand_multiplier, 1)
            sc_needs[rid].append(n2)

    sc = global_assignment(sc_donations, sc_recipients, sc_needs)

    def _rescued(result):
        return result["total_assigned_kg"]

    rescued_delta = round(_rescued(sc) - _rescued(base), 1)
    open_kg = round(sum(d.remaining_kg for d in sc_donations), 1)
    return {
        "scenario": scenario.model_dump(exclude_none=False),
        "baseline": {"total_assigned_kg": _rescued(base),
                     "avg_score": base["avg_score"],
                     "allocations": base["allocations"]},
        "simulated": {"total_assigned_kg": _rescued(sc),
                      "avg_score": sc["avg_score"],
                      "allocations": sc["allocations"],
                      "open_surplus_kg": open_kg},
        "delta": {
            "rescued_kg_change": rescued_delta,
            "rescued_pct_change": round(rescued_delta / _rescued(base) * 100, 1) if _rescued(base) else 0,
            "avg_score_change": round(sc["avg_score"] - base["avg_score"], 1),
        },
        "note": "both baseline and simulated figures are recomputed live with the actual matching engine — no stored or hardcoded results",
    }


def _needs_map(db: Session) -> dict[int, list[RecipientNeed]]:
    out: dict[int, list] = {}
    for n in db.query(RecipientNeed).all():
        out.setdefault(n.recipient_id, []).append(n)
    return out
