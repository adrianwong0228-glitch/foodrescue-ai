"""Network map API (v1.4): one call to render the Food Rescue Network map."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, get_db
from ml.matching import hours_left

router = APIRouter(prefix="/api/map", tags=["map"])


@router.get("/network")
def network(db: Session = Depends(get_db)):
    """Organisations, open donations, and estimated route legs for the map.

    Routes are STRAIGHT-LINE estimates between donor and recipient of each
    accepted assignment — never actual road paths (disclosed in the payload).
    """
    orgs = db.query(Organization).all()
    markers = []
    for o in orgs:
        if o.role == "recipient":
            markers.append({
                "id": f"r{o.id}", "kind": "recipient", "name": o.name,
                "org_type": o.org_type, "lat": o.lat, "lng": o.lng,
                "weekly_demand_kg": o.demand_kg_week,
                "storage_free_kg": round(o.storage_capacity_kg - o.storage_used_kg, 1),
                "cold_chain": o.cold_chain, "is_active": o.is_active,
            })
        else:
            # donors: list their open donations inline
            dons = db.query(Donation).filter(
                Donation.donor_id == o.id, Donation.remaining_kg > 0).all()
            items = [{
                "donation_id": d.id, "title": d.title, "category": d.category,
                "remaining_kg": d.remaining_kg,
                "hours_left": round(max(hours_left(d.expires_at), 0), 1),
                "needs_cold_chain": d.needs_cold_chain,
            } for d in dons]
            markers.append({
                "id": f"d{o.id}", "kind": "donor", "name": o.name,
                "org_type": o.org_type, "lat": o.lat, "lng": o.lng,
                "open_donations": items,
                "total_open_kg": round(sum(i["remaining_kg"] for i in items), 1),
                "urgent_count": sum(1 for i in items if i["hours_left"] < 6),
            })

    # route legs: donor -> recipient per accepted assignment (straight-line est.)
    routes = []
    for a in db.query(Assignment).filter(
            Assignment.status.in_(["accepted", "completed"])).all():
        d = db.get(Donation, a.donation_id)
        if not d:
            continue
        donor = db.get(Organization, d.donor_id)
        rec = db.get(Organization, a.recipient_id)
        if not (donor and rec):
            continue
        routes.append({
            "assignment_id": a.id,
            "donor": {"name": donor.name, "lat": donor.lat, "lng": donor.lng},
            "recipient": {"name": rec.name, "lat": rec.lat, "lng": rec.lng},
            "quantity_kg": a.quantity_kg,
            "status": a.status,
        })

    return {
        "markers": markers,
        "routes": routes,
        "map_attribution": "© OpenStreetMap contributors (tiles)",
        "distance_note": "All connections are straight-line ESTIMATES, not actual road routes.",
        "disclaimer": "All locations are synthetic demo data (fictional city of Fairview).",
    }
