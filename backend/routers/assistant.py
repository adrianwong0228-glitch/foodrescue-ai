"""Grounded conversational assistant (v1.4.4).

Chat-style responses: friendly, concise, no API paths or table names in the
main answer. Technical provenance moves to a `details` block the UI renders
as an expandable "View details" section.

Rules preserved:
- every number is queried live from the application database
- accepted assignments are described as "allocated" (never delivered/rescued)
- synthetic-data and estimate disclosures stay in the details block
- meaningless/unsupported input gets a concise refusal
- no invented statistics, no algorithm changes
"""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import Assignment, Donation, Organization, get_db
from ml.matching import hours_left
from utils import co2e_from_kg, meals_from_kg

router = APIRouter(prefix="/api/assistant", tags=["assistant"])


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=500)


INTENTS = {
    "greeting": ["hi", "hello", "hey", "good morning", "good afternoon", "yo"],
    "impact": ["impact", "rescued", "allocated", "meals", "co2", "saved", "how much food"],
    "waste": ["waste", "surplus", "situation", "prediction", "predict", "forecast", "expiry", "expiring"],
    "matching": ["match", "matched", "recommend", "score", "why was"],
    "safety": ["safe", "safety", "cold", "expired", "flagged", "review"],
    "ops": ["route", "routing", "distance", "vehicle", "delivery", "deliver", "collection"],
    "inventory": ["how many", "how much", "donations", "open", "available", "recipients", "donors", "organisations", "organizations"],
}

FALLBACK_TEXT = ("Sorry, I couldn't understand your question. "
                 "Please ask me about food allocation, donations, food safety or delivery routes.")

GREETING_TEXT = ("Hi! 👋 I'm the FoodRescue AI assistant. I can tell you how much food has been "
                 "allocated, what surplus is expiring soon, why a donation was matched the way it "
                 "was, or anything about food safety and delivery routes. What would you like to know?")

FOLLOW_UPS = {
    "impact": ["What is the current waste situation?", "Any food safety concerns?"],
    "waste": ["How much food has been allocated?", "Any food safety concerns?"],
    "matching": ["What is the current waste situation?", "How much food has been allocated?"],
    "safety": ["What is the current waste situation?", "Why was a donation matched?"],
    "ops": ["How much food has been allocated?", "Any food safety concerns?"],
    "inventory": ["What is the current waste situation?", "Any food safety concerns?"],
    "greeting": ["How much food has been allocated?", "What is the current waste situation?"],
}


def _detect_intent(q: str) -> str:
    ql = q.lower()
    words = set(re.split(r"\W+", ql))
    # greetings need a short, standalone greeting — not any question containing "hi"
    if ql.strip() in {"hi", "hello", "hey", "yo", "hi!", "hello!", "hey!"} or \
       ql.strip() in {"good morning", "good afternoon", "good evening"}:
        return "greeting"
    best, hits = "unknown", 0
    for intent, kws in INTENTS.items():
        if intent == "greeting":
            continue
        n = sum(1 for k in kws if (k in words) or (k in ql and " " in k))
        if n > hits:
            best, hits = intent, n
    return best


