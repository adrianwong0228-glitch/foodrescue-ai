"""Milestone 7 tests: retrieval-based assistant — grounded answers only."""
from __future__ import annotations

import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import database  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture()
def client(tmp_path, monkeypatch):
    test_db = tmp_path / "test.db"
    monkeypatch.setattr(database, "engine", database.create_engine(
        f"sqlite:///{test_db}", connect_args={"check_same_thread": False}))
    database.SessionLocal = database.sessionmaker(bind=database.engine, autoflush=False)
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    import main as main_mod
    main_mod.SessionLocal = database.SessionLocal
    import seed as seed_mod
    monkeypatch.setattr(seed_mod, "SessionLocal", database.SessionLocal)
    with TestClient(app) as c:
        yield c


def _ask(client, q):
    return client.post("/api/assistant/ask", json={"question": q}).json()


def test_impact_answer_reflects_live_data(client):
    # no accepted assignments yet -> must NOT invent numbers
    a = _ask(client, "how much food has been rescued?")
    assert "no food has been allocated" in a["answer"].lower()
    assert a["grounded"] is True and a["sources"]

    # accept one, then the number must match exactly
    did = client.post("/api/donations", json={
        "title": "T", "category": "produce", "quantity_kg": 8,
        "expires_in_hours": 48}).json()["id"]
    rid = client.post("/api/recipients", json={
        "name": "R", "lat": 3.14, "lng": 101.63, "storage_capacity_kg": 100}).json()["id"]
    client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 8})
    a = _ask(client, "how much food has been rescued?")
    assert "8.0 kg" in a["answer"] or "8 kg" in a["answer"]
    assert "allocated" in a["answer"].lower()
    # technical provenance moved to details, not the main bubble
    assert "/api/" not in a["answer"] and "assignments table" not in a["answer"]
    assert a["details"] is not None


def test_waste_answer_uses_open_donations(client):
    a = _ask(client, "what is the current food waste situation?")
    assert "open donations" in a["answer"].lower()
    assert a["grounded"]


def test_matching_explains_specific_donation(client):
    did = client.post("/api/donations", json={
        "title": "Bread", "category": "bakery", "quantity_kg": 6,
        "expires_in_hours": 48}).json()["id"]
    rid = client.post("/api/recipients", json={
        "name": "R2", "lat": 3.14, "lng": 101.63, "storage_capacity_kg": 50}).json()["id"]
    client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 6})
    a = _ask(client, f"why was donation {did} matched?")
    assert "R2" in a["answer"] and "score" in a["answer"]
    assert a["sources"]


def test_matching_nonexistent_donation(client):
    a = _ask(client, "why was donation 424242 matched?")
    assert "couldn't find" in a["answer"] or "does not exist" in a["answer"]


def test_safety_answer(client):
    a = _ask(client, "any food safety concerns?")
    assert "safety" in a["answer"].lower() or "clear" in a["answer"].lower()


def test_unknown_question_gets_concise_fallback(client):
    a = _ask(client, "what is the capital of France?")
    assert "couldn't understand" in a["answer"]
    assert "Please ask me about food allocation, donations, food safety or delivery routes." in a["answer"]
    assert "donor organisations" not in a["answer"]
    assert a["grounded"] is False and a["sources"] == []


def test_greeting_gets_friendly_intro(client):
    a = _ask(client, "hello")
    assert "assistant" in a["answer"].lower()
    assert "couldn't understand" not in a["answer"]
    assert a["follow_ups"]


def test_follow_ups_present_on_data_answers(client):
    a = _ask(client, "how much food has been rescued?")
    assert a["follow_ups"] and len(a["follow_ups"]) >= 1


def test_meaningless_input_gets_fallback(client):
    for q in ("asdf", "hello there", "12345678"):
        a = _ask(client, q)
        assert "couldn't understand" in a["answer"]


def test_inventory_question_still_answers_counts(client):
    a = _ask(client, "how many donations are open?")
    assert "open donations" in a["answer"]


def test_no_hallucinated_agency_claims(client):
    a = _ask(client, "how much CO2 was saved?")
    assert "EPA" not in a["answer"] and "WRAP" not in a["answer"]
    assert "/api/" not in a["answer"]
