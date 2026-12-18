"""Optimisation comparison API (P1)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import Donation, Organization, RecipientNeed, get_db
from ml.matching import global_assignment
from ml.optimizer import compare

router = APIRouter(prefix="/api/optimisation", tags=["optimisation"])


def _needs_map(db: Session) -> dict[int, list[RecipientNeed]]:
    out: dict[int, list] = {}
    for n in db.query(RecipientNeed).all():
        out.setdefault(n.recipient_id, []).append(n)
    return out


@router.post("/compare")
def run_compare(db: Session = Depends(get_db)):
    """Run greedy baseline vs HiGHS LP solver on identical live data.

    Neither side mutates the database — this is a read-only comparison.
    """
    donations = db.query(Donation).filter(Donation.remaining_kg > 0).all()
    recipients = db.query(Organization).filter(Organization.role == "recipient").all()
    return compare(donations, recipients, _needs_map(db), global_assignment)