def answer(question: str, db: Session) -> dict:
    intent = _detect_intent(question)

    if intent == "unknown":
        return _reply(FALLBACK_TEXT, sources=[], grounded=False, details=None,
                      follow_ups=["How much food has been allocated?",
                                  "What is the current waste situation?"])

    if intent == "greeting":
        return _reply(GREETING_TEXT, sources=[], grounded=False, details=None,
                      follow_ups=FOLLOW_UPS["greeting"])

    if intent == "impact":
        assigns = db.query(Assignment).filter(
            Assignment.status.in_(["accepted", "completed"])).all()
        allocated = round(sum(a.quantity_kg for a in assigns), 1)
        delivered = round(sum(a.quantity_kg for a in assigns if a.status == "completed"), 1)
        if allocated == 0:
            return _reply(
                "No food has been allocated yet. Once you accept a matching "
                "recommendation, I can show you the numbers here.",
                sources=["assignments"], grounded=True,
                details="There are currently no accepted assignments in the database.",
                follow_ups=["What is the current waste situation?", "How many donations are open?"])
        return _reply(
            f"So far, {allocated} kg of food has been allocated across {len(assigns)} "
            f"assignments — that's roughly {meals_from_kg(allocated)} meals and about "
            f"{co2e_from_kg(allocated)} kg of avoided emissions. 💚",
            sources=["assignments"],
            grounded=True,
            details=(
                f"Allocated: {allocated} kg (accepted assignments). Delivered: {delivered} kg "
                f"(confirmed completed). Meals use 0.45 kg/meal and emissions use 2.5 kg CO2e "
                "per kg food — both are demo assumptions. All data is synthetic (fictional city "
                "of Fairview)."
            ),
            follow_ups=FOLLOW_UPS["impact"])

    if intent == "waste":
        donations = db.query(Donation).all()
        open_d = [d for d in donations if d.remaining_kg > 0]
        total_open = round(sum(d.remaining_kg for d in open_d), 1)
        cats: dict[str, float] = {}
        for d in open_d:
            cats[d.category] = round(cats.get(d.category, 0) + d.remaining_kg, 1)
        top = max(cats.items(), key=lambda kv: kv[1], default=None)
        urgent = [d for d in open_d if hours_left(d.expires_at) < 6]
        msg = (f"There are {len(open_d)} open donations right now, totalling {total_open} kg. ")
        if top:
            msg += f"The biggest category is {top[0].replace('_', ' ')} ({top[1]} kg). "
        if urgent:
            msg += (f"Heads up — {len(urgent)} of them expire within 6 hours, so those should "
                    "be picked up first.")
        else:
            msg += "Nothing is about to expire in the next 6 hours."
        return _reply(msg, sources=["donations"], grounded=True,
                      details="All quantities are live from the synthetic Fairview demo dataset.",
                      follow_ups=FOLLOW_UPS["waste"])

    if intent == "matching":
        d_id = _extract_donation_id(question)
        if d_id is None:
            return _reply(
                "Sure — tell me which donation you're curious about and I'll walk you through "
                "it. For example, ask: \"why was donation 3 matched?\"",
                sources=[], grounded=False, details=None,
                follow_ups=["What is the current waste situation?"])
        d = db.get(Donation, d_id)
        if not d:
            return _reply(f"I couldn't find donation {d_id} — it may have been removed.",
                          sources=[], grounded=False, details=None,
                          follow_ups=["What is the current waste situation?"])
        assigns = db.query(Assignment).filter(Assignment.donation_id == d_id).all()
        if not assigns:
            return _reply(f"Donation {d_id} ('{d.title}') hasn't been matched yet. "
                          "Run matching on the Matching page and I'll have an answer for you.",
                          sources=["assignments"], grounded=True, details=None,
                          follow_ups=["What is the current waste situation?"])
        a = assigns[0]
        r = db.get(Organization, a.recipient_id)
        return _reply(
            f"Donation {d_id} ('{d.title}') was matched with **{r.name}** at score "
            f"{a.match_score}/100. In short: {a.explanation}.",
            sources=["assignments", "matching engine"],
            grounded=True,
            details=("Score weights: quantity 25%, category 20%, distance 20%, shelf life 20%, "
                     "capacity 15%. Full factor breakdown is on the Matching page."),
            follow_ups=FOLLOW_UPS["matching"])

    if intent == "safety":
        flagged = db.query(Assignment).filter(Assignment.status == "flagged_manual_review").count()
        expiring = [d for d in db.query(Donation).filter(Donation.remaining_kg > 0).all()
                    if hours_left(d.expires_at) < 2]
        cold = [d for d in db.query(Donation).filter(Donation.remaining_kg > 0).all()
                if d.needs_cold_chain]
        parts = []
        if flagged:
            parts.append(f"{flagged} assignment(s) are waiting for a manual safety review")
        if expiring:
            parts.append(f"{len(expiring)} donation(s) expire within 2 hours")
        if cold:
            parts.append(f"{len(cold)} need cold-chain storage")
        msg = ("All clear — nothing is flagged or about to expire right now. ✅"
               if not parts else "Here's the current safety picture: " + "; ".join(parts) + ". "
               "Flagged pairs always need a human decision — nothing unsafe is auto-approved.")
        return _reply(msg, sources=["assignments", "donations"], grounded=True,
                      details="Cold-chain mismatches and <2 h shelf life are hard constraints in the matching engine.",
                      follow_ups=FOLLOW_UPS["safety"])

    if intent == "ops":
        accepted = db.query(Assignment).filter(
            Assignment.status.in_(["accepted", "completed"])).all()
        if not accepted:
            return _reply("There's nothing to route yet — accept a matching recommendation first "
                          "and the Routes page will build a plan for you.",
                          sources=["assignments"], grounded=True, details=None,
                          follow_ups=["How much food has been allocated?"])
        return _reply(
            f"{len(accepted)} allocation(s) are ready for routing. The Routes page plans "
            "capacity-limited vehicle trips and puts anything expiring within 2 hours at the "
            "front of the queue.",
            sources=["assignments"], grounded=True,
            details="Distances shown are straight-line estimates, not actual road routes.",
            follow_ups=FOLLOW_UPS["ops"])

    # inventory: explicit count questions
    donors = db.query(Organization).filter(Organization.role == "donor").count()
    recips = db.query(Organization).filter(Organization.role == "recipient").count()
    open_d = db.query(Donation).filter(Donation.remaining_kg > 0).count()
    return _reply(
        f"There are {donors} donors, {recips} recipient organisations and {open_d} open "
        "donations in the network right now.",
        sources=["organizations", "donations"], grounded=True,
        details="All organisations and donations are synthetic demo data (fictional city of Fairview).",
        follow_ups=FOLLOW_UPS["inventory"])


def _extract_donation_id(q: str) -> int | None:
    m = re.search(r"\b(?:donation|id)\s*#?(\d+)\b", q.lower())
    return int(m.group(1)) if m else None


def _reply(text: str, sources: list[str], grounded: bool,
           details: str | None, follow_ups: list[str]) -> dict:
    return {
        "answer": text,
        "sources": sources,
        "grounded": grounded,
        "details": details,          # rendered in an expandable "View details" section
        "follow_ups": follow_ups,    # suggested chips for a conversational flow
        "disclaimer": "figures queried live from the application database; synthetic demo data",
    }


@router.post("/ask")
def ask(payload: Ask, db: Session = Depends(get_db)):
    return answer(payload.question, db)
