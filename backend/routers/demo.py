"""Demo reset endpoint (P2, gated in v1.1).

Reset is only available when the backend runs in explicit demo mode
(env DEMO_MODE=true, the default for the hackathon deployment). In any other
deployment the endpoint refuses with 403 so a public instance cannot have its
database wiped by anyone.
"""
from __future__ import annotations

import os

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import (Assignment, Donation, Organization, RecipientNeed,
                      ImpactLog, get_db)

router = APIRouter(prefix="/api/demo", tags=["demo"])


@router.post("/reset")
def reset_demo(db: Session = Depends(get_db)):
    """Reset to the seeded Fairview state (demo mode only)."""
    # Default OFF in shared/public deployments: visitors must not be able to
    # wipe the shared database. Enable explicitly with DEMO_MODE=true for
    # controlled demos on private instances.
    if os.environ.get("DEMO_MODE", "false").lower() != "true":
        raise HTTPException(
            403,
            "Demo reset is disabled outside demo mode (set DEMO_MODE=true to enable).",
        )
    import seed as seed_module

    # wipe dynamic state
    db.query(Assignment).delete()
    db.query(ImpactLog).delete()
    db.query(Donation).filter(Donation.is_synthetic.is_(False)).delete()
    db.query(RecipientNeed).delete()
    db.query(Organization).filter(Organization.is_synthetic.is_(False)).delete()
    # restore seed storage usage
    for o in db.query(Organization).all():
        o.storage_used_kg = 0.0
    db.commit()

    # re-seed donations/needs/history (seed() skips if orgs exist, so do it inline)
    seed_module.seed()  # creates orgs only if missing; re-populates donations & needs
    # seed() will not re-add donations because orgs exist — handle explicitly:
    import datetime as dt
    import random
    random.seed(42)
    now = dt.datetime.now(dt.UTC)
    COLD = {"dairy", "prepared_meals", "frozen"}
    donors = db.query(Organization).filter(Organization.role == "donor").all()
    recipients = db.query(Organization).filter(Organization.role == "recipient").all()
    if db.query(Donation).count() == 0:
        for d in donors:
            items = seed_module.DONOR_ITEMS[d.org_type]
            for cat, lo, hi in random.sample(items, k=random.randint(1, 3)):
                qty = round(random.uniform(lo, hi), 1)
                db.add(Donation(donor_id=d.id, title=f"{cat.replace('_', ' ').title()} surplus",
                                category=cat, quantity_kg=qty, remaining_kg=qty,
                                needs_cold_chain=cat in COLD,
                                expires_at=now + dt.timedelta(hours=random.choice([6, 12, 24, 36, 48, 72])),
                                is_synthetic=True))
        for r in recipients:
            for c in random.sample(seed_module.CATEGORIES, k=3):
                db.add(RecipientNeed(recipient_id=r.id, category=c,
                                     demand_kg=round(random.uniform(10, 40), 1),
                                     accepts_cold_chain=r.cold_chain))
        db.commit()

    return {"ok": True, "message": "Demo state reset to seeded Fairview dataset"}
