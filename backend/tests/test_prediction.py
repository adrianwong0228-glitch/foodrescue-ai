"""Milestone 4 tests: prediction — chronological split, honest metrics."""
from __future__ import annotations

import pathlib
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

import database  # noqa: E402
from main import app  # noqa: E402
from ml.predict import train_and_evaluate  # noqa: E402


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


def test_prediction_structure(client):
    r = client.get("/api/predict").json()
    assert r["ok"] is True
    assert r["train_records"] + r["test_records"] == r["n_records"]
    assert r["train_records"] > r["test_records"]
    assert "chronological" in r["split_note"]
    for model in ("baseline", "gradient_boosting"):
        m = r[model]
        assert m["mae"] >= 0 and m["rmse"] >= m["mae"] - 1e-9
        assert -1.0 <= m["r2"] <= 1.0 or m["r2"] < 0  # R2 can be negative; just numeric
    assert len(r["forecast_next_4_weeks"]) > 0
    assert all(f["predicted_kg"] >= 0 for f in r["forecast_next_4_weeks"])


def test_no_data_returned_gracefully(tmp_path, monkeypatch):
    test_db = tmp_path / "empty.db"
    monkeypatch.setattr(database, "engine", database.create_engine(
        f"sqlite:///{test_db}", connect_args={"check_same_thread": False}))
    database.SessionLocal = database.sessionmaker(bind=database.engine, autoflush=False)
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    result = train_and_evaluate()
    assert result["ok"] is False and "not enough history" in result["message"]


def test_metrics_are_finite_and_reasonable(client):
    r = client.get("/api/predict").json()
    # on our synthetic 12-week data, GB should achieve MAE well below the
    # data range (surplus values run up to ~60 kg); if not, we report it
    # honestly rather than hiding it, but sanity-check magnitudes
    assert r["gradient_boosting"]["mae"] < 100
    assert r["baseline"]["mae"] < 100
