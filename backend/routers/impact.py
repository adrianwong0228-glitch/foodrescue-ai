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


@router.get("/analytics")
def analytics(db: Session = Depends(get_db)):
    """v1.4 advanced allocation analytics.

    Terminology (strictly enforced):
    - allocated_kg  : accepted assignments (food committed to a recipient)
    - delivered_kg  : assignments marked completed (confirmed delivered)
    - meals/CO2e    : ESTIMATES computed from delivered-or-allocated per the
                      disclosed factors; always labelled as estimates.
    """
    donations = db.query(Donation).all()
    assigns = db.query(Assignment).filter(
        Assignment.status.in_(["accepted", "completed"])).all()
    recipients = db.query(Organization).filter(Organization.role == "recipient").all()

    total_surplus = round(sum(d.quantity_kg for d in donations), 1)
    open_surplus = round(sum(d.remaining_kg for d in donations), 1)
    allocated_kg = round(sum(a.quantity_kg for a in assigns), 1)
    delivered_kg = round(sum(a.quantity_kg for a in assigns if a.status == "completed"), 1)

    # category breakdown: allocated vs unallocated
    cat_alloc: dict[str, float] = {}
    cat_open: dict[str, float] = {}
    for d in donations:
        cat_open[d.category] = round(cat_open.get(d.category, 0) + d.remaining_kg, 1)
    for a in assigns:
        d = db.get(Donation, a.donation_id)
        if d:
            cat_alloc[d.category] = round(cat_alloc.get(d.category, 0) + a.quantity_kg, 1)
    categories = sorted(set(cat_alloc) | set(cat_open))
    category_breakdown = [{
        "category": c,
        "allocated_kg": cat_alloc.get(c, 0.0),
        "unallocated_kg": cat_open.get(c, 0.0),
    } for c in categories]

    # per-recipient distribution + coverage
    per_recipient = []
    recipients_with_alloc = 0
    total_demand = 0.0
    unmet_demand = 0.0
    for r in recipients:
        alloc = round(sum(a.quantity_kg for a in assigns if a.recipient_id == r.id), 1)
        daily_demand = round(max(r.demand_kg_week / 7, 1.0), 1)
        # weekly framing: demand measured weekly, allocation is current batch
        weekly_alloc = round(alloc, 1)
        unmet = round(max(r.demand_kg_week - weekly_alloc, 0), 1)
        total_demand += r.demand_kg_week
        unmet_demand += unmet
        if alloc > 0:
            recipients_with_alloc += 1
        per_recipient.append({
            "recipient_id": r.id, "name": r.name,
            "allocated_kg": alloc,
            "weekly_demand_kg": r.demand_kg_week,
            "unmet_demand_kg": unmet,
            "coverage_pct": round(min(weekly_alloc / r.demand_kg_week * 100, 100), 1)
            if r.demand_kg_week else 0.0,
            "storage_free_kg": round(r.storage_capacity_kg - r.storage_used_kg, 1),
        })
    per_recipient.sort(key=lambda x: -x["allocated_kg"])

    allocation_rate = round(allocated_kg / total_surplus * 100, 1) if total_surplus else 0.0

    return {
        "allocated_kg": allocated_kg,
        "delivered_kg": delivered_kg,
        "note_delivered": "delivered_kg counts only assignments marked completed — allocated food is not yet delivered food",
        "total_surplus_kg": total_surplus,
        "unallocated_surplus_kg": open_surplus,
        "allocation_rate_pct": allocation_rate,
        "recipient_coverage_pct": round(recipients_with_alloc / len(recipients) * 100, 1) if recipients else 0.0,
        "recipients_with_allocations": recipients_with_alloc,
        "total_weekly_demand_kg": round(total_demand, 1),
        "unmet_demand_kg": round(unmet_demand, 1),
        "avg_match_quality": round(sum(a.match_score for a in assigns) / len(assigns), 1) if assigns else 0.0,
        "category_breakdown": category_breakdown,
        "per_recipient": per_recipient,
        "disclaimer": ("allocated ≠ delivered; meals and CO2e are estimates using "
                       "the factors in /api/impact/factors; all data is synthetic"),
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
