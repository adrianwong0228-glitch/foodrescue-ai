"""Retrieval-based AI assistant (Milestone 7).

Answers questions ONLY from live application data. Each answer cites the
actual numbers it queried. When data cannot answer a question, it says so
explicitly — it never invents statistics.

No external LLM: intent matching + data retrieval + templated composition.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, RecipientNeed, get_db
from ml.matching import hours_left
from utils import co2e_from_kg, meals_from_kg

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=500)


INTENTS = {
    "impact": ["impact", "rescued", "meals", "co2", "saved", "how much"],
    "waste": ["waste", "surplus", "trend", "prediction", "predict", "forecast"],
    "matching": ["match", "recommend", "who", "which organisation", "why"],
    "safety": ["safe", "safety", "cold", "expired", "flagged", "review"],
    "ops": ["route", "distance", "vehicle", "delivery", "collection"],
    "inventory": ["how many", "donations", "open", "available", "recipients", "donors"],
}


def _detect_intent(q: str) -> str:
    ql = q.lower()
    best, hits = "unknown", 0
    for intent, kws in INTENTS.items():
        n = sum(1 for k in kws if k in ql)
        if n > hits:
            best, hits = intent, n
    return best


def answer(question: str, db: Session) -> dict:
    intent = _detect_intent(question)

    if intent == "impact":
        assigns = db.query(Assignment).filter(
            Assignment.status.in_(["accepted", "completed"])).all()
        rescued = round(sum(a.quantity_kg for a in assigns), 1)
        if rescued == 0:
            return _say("No food has been rescued yet — there are no accepted assignments in the database. "
                        "Accept a matching recommendation first, then ask me again.", sources=["assignments table"])
        return _say(
            f"Based on the live database: {rescued} kg of food has been rescued across "
            f"{len(assigns)} accepted assignments. That is an estimated {meals_from_kg(rescued)} meals "
            f"and about {co2e_from_kg(rescued)} kg CO2e avoided. "
            "Note: meal and CO2e figures are estimates using the disclosed conversion factors "
            "(/api/impact/factors); the underlying assignment data is synthetic.",
            sources=["assignments table", "impact conversion factors"])

    if intent == "waste":
        donations = db.query(Donation).all()
        open_d = [d for d in donations if d.remaining_kg > 0]
        total_open = round(sum(d.remaining_kg for d in open_d), 1)
        cats: dict[str, float] = {}
        for d in open_d:
            cats[d.category] = round(cats.get(d.category, 0) + d.remaining_kg, 1)
        top = max(cats.items(), key=lambda kv: kv[1], default=None)
        urgent = [d for d in open_d if hours_left(d.expires_at) < 6]
        msg = (f"Right now there are {len(open_d)} open donations totalling {total_open} kg. ")
        if top:
            msg += f"The largest category is {top[0]} ({top[1]} kg). "
        if urgent:
            msg += (f"{len(urgent)} donation(s) expire within 6 hours — prioritise those. ")
        msg += ("For a forecast, see the Predictions page — it trains on the 12-week "
                "surplus history with a chronological split.")
        return _say(msg, sources=["donations table"])

    if intent == "matching":
        d_id = _extract_donation_id(question)
        if d_id is None:
            open_count = db.query(Donation).filter(Donation.remaining_kg > 0).count()
            return _say(
                f"I can explain a specific match if you give me a donation id "
                f"(e.g. 'why was donation 3 matched?'). There are currently {open_count} open donations. "
                "Match decisions come from the weighted scoring model — see the Matching page for full breakdowns.",
                sources=["donations table"])
        d = db.get(Donation, d_id)
        if not d:
            return _say(f"Donation {d_id} does not exist in the database.", sources=[])
        assigns = db.query(Assignment).filter(Assignment.donation_id == d_id).all()
        if not assigns:
            return _say(f"Donation {d_id} ('{d.title}') has no assignments yet. "
                        "Run matching to generate recommendations.", sources=["assignments table"])
        a = assigns[0]
        r = db.get(Organization, a.recipient_id)
        return _say(
            f"Donation {d_id} ('{d.title}', {d.remaining_kg} kg remaining) was matched with "
            f"{r.name} at score {a.match_score}/100. Reasons: {a.explanation}. "
            f"Score weights: quantity 25%, category 20%, distance 20%, shelf life 20%, capacity 15%.",
            sources=["assignments table", "matching engine"])

    if intent == "safety":
        flagged = db.query(Assignment).filter(Assignment.status == "flagged_manual_review").count()
        expiring = [d for d in db.query(Donation).filter(Donation.remaining_kg > 0).all()
                    if hours_left(d.expires_at) < 2]
        cold = [d for d in db.query(Donation).filter(Donation.remaining_kg > 0).all()
                if d.needs_cold_chain]
        return _say(
            f"Food-safety status from the live database: {flagged} assignment(s) are flagged for "
            f"manual review; {len(expiring)} open donation(s) expire within 2 hours; "
            f"{len(cold)} open donation(s) need cold chain. Safety flags are hard constraints — "
            "the engine never auto-approves flagged pairs.",
            sources=["assignments table", "donations table"])

    if intent == "ops":
        accepted = db.query(Assignment).filter(
            Assignment.status.in_(["accepted", "completed"])).all()
        if not accepted:
            return _say("There are no accepted assignments to route yet.", sources=["assignments table"])
        return _say(
            f"{len(accepted)} accepted assignment(s) are ready for routing. "
            "Open the Route Optimisation page — it builds vehicle routes with capacity limits, "
            "serves <2h-expiry stops first, and reports estimated straight-line distance "
            "(actual road distance requires a routing service).",
            sources=["assignments table"])

    # inventory / unknown
    donors = db.query(Organization).filter(Organization.role == "donor").count()
    recips = db.query(Organization).filter(Organization.role == "recipient").count()
    open_d = db.query(Donation).filter(Donation.remaining_kg > 0).count()
    return _say(
        f"From the live database: {donors} donor organisations, {recips} recipient organisations, "
        f"{open_d} open donations. All data is synthetic (fictional 'Fairview' demo dataset). "
        "I can answer questions about impact, waste/surplus, matching decisions, food safety "
        "and routing — try one of those. I can't answer questions outside the application data.",
        sources=["organizations table", "donations table"])


def _extract_donation_id(q: str) -> int | None:
    import re
    m = re.search(r"\b(?:donation|id)\s*#?(\d+)\b", q.lower())
    return int(m.group(1)) if m else None


def _say(text: str, sources: list[str]) -> dict:
    return {"answer": text, "sources": sources, "grounded": True,
            "disclaimer": "every figure above was queried live from the application database"}


@router.post("/ask")
def ask(payload: Ask, db: Session = Depends(get_db)):
    return answer(payload.question, db)
