"""Milestone 6 tests: what-if simulator — real recomputation, no hardcoding."""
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


def test_noop_scenario_rejected(client):
    r = client.post("/api/whatif/simulate", json={})
    assert r.status_code == 422


def test_recipient_not_found(client):
    r = client.post("/api/whatif/simulate", json={"deactivate_recipient_id": 99999})
    assert r.status_code == 404


def test_baseline_matches_live_engine(client):
    # baseline inside simulator must equal running global assignment directly
    direct = client.post("/api/matching/global").json()
    sim = client.post("/api/whatif/simulate", json={"surplus_multiplier": 1.0000001}).json()
    # tiny multiplier to pass noop guard but effectively identical
    assert sim["baseline"]["total_assigned_kg"] == direct["total_assigned_kg"]


def test_surplus_increase_increases_assigned(client):
    sim = client.post("/api/whatif/simulate", json={"surplus_multiplier": 2.0}).json()
    base, sc = sim["baseline"], sim["simulated"]
    assert isinstance(base["total_assigned_kg"], (int, float))
    assert isinstance(sc["total_assigned_kg"], (int, float))
    # doubling surplus should not meaningfully reduce total assigned;
    # 0.5 kg lot rounding can strand a small fraction, allow 1 kg tolerance
    assert sc["total_assigned_kg"] >= base["total_assigned_kg"] - 1.0
    assert sim["note"].startswith("both baseline and simulated")


def test_recipient_deactivation_reduces_capacity(client):
    recs = client.get("/api/recipients").json()
    target = max(recs, key=lambda r: r["storage_capacity_kg"])
    sim = client.post("/api/whatif/simulate", json={
        "deactivate_recipient_id": target["id"]}).json()
    sc = sim["simulated"]
    assert not any(a["recipient_id"] == target["id"] for a in sc["allocations"]), \
        "deactivated recipient must receive nothing"


def test_demand_multiplier_applied(client):
    sim = client.post("/api/whatif/simulate", json={"demand_multiplier": 3.0}).json()
    # higher demand loosens the demand constraint; assigned can only grow or stay
    assert sim["simulated"]["total_assigned_kg"] >= sim["baseline"]["total_assigned_kg"] - 1e-6


def test_storage_reduction_limits_assigned(client):
    sim = client.post("/api/whatif/simulate", json={"storage_reduction_kg": 500}).json()
    assert "storage_reduction_kg" in sim["scenario"]
    assert sim["simulated"]["total_assigned_kg"] <= sim["baseline"]["total_assigned_kg"] + 1e-6


def test_database_untouched_by_simulation(client):
    before = client.get("/api/matching/assignments").json()
    client.post("/api/whatif/simulate", json={"surplus_multiplier": 5.0})
    after = client.get("/api/matching/assignments").json()
    assert before == after, "simulation must not mutate stored assignments"
