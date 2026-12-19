"""v1.4 tests: network map API."""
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


def test_network_payload_shape(client):
    r = client.get("/api/map/network").json()
    assert {"markers", "routes", "map_attribution", "distance_note", "disclaimer"} <= set(r.keys())
    assert len(r["markers"]) == 12  # 7 donors + 5 recipients
    kinds = {m["kind"] for m in r["markers"]}
    assert kinds == {"donor", "recipient"}
    for m in r["markers"]:
        assert "lat" in m and "lng" in m and "name" in m


def test_donor_markers_carry_open_donations(client):
    r = client.get("/api/map/network").json()
    donors = [m for m in r["markers"] if m["kind"] == "donor"]
    assert donors and all("open_donations" in d for d in donors)
    assert any(d["total_open_kg"] > 0 for d in donors)
    assert any("urgent_count" in d for d in donors)


def test_recipient_markers_carry_capacity(client):
    r = client.get("/api/map/network").json()
    recs = [m for m in r["markers"] if m["kind"] == "recipient"]
    assert recs and all("weekly_demand_kg" in x and "storage_free_kg" in x for x in recs)


def test_routes_only_after_accept_and_disclosure(client):
    r0 = client.get("/api/map/network").json()
    assert r0["routes"] == []
    assert "straight-line" in r0["distance_note"]
    assert "synthetic" in r0["disclaimer"]
    # accept one donation -> one leg
    did = client.post("/api/donations", json={
        "title": "MapT", "category": "produce", "quantity_kg": 5,
        "expires_in_hours": 24}).json()["id"]
    rid = client.post("/api/recipients", json={
        "name": "MapR", "lat": 3.15, "lng": 101.65,
        "storage_capacity_kg": 50}).json()["id"]
    assert client.post("/api/matching/accept", json={
        "donation_id": did, "recipient_id": rid, "quantity_kg": 5}).status_code == 200
    r1 = client.get("/api/map/network").json()
    assert len(r1["routes"]) == 1
    assert r1["routes"][0]["quantity_kg"] == 5
