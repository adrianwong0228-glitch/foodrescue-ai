# FoodRescue AI

AI-powered food waste prediction and redistribution platform, built for
Arbiter Hacks V1 (Theme Track: Rethinking Waste).

> **All data in this project is synthetic.** The bundled demo dataset describes a
> fictional city ("Fairview") and fictional organisations. All impact metrics
> (meals, CO2e) are DEMO ASSUMPTIONS with disclosed factors — none are agency-
> verified. All solver-vs-greedy improvement percentages are measured on synthetic
> scenarios, not real-world operations.

## Stack (100% free / open source, no paid APIs)

- **Backend:** Python FastAPI + SQLAlchemy + SQLite
- **ML:** scikit-learn (surplus prediction), SciPy (route optimisation)
- **Frontend:** React + TypeScript + Vite + Tailwind CSS + Recharts + Leaflet (OpenStreetMap)

## Quick start — backend

```bash
cd backend
pip install -r requirements.txt
python seed.py        # optional; also runs automatically on startup
uvicorn main:app --reload --port 8000
```

`DEMO_MODE` env var (default `true`) gates the `/api/demo/reset` endpoint.
Set `DEMO_MODE=false` in any non-demo deployment so the database cannot be
wiped publicly.

API docs: http://127.0.0.1:8000/docs

## Quick start — frontend

```bash
cd frontend
npm install
npm run dev
```

## Tests

```bash
cd backend
python -m pytest tests/ -q                    # 68 unit/integration tests
python tests/benchmark_fairness.py            # 32-scenario greedy-vs-HiGHS benchmark
cd ../e2e && node p0-diagnose.mjs             # Playwright POST-flow verification
cd ../e2e && node v09-regression.mjs          # 10-point GUI regression (dev servers required)
```

## Roadmap

See CHANGELOG.md for per-milestone progress.

## Documentation

- `docs/architecture.md` — system architecture
- `docs/algorithms.md` — matching, prediction and routing algorithms
- `docs/demo_script.md` — 3-minute demo script
