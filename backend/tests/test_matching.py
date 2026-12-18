"""Milestone 2 tests: matching engine — normal, boundary, error/safety cases."""
from __future__ import annotations

import datetime as dt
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


def _make_donation(client, **overrides):
    body = {"title": "Test surplus", "category": "produce", "quantity_kg": 10,
            "needs_cold_chain": False, "expires_in_hours": 48}
    body.update(overrides)
    return client.post("/api/donations", json=body).json()["id"]


def _make_recipient(client, **overrides):
    body = {"name": "Test Recipient", "lat": 3.14, "lng": 101.63,
            "demand_kg_week": 70, "storage_capacity_kg": 100,
            "storage_used_kg": 0, "cold_chain": False}
    body.update(overrides)
    return client.post("/api/recipients", json=body).json()["id"]


def _first_donor_id(client):
    orgs = client.get("/api/organizations").json()
    return next(o["id"] for o in orgs if o["role"] == "donor")


# ---------- normal ----------

def test_recommend_ranks_with_explanations(client):
    did = _make_donation(client)
    rid = _make_recipient(client)
    r = client.get(f"/api/matching/recommend/{did}").json()
    recs = r["recommendations"]
    assert recs, "should have at least one recommendation"
    scores = [x["score"] for x in recs]
    assert scores == sorted(scores, reverse=True), "must be sorted descending"
    top = recs[0]
    assert 0 <= top["score"] <= 100
    assert set(top["factors"].keys()) == {"quantity", "category", "distance",
                                          "shelf_life", "capacity"}
    assert isinstance(top["reasons"], list)
    matched = next(x for x in recs if x["recipient"]["id"] == rid)
    assert matched["manual_review_required"] is False


def test_accept_creates_assignment_and_updates_totals(client):
    did = _make_donation(client, quantity_kg=10)
    rid = _make_recipient(client, storage_capacity_kg=100)
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 4})
    assert r.status_code == 200
    body = r.json()
    assert body["donation_remaining_kg"] == 6
    assert body["recipient_storage_used_kg"] == 4
    assigns = client.get("/api/matching/assignments").json()
    assert any(a["status"] == "accepted" and a["quantity_kg"] == 4 for a in assigns)


def test_partial_then_full_match_status(client):
    did = _make_donation(client, quantity_kg=10)
    rid = _make_recipient(client)
    client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 4})
    dons = {d["id"]: d for d in client.get("/api/donations").json()}
    assert dons[did]["status"] == "partially_matched"
    client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 6})
    dons = {d["id"]: d for d in client.get("/api/donations").json()}
    assert dons[did]["status"] == "fully_matched"


def test_global_assignment_runs_and_respects_capacity(client):
    did = _make_donation(client, quantity_kg=50)
    _make_recipient(client, name="R1", storage_capacity_kg=20)
    _make_recipient(client, name="R2", storage_capacity_kg=100)
    r = client.post("/api/matching/global").json()
    assert r["total_assigned_kg"] > 0
    # this donation's allocation must not exceed its own quantity
    mine = [a for a in r["allocations"] if a["donation_id"] == did]
    assert sum(a["quantity_kg"] for a in mine) <= 50 + 1e-6
    per_recipient: dict[int, float] = {}
    for a in r["allocations"]:
        per_recipient[a["recipient_id"]] = per_recipient.get(a["recipient_id"], 0) + a["quantity_kg"]
    recipients = {x["id"]: x for x in client.get("/api/recipients").json()}
    for rid, used in per_recipient.items():
        assert used <= recipients[rid]["storage_capacity_kg"] + 1e-6
    # no duplicate assignment rows for the same pair
    pairs = [(a["donation_id"], a["recipient_id"]) for a in r["allocations"]]
    assert len(pairs) == len(set(pairs))


# ---------- boundary ----------

def test_accept_more_than_remaining_rejected(client):
    did = _make_donation(client, quantity_kg=5)
    rid = _make_recipient(client)
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 5.1})
    assert r.status_code == 422


def test_accept_over_capacity_rejected(client):
    did = _make_donation(client, quantity_kg=100)
    rid = _make_recipient(client, storage_capacity_kg=50)
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 60})
    assert r.status_code == 409


def test_accept_zero_quantity_rejected(client):
    did = _make_donation(client)
    rid = _make_recipient(client)
    assert client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 0}).status_code == 422


def test_recommend_missing_donation_404(client):
    assert client.get("/api/matching/recommend/99999").status_code == 404


# ---------- safety ----------

def test_cold_chain_mismatch_blocked_and_flagged(client):
    did = _make_donation(client, category="dairy", needs_cold_chain=True)
    rid = _make_recipient(client, cold_chain=False)
    recs = client.get(f"/api/matching/recommend/{did}").json()["recommendations"]
    mine = next(x for x in recs if x["recipient"]["id"] == rid)
    assert any("Cold chain" in f for f in mine["flags"])
    assert mine["manual_review_required"] is True
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 5})
    assert r.status_code == 409
    assert r.json()["detail"]["error"] == "safety_review_required"


def test_short_shelf_life_requires_manual_review(client):
    did = _make_donation(client, expires_in_hours=1.5)
    rid = _make_recipient(client)
    recs = client.get(f"/api/matching/recommend/{did}").json()["recommendations"]
    mine = next(x for x in recs if x["recipient"]["id"] == rid)
    assert any("shelf life" in f.lower() for f in mine["flags"])
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 2})
    assert r.status_code == 409


def test_review_endpoint_creates_flagged_assignment(client):
    did = _make_donation(client, expires_in_hours=1)
    rid = _make_recipient(client)
    r = client.post("/api/matching/review", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 2,
        "reason": "shelf life too short"})
    assert r.status_code == 200
    assigns = client.get("/api/matching/assignments").json()
    assert any(a["status"] == "flagged_manual_review" and "shelf life" in a["flagged_reason"]
               for a in assigns)
    dons = {d["id"]: d for d in client.get("/api/donations").json()}
    assert dons[did]["status"] == "flagged"


def test_no_suitable_recipient_unmatched_reasons(client):
    # huge cold-chain donation, tiny no-fridge recipients only
    did = _make_donation(client, quantity_kg=200, category="frozen",
                         needs_cold_chain=True, expires_in_hours=24)
    rid = _make_recipient(client, name="TinyNoFridge", cold_chain=False,
                          storage_capacity_kg=5)
    recs = client.get(f"/api/matching/recommend/{did}").json()["recommendations"]
    mine = next(x for x in recs if x["recipient"]["id"] == rid)
    assert mine["flags"] or mine.get("unmatched_reason"), (
        "cold-chain mismatch must surface a flag or unmatched reason")
    g = client.post("/api/matching/global").json()
    # the tiny no-fridge recipient must never receive the cold-chain donation
    assert not any(a["donation_id"] == did and a["recipient_id"] == rid
                   for a in g["allocations"])
