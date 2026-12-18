"""Milestone 5 tests: route optimisation — capacity, urgency, before/after."""
from __future__ import annotations

import datetime as dt
import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import database  # noqa: E402
from ml.routing import optimize  # noqa: E402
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


def _accept(client, **donation_over):
    body = {"title": "T", "category": "produce", "quantity_kg": 10,
            "needs_cold_chain": False, "expires_in_hours": 48}
    body.update(donation_over)
    did = client.post("/api/donations", json=body).json()["id"]
    rid = client.post("/api/recipients", json={
        "name": f"R{did}", "lat": 3.14, "lng": 101.63, "demand_kg_week": 70,
        "storage_capacity_kg": 100}).json()["id"]
    r = client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": body["quantity_kg"]})
    assert r.status_code == 200
    return r.json()["assignment_id"]


def _job(kg, hours, donor_pos, recip_pos):
    return {"assignment_id": 1, "donation_id": 1,
            "donor": {"name": "D", "lat": donor_pos[0], "lng": donor_pos[1]},
            "recipient": {"name": "R", "lat": recip_pos[0], "lng": recip_pos[1]},
            "quantity_kg": kg, "hours_left": hours}


def test_optimize_empty(client):
    r = client.post("/api/routing/optimize", json={"vehicle_capacity_kg": 60}).json()
    assert r["routes"] == [] and "no accepted" in r["note"]


def test_optimize_routes_after_accepts(client):
    for _ in range(3):
        _accept(client)
    r = client.post("/api/routing/optimize", json={"vehicle_capacity_kg": 60}).json()
    assert len(r["routes"]) >= 1
    for route in r["routes"]:
        assert route["feasible"] is True
        assert route["load_kg"] <= route["capacity_kg"]
        assert len(route["stops"]) > 0
    assert r["total_distance_km_optimised"] <= r["total_distance_km_naive"] + 1e-6
    assert "straight-line" in r["distance_basis"]


def test_capacity_splits_into_multiple_vehicles(client):
    for _ in range(8):
        _accept(client, quantity_kg=20)
    r = client.post("/api/routing/optimize", json={"vehicle_capacity_kg": 60}).json()
    assert len(r["routes"]) >= 2  # 160 kg total, 60 kg vehicle
    assert all(route["load_kg"] <= 60 + 1e-6 for route in r["routes"])
    # no job lost
    assert sum(len(rt["stops"]) for rt in r["routes"]) == 8


def test_urgent_jobs_first_in_route(client):
    jobs = [
        _job(10, 100, (3.10, 101.60), (3.20, 101.70)),
        _job(10, 1.0, (3.12, 101.62), (3.18, 101.68)),
        _job(10, 60, (3.14, 101.64), (3.16, 101.66)),
    ]
    r = optimize(jobs, 60)
    first_stop = r["routes"][0]["stops"][0]
    assert first_stop["hours_left"] == 1.0, "urgent job must be served first"


def test_two_opt_never_worsens_distance(client):
    import random
    random.seed(7)
    jobs = [_job(5, 48, (3.10 + random.random() * 0.05, 101.60 + random.random() * 0.05),
                 (3.15 + random.random() * 0.05, 101.65 + random.random() * 0.05))
            for _ in range(6)]
    r = optimize(jobs, 60)
    assert r["total_distance_km_optimised"] <= r["total_distance_km_naive"] + 1e-6
    assert r["savings_km"] >= 0


def test_invalid_capacity_rejected(client):
    assert client.post("/api/routing/optimize", json={"vehicle_capacity_kg": 0}).status_code == 422
    assert client.post("/api/routing/optimize", json={"vehicle_capacity_kg": 9999}).status_code == 422
