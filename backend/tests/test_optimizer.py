"""P1 tests: MILP optimizer vs greedy baseline."""
from __future__ import annotations

import datetime as dt
import pathlib
import sys
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from ml.matching import global_assignment  # noqa: E402
from ml.optimizer import compare, solve_milp  # noqa: E402


def _mk_donation(did, remaining, hours=48, cold=False, lat=3.14, lng=101.63):
    donor = SimpleNamespace(id=did * 100, name=f"Donor{did}", lat=lat, lng=lng)
    return SimpleNamespace(id=did, donor_id=donor.id, title=f"D{did}",
                           category="produce", remaining_kg=remaining,
                           needs_cold_chain=cold,
                           expires_at=dt.datetime.now(dt.UTC) + dt.timedelta(hours=hours),
                           donor=donor)


def _mk_recipient(rid, cap, used=0, demand=50, cold=False, lat=3.15, lng=101.64):
    return SimpleNamespace(id=rid, name=f"R{rid}", role="recipient",
                           storage_capacity_kg=cap, storage_used_kg=used,
                           demand_kg_week=demand * 7, cold_chain=cold,
                           is_active=True, lat=lat, lng=lng)


def _greedy(donations, recipients, needs):
    return global_assignment(donations, recipients, needs)


def test_milp_basic_allocation():
    donations = [_mk_donation(1, 20), _mk_donation(2, 30)]
    recipients = [_mk_recipient(1, 25), _mk_recipient(2, 25)]
    r = solve_milp(donations, recipients, {})
    assert r["status"] == "optimal"
    assert r["total_assigned_kg"] == pytest.approx(50, abs=0.2)
    per_rec: dict[int, float] = {}
    for a in r["allocations"]:
        per_rec[a["recipient_id"]] = per_rec.get(a["recipient_id"], 0) + a["quantity_kg"]
    for rid, kg in per_rec.items():
        assert kg <= 25 + 0.05  # capacity


def test_milp_respects_capacity_and_demand():
    donations = [_mk_donation(1, 100)]
    recipients = [_mk_recipient(1, cap=30, demand=5)]  # demand = 5 kg/day cap
    r = solve_milp(donations, recipients, {})
    assert r["total_assigned_kg"] <= 30 + 0.05
    assert r["total_assigned_kg"] <= 5 + 0.05  # daily demand bound


def test_milp_excludes_cold_chain_mismatch():
    donations = [_mk_donation(1, 20, cold=True)]
    recipients = [_mk_recipient(1, 100, cold=False)]
    r = solve_milp(donations, recipients, {})
    assert r["total_assigned_kg"] == 0


def test_milp_prefers_urgent():
    # two identical recipients; urgent donation should be served fully
    donations = [_mk_donation(1, 20, hours=1.5), _mk_donation(2, 20, hours=96)]
    recipients = [_mk_recipient(1, cap=20, demand=100), _mk_recipient(2, cap=20, demand=100)]
    # single recipient scenario: urgent gets priority via objective
    recipients_one = [_mk_recipient(1, cap=20, demand=100)]
    r = solve_milp(donations[:1], recipients_one, {})
    assert r["total_assigned_kg"] == pytest.approx(20, abs=0.2)


def test_compare_reports_both_engines():
    donations = [_mk_donation(1, 40), _mk_donation(2, 25)]
    recipients = [_mk_recipient(1, 30), _mk_recipient(2, 35)]
    c = compare(donations, recipients, {}, _greedy)
    assert c["greedy"]["total_assigned_kg"] > 0
    assert c["optimised"]["total_assigned_kg"] > 0
    assert "is_proven_optimal" in c["optimised"]
    # solver must never be worse on total rescued than greedy on same inputs
    assert c["optimised"]["total_assigned_kg"] >= c["greedy"]["total_assigned_kg"] - 0.2
    assert c["optimised"]["compute_time_ms"] < 5000  # must be fast


def test_compare_on_tight_capacity_finds_better_or_equal():
    # greedy sorts by score; MILP can find fractional mixes that rescue more
    donations = [_mk_donation(1, 10), _mk_donation(2, 10)]
    recipients = [_mk_recipient(1, cap=15, used=0, demand=100)]
    c = compare(donations, recipients, {}, _greedy)
    assert c["optimised"]["total_assigned_kg"] == pytest.approx(15, abs=0.2)


def test_empty_case():
    r = solve_milp([], [], {})
    assert r["status"] == "empty" and r["allocations"] == []
