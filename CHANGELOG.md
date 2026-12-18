# Changelog

## Milestone 1 — 2026-12-18

**Database, seed data, donation & recipient management APIs, tests**

- SQLAlchemy models: Organization, Donation, RecipientNeed, Assignment, ImpactLog, SurplusHistory
- Synthetic seed generator (fictional city "Fairview"): 7 donors, 5 recipients,
  open donations, recipient needs, 12 weeks of surplus history per donor/category
- REST APIs: list/create/delete donations, list/create recipients, register needs,
  list organisations; input validation via Pydantic; 409 protection on deleting
  donations with accepted assignments
- Impact conversion helpers (meals / CO₂e) with documented estimate factors
- 11 pytest cases covering normal, boundary (quantity 0/2000/2000.1, negative expiry)
  and error (invalid category, missing recipient) paths — all passing

**Known issues / notes**
- Demo donor for POST /donations is fixed (first donor) until authentication exists
- Storage-capacity enforcement is implemented at matching time (M2), not at API level
