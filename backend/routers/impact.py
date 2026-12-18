"""Impact analytics API (Milestone 3).

All derived metrics are ESTIMATES. Conversion factors and their caveats are
exposed via /api/impact/factors so the UI can display them next to the numbers.
"""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, get_db
from utils import KG_CO2E_PER_KG_FOOD, KG_PER_MEAL, co2e_from_kg, meals_from_kg

router = APIRouter(prefix="/api/impact", tags=["impact"])

FACTOR_INFO = {
    "kg_per_meal": {
        "value": KG_PER_MEAL,
        "source": "DEMO ASSUMPTION. Common food-bank planning convention (~0.45-0.54 kg/meal; Feeding America publishes ~1.2 lb ≈ 0.54 kg). We use 0.45 kg conservatively. Not an audited or agency-verified figure.",
        "caveat": "Actual meal yield varies by food type and portion size. Treat as a demo planning assumption, not a verified conversion.",
    },
    "kg_co2e_per_kg_food": {
        "value": KG_CO2E_PER_KG_FOOD,
        "source": "DEMO ASSUMPTION. Order-of-magnitude figure consistent with published food-waste LCA ranges (~1-4+ kg CO2e/kg depending on food type). Not attributed to or verified by any agency.",
        "caveat": "Mixed food streams vary widely; treat as a demo planning assumption, not an audited value.",
    },
}


@router.get("/factors")
def factors():
    """Conversion factors + assumptions, for UI disclosure."""
    return FACTOR_INFO


@router.get("/summary")
def summary(db: Session = Depends(get_db)):
    assigns = db.query(Assignment).filter(
        Assignment.status.in_(["accepted", "completed"])).all()
    rescued = round(sum(a.quantity_kg for a in assigns), 1)
    completed = len([a for a in assigns if a.status == "completed"])
    recommended = db.query(Assignment).filter(Assignment.status == "recommended").count()
    flagged = db.query(Assignment).filter(Assignment.status == "flagged_manual_review").count()
    donors = db.query(Organization).filter(Organization.role == "donor").count()
    recipients = db.query(Organization).filter(Organization.role == "recipient").count()
    donations = db.query(Donation).count()
    open_kg = round(sum(d.remaining_kg for d in db.query(Donation).all()), 1)

    return {
        "rescued_kg": rescued,
        "meals_equivalent_estimate": meals_from_kg(rescued),
        "co2e_kg_avoided_estimate": co2e_from_kg(rescued),
        "assignments_accepted": len(assigns),
        "assignments_completed": completed,
        "assignments_recommended": recommended,
        "assignments_flagged_review": flagged,
        "donors": donors, "recipients": recipients,
        "donations_total": donations,
        "open_surplus_kg": open_kg,
        "completion_rate": round(completed / len(assigns), 3) if assigns else 0.0,
        "match_efficiency": round(len(assigns) / (len(assigns) + recommended + flagged), 3)
        if (len(assigns) + recommended + flagged) else 0.0,
        "disclaimer": "meals and CO2e figures are estimates based on the factors in /api/impact/factors; all underlying data is synthetic.",
    }


@router.get("/trends")
def trends(db: Session = Depends(get_db)):
    """Weekly rescued-kg trend from assignment timestamps."""
    assigns = db.query(Assignment).filter(
        Assignment.status.in_(["accepted", "completed"])).all()
    weeks: dict[str, float] = {}
    for a in assigns:
        created = a.created_at
        if created is None:
            continue
        monday = (created - dt.timedelta(days=created.weekday())).date()
        key = monday.isoformat()
        weeks[key] = round(weeks.get(key, 0) + a.quantity_kg, 1)
    return [{"week": k, "rescued_kg": v} for k, v in sorted(weeks.items())]


@router.get("/by_category")
def by_category(db: Session = Depends(get_db)):
    assigns = db.query(Assignment).filter(
        Assignment.status.in_(["accepted", "completed"])).all()
    cats: dict[str, float] = {}
    for a in assigns:
        d = db.get(Donation, a.donation_id)
        if d:
            cats[d.category] = round(cats.get(d.category, 0) + a.quantity_kg, 1)
    return [{"category": k, "rescued_kg": v} for k, v in sorted(cats.items())]
