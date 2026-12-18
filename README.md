# FoodRescue AI

AI-powered food waste prediction and redistribution platform, built for
Arbiter Hacks V1 (Theme Track: Rethinking Waste).

> **All data in this project is synthetic.** The bundled demo dataset describes a
> fictional city ("Fairview") and fictional organisations. Any impact metrics are
> clearly labelled estimates.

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
python -m pytest tests/ -q
```

## Roadmap

See CHANGELOG.md for per-milestone progress.

## Documentation

- `docs/architecture.md` — system architecture
- `docs/algorithms.md` — matching, prediction and routing algorithms
- `docs/demo_script.md` — 3-minute demo script
