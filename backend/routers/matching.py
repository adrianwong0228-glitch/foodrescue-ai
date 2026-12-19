"""Matching API endpoints (Milestone 2)."""
from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import (Assignment, Donation, Organization, RecipientNeed,
                      SessionLocal, get_db)
from ml.matching import global_assignment, rank_recipients

router = APIRouter(prefix="/api/matching", tags=["matching"])


def build_needs_map(db: Session) -> dict[int, list[RecipientNeed]]:
    out: dict[int, list[RecipientNeed]] = {}
    for n in db.query(RecipientNeed).all():
        out.setdefault(n.recipient_id, []).append(n)
    return out


@router.get("/recommend/{donation_id}")
def recommend(donation_id: int, db: Session = Depends(get_db)):
    d = db.get(Donation, donation_id)
    if not d:
        raise HTTPException(404, "Donation not found")
    recipients = db.query(Organization).filter(Organization.role == "recipient").all()
    ranked = rank_recipients(d, recipients, build_needs_map(db), db)
    out = []
    for item in ranked:
        r = item["recipient"]
        entry = {
            "recipient": {"id": r.id, "name": r.name, "org_type": r.org_type,
                          "lat": r.lat, "lng": r.lng, "cold_chain": r.cold_chain},
            "score": item.get("score", 0),
            "unmatched_reason": item.get("unmatched_reason"),
        }
        if "factors" in item:
            entry.update({
                "factors": item["factors"],
                "reasons": item["reasons"],
                "constraints": item["constraints"],
                "flags": item["flags"],
                "distance_km": item["distance_km"],
                "manual_review_required": bool(item["flags"]),
                "summary": item.get("summary", ""),
            })
        out.append(entry)
    # alternatives: other feasible (unflagged, capacity-free) recommendations
    feasible = [x for x in out
                if x.get("recipient", {}).get("id") != out[0]["recipient"]["id"]
                and not x.get("manual_review_required") and not x.get("unmatched_reason")] if out else []
    alternatives = [
        {"recipient": a["recipient"], "score": a["score"], "distance_km": a.get("distance_km")}
        for a in feasible[:2]
    ]
    return {"donation": {"id": d.id, "title": d.title, "category": d.category,
                         "remaining_kg": d.remaining_kg,
                         "needs_cold_chain": d.needs_cold_chain},
            "recommendations": out,
            "alternatives": alternatives}


@router.post("/accept")
def accept(payload: dict, db: Session = Depends(get_db)):
    """Accept a recommendation: creates an Assignment, updates remaining_kg and storage.

    Body: {"donation_id": int, "recipient_id": int, "quantity_kg": float}
    Blocked (409) if safety flags are present — food safety is never auto-approved.
    """
    from ml.matching import rank_recipients

    d = db.get(Donation, payload["donation_id"])
    r = db.get(Organization, payload["recipient_id"])
    if not d or not r or r.role != "recipient":
        raise HTTPException(404, "Donation or recipient not found")
    qty = round(float(payload["quantity_kg"]), 1)
    if qty <= 0 or qty > d.remaining_kg + 1e-9:
        raise HTTPException(422, f"quantity must be 0 < q <= remaining ({d.remaining_kg} kg)")
    free = r.storage_capacity_kg - r.storage_used_kg
    if qty > free:
        raise HTTPException(409, f"recipient capacity exceeded ({free} kg free)")

    # recompute flags at accept-time
    needs = build_needs_map(db)
    ranked = {x["recipient"].id: x for x in rank_recipients(d, [r], needs, db)}
    info = ranked[r.id]
    if info.get("flags"):
        raise HTTPException(409, {
            "error": "safety_review_required",
            "flags": info["flags"],
            "message": "This donation cannot be auto-approved. Route it to manual review.",
        })

    a = Assignment(donation_id=d.id, recipient_id=r.id, quantity_kg=qty,
                   match_score=info["score"],
                   score_breakdown=json.dumps(info["factors"]),
                   explanation="; ".join(info["reasons"]) or "score-based match",
                   status="accepted")
    db.add(a)
    d.remaining_kg = round(d.remaining_kg - qty, 1)
    if d.remaining_kg <= 0:
        d.status = "fully_matched"
    elif d.remaining_kg < d.quantity_kg:
        d.status = "partially_matched"
    r.storage_used_kg = round(r.storage_used_kg + qty, 1)
    db.commit()
    return {"assignment_id": a.id, "donation_remaining_kg": d.remaining_kg,
            "recipient_storage_used_kg": r.storage_used_kg}


@router.post("/review")
def flag_for_review(payload: dict, db: Session = Depends(get_db)):
    """Flag a donation-recipient pair for manual food-safety review."""
    d = db.get(Donation, payload["donation_id"])
    r = db.get(Organization, payload["recipient_id"])
    if not d or not r:
        raise HTTPException(404, "Not found")
    qty = round(float(payload.get("quantity_kg", d.remaining_kg)), 1)
    a = Assignment(donation_id=d.id, recipient_id=r.id, quantity_kg=min(qty, d.remaining_kg),
                   match_score=payload.get("score", 0),
                   explanation=payload.get("reason", "flagged by user"),
                   status="flagged_manual_review",
                   flagged_reason=payload.get("reason", ""))
    db.add(a)
    d.status = "flagged"
    db.commit()
    return {"assignment_id": a.id, "status": a.status}


@router.post("/global")
def run_global(db: Session = Depends(get_db)):
    """Run the global optimal assignment across all open donations."""
    donations = db.query(Donation).filter(
        Donation.remaining_kg > 0, Donation.status != "flagged").all()
    recipients = db.query(Organization).filter(Organization.role == "recipient").all()
    result = global_assignment(donations, recipients, build_needs_map(db))
    # persist as recommended (not accepted) assignments, deduping prior recommendations
    for alloc in result["allocations"]:
        exists = db.query(Assignment).filter(
            Assignment.donation_id == alloc["donation_id"],
            Assignment.recipient_id == alloc["recipient_id"],
            Assignment.status == "recommended").first()
        if exists:
            exists.quantity_kg = alloc["quantity_kg"]
            exists.match_score = alloc["score"]
            exists.score_breakdown = json.dumps(alloc["factors"])
            exists.explanation = "; ".join(alloc["reasons"])
        else:
            db.add(Assignment(donation_id=alloc["donation_id"],
                              recipient_id=alloc["recipient_id"],
                              quantity_kg=alloc["quantity_kg"],
                              match_score=alloc["score"],
                              score_breakdown=json.dumps(alloc["factors"]),
                              explanation="; ".join(alloc["reasons"]),
                              status="recommended"))
    db.commit()
    return result


@router.get("/assignments")
def list_assignments(db: Session = Depends(get_db)):
    out = []
    for a in db.query(Assignment).order_by(Assignment.created_at.desc()).all():
        out.append({"id": a.id, "donation_id": a.donation_id,
                    "recipient_id": a.recipient_id, "quantity_kg": a.quantity_kg,
                    "match_score": a.match_score,
                    "score_breakdown": json.loads(a.score_breakdown or "{}"),
                    "explanation": a.explanation, "status": a.status,
                    "flagged_reason": a.flagged_reason})
    return out
