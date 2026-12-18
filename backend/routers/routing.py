"""Routing API (Milestone 5)."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, get_db
from ml.matching import hours_left
from ml.routing import optimize

router = APIRouter(prefix="/api/routing", tags=["routing"])


class OptimizeRequest(BaseModel):
    vehicle_capacity_kg: float = Field(gt=0, le=5000, default=60.0)


def _collect_accepted(db: Session) -> list[dict]:
    out = []
    for a in db.query(Assignment).filter(
            Assignment.status.in_(["accepted", "completed"])).all():
        d = db.get(Donation, a.donation_id)
        r = db.get(Organization, a.recipient_id)
        donor = db.get(Organization, d.donor_id) if d else None
        if not (d and r and donor):
            continue
        out.append({
            "assignment_id": a.id, "donation_id": d.id,
            "donor": {"name": donor.name, "lat": donor.lat, "lng": donor.lng},
            "recipient": {"name": r.name, "lat": r.lat, "lng": r.lng},
            "quantity_kg": a.quantity_kg,
            "expires_at": d.expires_at,
            "hours_left": max(hours_left(d.expires_at), 0.0),
        })
    return out


@router.post("/optimize")
def optimize_routes(req: OptimizeRequest, db: Session = Depends(get_db)):
    return optimize(_collect_accepted(db), req.vehicle_capacity_kg)
