"""v1.1 tests: plan execution with re-validation, demo reset gating."""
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


def _mk(client, **d):
    body = {"title": "T", "category": "produce", "quantity_kg": 20, "expires_in_hours": 48}
    body.update(d)
    did = client.post("/api/donations", json=body).json()["id"]
    rid = client.post("/api/recipients", json={
        "name": f"R{did}", "lat": 3.14, "lng": 101.63, "demand_kg_week": 70,
        "storage_capacity_kg": 100}).json()["id"]
    return did, rid


def test_execute_plan_normal(client):
    did, rid = _mk(client)
    r = client.post("/api/plan/execute", json={
        "items": [{"donation_id": did, "recipient_id": rid, "quantity_kg": 10}]})
    assert r.status_code == 200
    body = r.json()
    assert body["executed_count"] == 1 and body["executed_kg"] == 10
    dons = {d["id"]: d for d in client.get("/api/donations").json()}
    assert dons[did]["remaining_kg"] == 10 and dons[did]["status"] == "partially_matched"


def test_execute_plan_rejects_over_capacity(client):
    did, rid = _mk(client)
    client.post("/api/plan/execute", json={
        "items": [{"donation_id": did, "recipient_id": rid, "quantity_kg": 10}]})
    # second plan for same pair must be skipped (duplicate protection)
    r = client.post("/api/plan/execute", json={
        "items": [{"donation_id": did, "recipient_id": rid, "quantity_kg": 5}]})
    body = r.json()
    assert body["executed_count"] == 0 and body["skipped_count"] == 1
    assert "already has an assignment" in body["items"][0]["reason"]


def test_execute_plan_duplicate_in_same_plan(client):
    did, rid = _mk(client)
    r = client.post("/api/plan/execute", json={"items": [
        {"donation_id": did, "recipient_id": rid, "quantity_kg": 5},
        {"donation_id": did, "recipient_id": rid, "quantity_kg": 5}]})
    body = r.json()
    assert body["executed_count"] == 1 and body["skipped_count"] == 1
    assert "duplicate pair" in body["items"][1]["reason"]


def test_execute_plan_cold_chain_safety(client):
    did, rid = _mk(client, category="dairy", needs_cold_chain=True)
    # recipient has no cold chain (default false)
    r = client.post("/api/plan/execute", json={
        "items": [{"donation_id": did, "recipient_id": rid, "quantity_kg": 5}]})
    body = r.json()
    assert body["executed_count"] == 0
    assert "cold-chain" in body["items"][0]["reason"]


def test_execute_plan_short_shelf_life_skipped(client):
    did, rid = _mk(client, expires_in_hours=1.5)
    r = client.post("/api/plan/execute", json={
        "items": [{"donation_id": did, "recipient_id": rid, "quantity_kg": 5}]})
    body = r.json()
    assert body["executed_count"] == 0
    assert "manual review" in body["items"][0]["reason"]


def test_execute_plan_exceeds_remaining(client):
    did, rid = _mk(client)
    r = client.post("/api/plan/execute", json={
        "items": [{"donation_id": did, "recipient_id": rid, "quantity_kg": 25}]})
    body = r.json()
    assert body["executed_count"] == 0
    assert "exceeds donation remaining" in body["items"][0]["reason"]


def test_execute_plan_partial_success_mix(client):
    d1, r1 = _mk(client, title="A")
    d2, r2 = _mk(client, title="B", category="dairy", needs_cold_chain=True)
    r = client.post("/api/plan/execute", json={"items": [
        {"donation_id": d1, "recipient_id": r1, "quantity_kg": 8},
        {"donation_id": d2, "recipient_id": r2, "quantity_kg": 5}]})
    body = r.json()
    assert body["executed_count"] == 1 and body["skipped_count"] == 1
    assert body["executed_kg"] == 8


def test_demo_reset_gated_off(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "false")
    r = client.post("/api/demo/reset")
    assert r.status_code == 403


def test_demo_reset_enabled_in_demo_mode(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "true")
    r = client.post("/api/demo/reset")
    assert r.status_code == 200 and r.json()["ok"] is True
