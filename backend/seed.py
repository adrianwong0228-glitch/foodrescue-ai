"""Synthetic dataset generator.

All records created here are marked is_synthetic=True and represent a fictional
city ("Fairview"). Nothing in this file models a real business.
"""
from __future__ import annotations

import datetime as dt
import random

from database import (Donation, Organization, RecipientNeed, SessionLocal,
                      SurplusHistory, init_db)

random.seed(42)

CATEGORIES = ["produce", "bakery", "dairy", "prepared_meals", "packaged", "frozen"]
COLD = {"dairy", "prepared_meals", "frozen"}

# Fictional donors and recipients spread across a small map area (~4 km square).
DONORS = [
    ("Green Fork Bistro", "restaurant", 3.1442, 101.6315),
    ("Harvest Supermarket Central", "supermarket", 3.1478, 101.6392),
    ("Golden Wok Kitchen", "restaurant", 3.1391, 101.6448),
    ("FreshMart Riverside", "supermarket", 3.1512, 101.6281),
    ("Casa Pasta", "restaurant", 3.1355, 101.6355),
    ("Daily Bread Bakery Cafe", "restaurant", 3.1495, 101.6470),
    ("Sunrise Grocers", "supermarket", 3.1420, 101.6520),
]

RECIPIENTS = [
    ("Fairview Community Shelter", "shelter", 3.1466, 101.6330, 120, 200, True),
    ("Hope Food Bank", "foodbank", 3.1402, 101.6412, 300, 500, True),
    ("Children's Care Home", "charity", 3.1518, 101.6435, 60, 80, False),
    ("Sunrise Senior Centre", "charity", 3.1377, 101.6290, 80, 100, False),
    ("Riverside Youth Charity", "charity", 3.1541, 101.6360, 100, 150, True),
]

DONOR_ITEMS = {
    "restaurant": [("prepared_meals", 4, 18), ("produce", 2, 10), ("bakery", 1, 6)],
    "supermarket": [("produce", 10, 60), ("dairy", 5, 30), ("packaged", 8, 40), ("frozen", 5, 25), ("bakery", 3, 15)],
}


def seed() -> None:
    init_db()
    db = SessionLocal()
    if db.query(Organization).count() > 0:
        db.close()
        return  # already seeded

    now = dt.datetime.now(dt.UTC)
    donor_objs: list[Organization] = []
    recipient_objs: list[Organization] = []

    for name, otype, lat, lng in DONORS:
        o = Organization(name=name, org_type=otype, role="donor", address="Fairview (synthetic)",
                         lat=lat, lng=lng, is_synthetic=True)
        db.add(o)
        donor_objs.append(o)

    for name, otype, lat, lng, demand, cap, cold in RECIPIENTS:
        o = Organization(name=name, org_type=otype, role="recipient", address="Fairview (synthetic)",
                         lat=lat, lng=lng, demand_kg_week=demand, storage_capacity_kg=cap,
                         storage_used_kg=round(cap * random.uniform(0.2, 0.5), 1),
                         cold_chain=cold, is_synthetic=True)
        db.add(o)
        recipient_objs.append(o)
    db.flush()

    # Recipient needs: recipients register category-level demand
    for r in recipient_objs:
        cats = random.sample(CATEGORIES, k=3)
        for c in cats:
            db.add(RecipientNeed(recipient_id=r.id, category=c,
                                 demand_kg=round(random.uniform(10, 40), 1),
                                 accepts_cold_chain=r.cold_chain))

    # Current open donations (expiry is generated relative to "now" so demo
    # data always shows a realistic mix of fresh and urgent items; the real
    # expiry logic in the matching/routing engines is untouched)
    for d in donor_objs:
        items = DONOR_ITEMS[d.org_type]
        for cat, lo, hi in random.sample(items, k=random.randint(1, 3)):
            qty = round(random.uniform(lo, hi), 1)
            ttl_h = random.choice([6, 12, 24, 36, 48, 72])
            db.add(Donation(
                donor_id=d.id, title=f"{cat.replace('_', ' ').title()} surplus",
                category=cat, quantity_kg=qty, remaining_kg=qty,
                needs_cold_chain=cat in COLD,
                expires_at=now + dt.timedelta(hours=ttl_h),
                is_synthetic=True,
            ))

    # 12 weeks of surplus history per donor per category (for prediction)
    for d in donor_objs:
        for cat, lo, hi in DONOR_ITEMS[d.org_type]:
            base = (lo + hi) / 2
            for w in range(12):
                week_start = (now - dt.timedelta(weeks=12 - w)).replace(
                    hour=0, minute=0, second=0, microsecond=0)
                # mild weekly seasonality + noise + slow upward trend
                val = base * (1 + 0.15 * w / 12) * (1 + 0.1 * (w % 4 == 2)) \
                    + random.gauss(0, base * 0.12)
                db.add(SurplusHistory(donor_id=d.id, category=cat,
                                      week_start=week_start,
                                      surplus_kg=round(max(val, 0.5), 1)))

    db.commit()
    db.close()
    print("Seeded synthetic dataset: 7 donors, 5 recipients, donations, needs, 12-week history.")


if __name__ == "__main__":
    seed()
