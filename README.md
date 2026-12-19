<p align="center">
  <h1 align="center">🥬 FoodRescue AI</h1>
  <p align="center"><b>Predict food surplus. Match it explainably. Move it efficiently.</b></p>
  <p align="center">Arbiter Hacks V1 — Theme Track: Rethinking Waste</p>
</p>

> **⚠️ Synthetic data disclaimer** — every record in this project is generated
> demo data for the fictional city of *"Fairview"*. Meals/CO₂e conversions are
> **demo assumptions** with disclosed factors, and all solver-vs-baseline
> percentages are measured on synthetic scenarios — none of these numbers
> represent real-world operational results.

---

## What it does

FoodRescue AI is a platform that helps restaurants and supermarkets redirect
surplus food to charities and shelters before it spoils. It combines:

| Capability | How |
|---|---|
| 🔮 **Surplus prediction** | Gradient-boosted weekly forecasts per donor & category, evaluated on a chronological hold-out against a mean baseline (no temporal leakage) |
| 🤝 **Explainable matching** | Weighted 5-factor score (quantity/category/distance/shelf-life/capacity) with per-factor breakdown, textual reasons, constraints and unmatched-reasons |
| 📐 **Optimal assignment** | SciPy **HiGHS** linear program maximising `kg + quality + urgency − distance` under hard quantity/storage/demand/safety constraints; greedy kept as baseline & fallback |
| 🚚 **Route optimisation** | Nearest-neighbour + 2-opt vehicle routing, capacity-limited, urgent (<2 h expiry) stops first, before/after distance comparison |
| 🧪 **What-If simulator** | Deactivate recipients, spike surplus, change demand/capacity — both baseline and scenario are recomputed live by the real engine; the DB is never mutated |
| 💬 **Grounded AI assistant** | Answers only from live application data, cites its sources, explicitly refuses to invent statistics (no external LLM) |
| 🗺️ **Network map** | Interactive OpenStreetMap view: donor surplus (size-coded, urgent-flagged), recipient capacity, and dashed straight-line estimated routes (clearly not road distance) |
| 📊 **Allocation analytics** | Allocated vs **delivered** food strictly distinguished; allocation rate, unmet demand, recipient coverage and category breakdown — all live |
| 🛡️ **Food safety first** | Cold-chain mismatches and <2 h shelf life are **hard constraints** — flagged for manual review, never auto-approved |

## Architecture

```
React 19 + TypeScript + Tailwind  ──HTTP──▶  FastAPI (Python)
Recharts · React Router                     ├─ routers/  management · matching · impact
                                            │            prediction · routing · whatif
                                            │            assistant · optimisation · plan · demo
                                            ├─ ml/       matching · predict · routing · optimizer
                                            └─ SQLite (foodrescue.db) + scikit-learn + SciPy HiGHS
```

Ten pages: Landing · Dashboard · Surplus Food · Recipients · AI Predictions ·
Matching · Routes · What-If · Impact · Assistant. Light/dark mode, loading /
empty / error states, mobile-responsive.

## Honest benchmark: greedy vs HiGHS

`tests/benchmark_fairness.py` runs both engines on **identical deep-copied
inputs** across **32 randomised synthetic scenarios** (tight/loose capacity,
low/high demand, perishables, cold-chain mismatches, inactive recipients) and
scores them with the same post-hoc metrics:

| Metric | Result |
|---|---|
| Solver proven optimal | **32 / 32** scenarios |
| Total rescued kg | greedy 838.3 → solver **848.2** (**+1.2 %**) |
| Per-scenario winner | solver 11 · tie 21 · greedy 0 |
| Match-quality (score) delta | **+5.8 points** — the solver's main edge is picking equal-volume plans with better quality & urgency |
| Worst case for solver | 0 % (tie) — it never does worse |

> During our own audit we caught and fixed a baseline bug (the greedy engine
> had allocated only one 0.5 kg lot per pair) that had inflated early numbers
> to "+446 %". The figures above are the corrected, honest ones. "Optimal"
> means the solver proves optimality of *this objective function* — not the
> maximum theoretically rescuable food.

## Test results

| Suite | Count | Status |
|---|---|---|
| Backend pytest (unit + integration) | 79 | ✅ all passing |
| Playwright e2e (real Chromium) | 10 checks | ✅ all passing |
| Fairness benchmark | 32 scenarios | ✅ 32/32 optimal |
| Production build (`npm run build`) | — | ✅ clean |

Covers normal / boundary / error paths: capacity & demand rejection, cold-chain
blocking, shelf-life review, duplicate-assignment protection, what-if database
immutability, assistant no-hallucination checks, demo-reset gating.

## Run it

```bash
# backend
cd backend
pip install -r requirements.txt
uvicorn main:app --port 8000        # seeds the synthetic Fairview dataset on startup

# frontend
cd frontend
npm install
npm run dev                         # http://localhost:5180

# tests
cd backend && python -m pytest tests/ -q
python tests/benchmark_fairness.py
cd ../e2e && npm i && node v09-regression.mjs   # needs both dev servers running
```

`DEMO_MODE` env var gates `POST /api/demo/reset`. It defaults to **false**, so
public deployments refuse reset with 403 — visitors cannot wipe the shared
database. Set `DEMO_MODE=true` only on private instances used for rehearsing.
Note: on free hosts (e.g. Render free tier) the SQLite disk is ephemeral and
the database re-seeds on every restart; the app holds no persistent user data
by design.

## Deployment (free tier)

See [docs/deployment.md](docs/deployment.md) — Render (backend) + Vercel or
Netlify (frontend), or a single Docker container serving both.

## Documentation

- [docs/architecture.md](docs/architecture.md) — system & data model
- [docs/algorithms.md](docs/algorithms.md) — scoring, LP formulation, routing, benchmark methodology
- [docs/test_report_v1.md](docs/test_report_v1.md) — full evidence report incl. audit corrections
- [docs/demo_script.md](docs/demo_script.md) — 3-minute demo script
- [docs/test_report_v1.md](docs/test_report_v1.md) — includes v1.4 addendum

## Known limitations

1. Distances are haversine **straight-line estimates** (labelled in the UI);
   road distance needs a routing service (e.g. OSRM).
2. The assignment LP is continuous (fractional kg), not integer lots.
3. No authentication — donor identity is a dropdown in demo mode.
4. The assistant is retrieval/keyword-based, not a generative LLM.
5. Impact conversions (0.45 kg/meal, 2.5 kg CO₂e/kg) are demo assumptions.
6. Single-vehicle fleet default; capacity is configurable per request.

## License

MIT — see [LICENSE](LICENSE). All third-party dependencies are permissively
licensed (MIT / BSD-2 / BSD-3 / Apache-2.0); a full audit found no copyleft
(GPL/AGPL) components.

## Built with

FastAPI · SQLAlchemy · SQLite · scikit-learn · SciPy (HiGHS) · React 19 ·
TypeScript · Vite · Tailwind CSS · Recharts · Playwright · pytest — 100 %
open source, zero paid APIs.
