"""Milestone 1 tests: management APIs — normal, boundary, and error cases."""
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
    # fresh DB per test
    test_db = tmp_path / "test.db"
    monkeypatch.setattr(database, "engine", database.create_engine(
        f"sqlite:///{test_db}", connect_args={"check_same_thread": False}))
    database.SessionLocal = database.sessionmaker(bind=database.engine, autoflush=False)
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    import main as main_mod
    main_mod.SessionLocal = database.SessionLocal
    # patch the seed module to use the test engine
    import seed as seed_mod
    monkeypatch.setattr(seed_mod, "SessionLocal", database.SessionLocal)
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["ok"] is True


def test_seed_created(client):
    donors = client.get("/api/organizations").json()
    assert len([o for o in donors if o["role"] == "donor"]) == 7
    assert len([o for o in donors if o["role"] == "recipient"]) == 5


def test_list_donations_normal(client):
    donations = client.get("/api/donations").json()
    assert len(donations) > 0
    for d in donations:
        assert d["remaining_kg"] <= d["quantity_kg"]
        assert d["expires_at"].endswith("Z")


def test_create_donation_valid(client):
    r = client.post("/api/donations", json={
        "title": "Test bread", "category": "bakery", "quantity_kg": 5.5,
        "needs_cold_chain": False, "expires_in_hours": 12})
    assert r.status_code == 201
    donations = client.get("/api/donations").json()
    assert any(d["title"] == "Test bread" and d["remaining_kg"] == 5.5 for d in donations)


def test_create_donation_invalid_category(client):
    r = client.post("/api/donations", json={
        "title": "Bad", "category": "nuclear_waste", "quantity_kg": 1,
        "expires_in_hours": 10})
    assert r.status_code == 422


def test_create_donation_zero_quantity(client):
    r = client.post("/api/donations", json={
        "title": "Zero", "category": "produce", "quantity_kg": 0, "expires_in_hours": 10})
    assert r.status_code == 422


def test_create_donation_negative_expiry(client):
    r = client.post("/api/donations", json={
        "title": "Neg", "category": "produce", "quantity_kg": 1, "expires_in_hours": -5})
    assert r.status_code == 422


def test_create_donation_boundary_max(client):
    r = client.post("/api/donations", json={
        "title": "Huge", "category": "produce", "quantity_kg": 2000, "expires_in_hours": 336})
    assert r.status_code == 201
    r2 = client.post("/api/donations", json={
        "title": "Too huge", "category": "produce", "quantity_kg": 2000.1, "expires_in_hours": 336})
    assert r2.status_code == 422


def test_create_recipient_and_need(client):
    r = client.post("/api/recipients", json={
        "name": "Test Charity", "lat": 3.14, "lng": 101.63,
        "demand_kg_week": 50, "storage_capacity_kg": 100, "cold_chain": True})
    assert r.status_code == 201
    rid = r.json()["id"]
    rn = client.post("/api/needs", json={
        "recipient_id": rid, "category": "dairy", "demand_kg": 20})
    assert rn.status_code == 201
    # cold-chain-incapable recipients must not accept cold-chain needs
    r2 = client.post("/api/recipients", json={
        "name": "No Fridge Charity", "lat": 3.15, "lng": 101.64,
        "storage_capacity_kg": 100, "cold_chain": False})
    rid2 = r2.json()["id"]
    rn2 = client.post("/api/needs", json={
        "recipient_id": rid2, "category": "frozen", "demand_kg": 10,
        "accepts_cold_chain": True})
    recipients = {x["name"]: x for x in client.get("/api/recipients").json()}
    assert recipients["No Fridge Charity"]["needs"][0]["accepts_cold_chain"] is False


def test_need_for_missing_recipient(client):
    r = client.post("/api/needs", json={"recipient_id": 99999, "category": "dairy", "demand_kg": 5})
    assert r.status_code == 404


def test_delete_donation(client):
    r = client.post("/api/donations", json={
        "title": "Del me", "category": "packaged", "quantity_kg": 3, "expires_in_hours": 24})
    did = r.json()["id"]
    assert client.delete(f"/api/donations/{did}").json()["ok"] is True
    assert client.delete(f"/api/donations/{did}").status_code == 404
