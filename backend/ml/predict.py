"""Food surplus prediction (Milestone 4).

Chronological train/test split (no shuffling — prevents temporal leakage).
Baseline: per-category mean of the training window.
Model: GradientBoostingRegressor on [week_index, donor_id, category] features.
Metrics: MAE, RMSE, R2 on the held-out final weeks. Reported honestly.
"""
from __future__ import annotations

import datetime as dt

import database
from database import Organization, SurplusHistory


def _features(rows: list[SurplusHistory], cat_index: dict[str, int]) -> list[list[float]]:
    start = min(r.week_start for r in rows)
    out = []
    for r in rows:
        week_idx = (r.week_start - start).days // 7
        out.append([float(week_idx), float(r.donor_id),
                    float(cat_index.get(r.category, -1))])
    return out


def train_and_evaluate(db=None) -> dict:
    from sklearn.dummy import DummyRegressor
    from sklearn.ensemble import GradientBoostingRegressor
    from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

    own = False
    if db is None:
        database.init_db()
        db = database.SessionLocal()
        own = True
    try:
        rows = db.query(SurplusHistory).order_by(SurplusHistory.week_start).all()
        if len(rows) < 10:
            return {"ok": False, "message": "not enough history to train"}

        cats = sorted({r.category for r in rows})
        cat_index = {c: i for i, c in enumerate(cats)}
        X = _features(rows, cat_index)
        y = [r.surplus_kg for r in rows]

        # chronological split: first 75% train, last 25% test
        split = int(len(rows) * 0.75)
        X_tr, X_te = X[:split], X[split:]
        y_tr, y_te = y[:split], y[split:]

        baseline = DummyRegressor(strategy="mean").fit(X_tr, y_tr)
        gb = GradientBoostingRegressor(n_estimators=150, max_depth=3,
                                       learning_rate=0.08, random_state=42)
        gb.fit(X_tr, y_tr)

        def metrics(model):
            pred = model.predict(X_te)
            return {
                "mae": round(mean_absolute_error(y_te, pred), 2),
                "rmse": round(mean_squared_error(y_te, pred) ** 0.5, 2),
                "r2": round(r2_score(y_te, pred), 3),
            }

        base_m, gb_m = metrics(baseline), metrics(gb)

        # future forecast: next 4 weeks per donor/category
        start = min(r.week_start for r in rows)
        last_week = max(r.week_start for r in rows)
        donors = db.query(Organization).filter(Organization.role == "donor").all()
        forecast = []
        for w in range(1, 5):
            wk = last_week + dt.timedelta(weeks=w)
            week_idx = (wk - start).days // 7
            for d in donors:
                for c in rows:
                    if c.donor_id == d.id and c.category not in [f["category"] for f in forecast if f["donor"] == d.name]:
                        pass
            # build per donor/category prediction
            for d in donors:
                seen_cats = {r.category for r in rows if r.donor_id == d.id}
                for c in seen_cats:
                    pred = gb.predict([[float(week_idx), float(d.id),
                                        float(cat_index[c])]])[0]
                    forecast.append({
                        "week": wk.date().isoformat(), "donor": d.name,
                        "donor_id": d.id, "category": c,
                        "predicted_kg": round(max(pred, 0.0), 1),
                    })

        # historical series for charting (per week totals)
        hist: dict[str, float] = {}
        for r in rows:
            k = r.week_start.date().isoformat()
            hist[k] = round(hist.get(k, 0) + r.surplus_kg, 1)

        return {
            "ok": True,
            "n_records": len(rows),
            "train_records": split, "test_records": len(rows) - split,
            "split_note": "chronological 75/25 split — model never sees test-window data during training",
            "baseline": {"name": "Training-mean baseline", **base_m},
            "gradient_boosting": {"name": "GradientBoostingRegressor", **gb_m},
            "forecast_next_4_weeks": forecast,
            "history_weekly_totals": [{"week": k, "surplus_kg": v}
                                      for k, v in sorted(hist.items())],
            "recommendations": _recommendations(gb_m, base_m, forecast),
        }
    finally:
        if own:
            db.close()


def _recommendations(gb_m: dict, base_m: dict, forecast: list[dict]) -> list[str]:
    recs = []
    if gb_m["mae"] < base_m["mae"]:
        recs.append(f"Gradient boosting beats the baseline on MAE ({gb_m['mae']} vs {base_m['mae']} kg) — usable for weekly planning.")
    else:
        recs.append("Model does not beat the baseline on MAE yet; use historical averages for planning until more data accumulates.")
    by_week: dict[str, float] = {}
    for f in forecast:
        by_week[f["week"]] = round(by_week.get(f["week"], 0) + f["predicted_kg"], 1)
    peak = max(by_week.items(), key=lambda kv: kv[1], default=None)
    if peak:
        recs.append(f"Highest predicted surplus week is {peak[0]} (~{peak[1]} kg) — schedule extra recipient outreach then.")
    recs.append("Donors trending upward should review production planning for their peak categories.")
    return recs
