"""v1.4 tests: advanced impact analytics — allocated vs delivered distinction."""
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


def _accept(client, kg=5.0, **d):
    body = {"title": "T", "category": "produce", "quantity_kg": 20, "expires_in_hours": 48}
    body.update(d)
    did = client.post("/api/donations", json=body).json()["id"]
    rid = client.post("/api/recipients", json={
        "name": f"R{did}", "lat": 3.14, "lng": 101.63, "demand_kg_week": 70,
        "storage_capacity_kg": 100}).json()["id"]
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": kg})
    assert r.status_code == 200
    return did, rid, r.json()["assignment_id"]


def test_analytics_empty_state(client):
    r = client.get("/api/impact/analytics").json()
    assert r["allocated_kg"] == 0 and r["delivered_kg"] == 0
    assert r["allocation_rate_pct"] == 0.0
    assert r["recipient_coverage_pct"] == 0.0
    assert "synthetic" in r["disclaimer"]
    assert "allocated ≠ delivered" in r["disclaimer"]


def test_allocated_vs_delivered_distinction(client):
    did, rid, aid = _accept(client, kg=10)
    r = client.get("/api/impact/analytics").json()
    assert r["allocated_kg"] == 10
    assert r["delivered_kg"] == 0  # accepted ≠ delivered
    # mark completed via DB status change (only supported transition path)
    from database import SessionLocal, Assignment
    db = SessionLocal()
    a = db.get(Assignment, aid)
    a.status = "completed"
    db.commit(); db.close()
    r2 = client.get("/api/impact/analytics").json()
    assert r2["delivered_kg"] == 10 and r2["allocated_kg"] == 10


def test_allocation_rate_and_unallocated(client):
    _accept(client, kg=10, quantity_kg=40)  # accept 10 of a 40 kg donation
    r = client.get("/api/impact/analytics").json()
    # total surplus = seeded donations + our 40; open = remaining 30 + seeds
    assert r["allocation_rate_pct"] > 0
    assert r["unallocated_surplus_kg"] > 0
    assert r["allocated_kg"] + r["unallocated_surplus_kg"] == r["total_surplus_kg"]


def test_recipient_coverage_and_unmet_demand(client):
    _accept(client, kg=10)  # recipient demand 70/wk -> coverage ~14.3%
    r = client.get("/api/impact/analytics").json()
    mine = next(x for x in r["per_recipient"] if x["allocated_kg"] == 10)
    assert mine["coverage_pct"] == pytest.approx(10 / 70 * 100, abs=0.2)
    assert mine["unmet_demand_kg"] == pytest.approx(60, abs=0.1)
    assert r["unmet_demand_kg"] > 0
    assert r["recipient_coverage_pct"] > 0


def test_category_breakdown(client):
    _accept(client, kg=5, category="bakery")
    r = client.get("/api/impact/analytics").json()
    cat = next(c for c in r["category_breakdown"] if c["category"] == "bakery")
    assert cat["allocated_kg"] == 5
    assert cat["unallocated_kg"] >= 0


def test_avg_match_quality(client):
    _accept(client, kg=5)
    r = client.get("/api/impact/analytics").json()
    assert r["avg_match_quality"] > 0
    assert r["avg_match_quality"] <= 100


def test_per_recipient_fields(client):
    _accept(client, kg=5)
    r = client.get("/api/impact/analytics").json()
    for x in r["per_recipient"]:
        assert set(x.keys()) >= {"recipient_id", "name", "allocated_kg",
                                 "weekly_demand_kg", "unmet_demand_kg",
                                 "coverage_pct", "storage_free_kg"}
