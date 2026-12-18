"""Milestone 3 tests: impact analytics."""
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


def _make_donation(client, **overrides):
    body = {"title": "T", "category": "produce", "quantity_kg": 10,
            "needs_cold_chain": False, "expires_in_hours": 48}
    body.update(overrides)
    return client.post("/api/donations", json=body).json()["id"]


def _make_recipient(client, **overrides):
    body = {"name": "R", "lat": 3.14, "lng": 101.63, "demand_kg_week": 70,
            "storage_capacity_kg": 100, "cold_chain": False}
    body.update(overrides)
    return client.post("/api/recipients", json=body).json()["id"]


def test_factors_disclosed(client):
    f = client.get("/api/impact/factors").json()
    assert "kg_per_meal" in f and "kg_co2e_per_kg_food" in f
    for v in f.values():
        assert v["source"] and v["caveat"]
        # must NOT falsely attribute to an agency
        assert "EPA" not in v["source"] and "WRAP" not in v["source"]


def test_summary_empty_state(client):
    s = client.get("/api/impact/summary").json()
    assert s["rescued_kg"] == 0
    assert s["meals_equivalent_estimate"] == 0
    assert s["completion_rate"] == 0.0
    assert "synthetic" in s["disclaimer"]


def test_summary_after_accepts(client):
    did = _make_donation(client)
    rid = _make_recipient(client)
    client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 10})
    s = client.get("/api/impact/summary").json()
    assert s["rescued_kg"] == 10
    assert s["meals_equivalent_estimate"] == round(10 / 0.45, 1)
    assert s["co2e_kg_avoided_estimate"] == 25.0
    assert s["assignments_accepted"] == 1
    assert 0 <= s["match_efficiency"] <= 1


def test_summary_distinguishes_recommended_vs_accepted(client):
    did = _make_donation(client)
    client.post("/api/matching/global")
    s = client.get("/api/impact/summary").json()
    # recommendations must NOT count toward rescued kg
    rescued_from_accepted = s["rescued_kg"]
    accepted = s["assignments_accepted"]
    assert accepted == 0 and rescued_from_accepted == 0
    assert s["assignments_recommended"] > 0


def test_trends_and_categories(client):
    did = _make_donation(client, category="bakery")
    rid = _make_recipient(client)
    client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 5})
    trends = client.get("/api/impact/trends").json()
    assert len(trends) >= 1 and trends[0]["rescued_kg"] == 5
    cats = client.get("/api/impact/by_category").json()
    assert any(c["category"] == "bakery" and c["rescued_kg"] == 5 for c in cats)
