"""Donation and recipient management APIs (Milestone 1)."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, RecipientNeed, get_db

router = APIRouter(prefix="/api")

VALID_CATEGORIES = {"produce", "bakery", "dairy", "prepared_meals", "packaged", "frozen"}


class DonationIn(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    category: str
    quantity_kg: float = Field(gt=0, le=2000)
    needs_cold_chain: bool = False
    expires_in_hours: float = Field(gt=0, le=24 * 14)
    notes: str = ""
    donor_id: int | None = None  # optional explicit donor; defaults to first donor (demo mode)


class RecipientIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    org_type: str = "charity"
    address: str = ""
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    demand_kg_week: float = Field(ge=0, default=0)
    storage_capacity_kg: float = Field(ge=0, default=0)
    cold_chain: bool = False
    contact: str = ""


class NeedIn(BaseModel):
    recipient_id: int
    category: str
    demand_kg: float = Field(ge=0, le=2000)
    accepts_cold_chain: bool = True


@router.get("/donations")
def list_donations(status: str | None = None, db: Session = Depends(get_db)):
    q = db.query(Donation).order_by(Donation.created_at.desc())
    if status:
        q = q.filter(Donation.status == status)
    out = []
    for d in q.all():
        donor = db.get(Organization, d.donor_id)
        out.append({
            "id": d.id, "title": d.title, "category": d.category,
            "quantity_kg": d.quantity_kg, "remaining_kg": d.remaining_kg,
            "needs_cold_chain": d.needs_cold_chain,
            "expires_at": d.expires_at.isoformat() + "Z",
            "status": d.status, "notes": d.notes,
            "is_synthetic": d.is_synthetic,
            "donor": {"id": donor.id, "name": donor.name, "org_type": donor.org_type,
                      "lat": donor.lat, "lng": donor.lng} if donor else None,
        })
    return out


@router.post("/donations", status_code=201)
def create_donation(payload: DonationIn, db: Session = Depends(get_db)):
    if payload.category not in VALID_CATEGORIES:
        raise HTTPException(422, f"category must be one of {sorted(VALID_CATEGORIES)}")
    if payload.donor_id is not None:
        donor = db.get(Organization, payload.donor_id)
        if not donor or donor.role != "donor":
            raise HTTPException(404, "Donor organisation not found")
    else:
        # Demo mode: no auth yet, fall back to the first donor.
        donor = db.query(Organization).filter(Organization.role == "donor").first()
        if donor is None:
            raise HTTPException(400, "No donor organisation exists; seed the database first.")
    now = dt.datetime.now(dt.UTC)
    d = Donation(
        donor_id=donor.id, title=payload.title, category=payload.category,
        quantity_kg=payload.quantity_kg, remaining_kg=payload.quantity_kg,
        needs_cold_chain=payload.needs_cold_chain,
        expires_at=now + dt.timedelta(hours=payload.expires_in_hours),
        notes=payload.notes, is_synthetic=False,
    )
    db.add(d)
    db.commit()
    return {"id": d.id, "status": d.status}


@router.delete("/donations/{donation_id}")
def delete_donation(donation_id: int, db: Session = Depends(get_db)):
    d = db.get(Donation, donation_id)
    if not d:
        raise HTTPException(404, "Donation not found")
    if db.query(Assignment).filter(Assignment.donation_id == donation_id,
                                   Assignment.status.in_(["accepted", "completed"])).count():
        raise HTTPException(409, "Donation has accepted assignments and cannot be deleted")
    db.delete(d)
    db.commit()
    return {"ok": True}


@router.get("/recipients")
def list_recipients(db: Session = Depends(get_db)):
    out = []
    for r in db.query(Organization).filter(Organization.role == "recipient").all():
        needs = db.query(RecipientNeed).filter(RecipientNeed.recipient_id == r.id).all()
        out.append({
            "id": r.id, "name": r.name, "org_type": r.org_type, "address": r.address,
            "lat": r.lat, "lng": r.lng, "demand_kg_week": r.demand_kg_week,
            "storage_capacity_kg": r.storage_capacity_kg,
            "storage_used_kg": r.storage_used_kg,
            "storage_free_kg": round(r.storage_capacity_kg - r.storage_used_kg, 1),
            "cold_chain": r.cold_chain, "is_active": r.is_active,
            "is_synthetic": r.is_synthetic,
            "needs": [{"category": n.category, "demand_kg": n.demand_kg,
                       "accepts_cold_chain": n.accepts_cold_chain} for n in needs],
        })
    return out


@router.post("/recipients", status_code=201)
def create_recipient(payload: RecipientIn, db: Session = Depends(get_db)):
    o = Organization(role="recipient", is_synthetic=False, **payload.model_dump())
    db.add(o)
    db.commit()
    return {"id": o.id}


@router.post("/needs", status_code=201)
def create_need(payload: NeedIn, db: Session = Depends(get_db)):
    r = db.get(Organization, payload.recipient_id)
    if not r or r.role != "recipient":
        raise HTTPException(404, "Recipient organisation not found")
    if payload.category not in VALID_CATEGORIES:
        raise HTTPException(422, f"category must be one of {sorted(VALID_CATEGORIES)}")
    n = RecipientNeed(recipient_id=payload.recipient_id, category=payload.category,
                      demand_kg=payload.demand_kg,
                      accepts_cold_chain=payload.accepts_cold_chain and r.cold_chain)
    db.add(n)
    db.commit()
    return {"id": n.id}


@router.get("/organizations")
def list_organizations(db: Session = Depends(get_db)):
    return [{"id": o.id, "name": o.name, "role": o.role, "org_type": o.org_type,
             "lat": o.lat, "lng": o.lng, "is_synthetic": o.is_synthetic}
            for o in db.query(Organization).all()]
