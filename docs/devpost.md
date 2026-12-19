# Devpost Submission Copy (Theme Track: Rethinking Waste)

> Every figure below is from synthetic demo data with disclosed assumptions.
> No claim in this copy represents real-world operational results.

---

## Project Name
FoodRescue AI

## Tagline
Predict food surplus before it happens, match it explainably, move it efficiently — and stress-test the whole rescue system before disaster strikes.

## Inspiration
Every day, restaurants and supermarkets throw away edible food while food banks turn people away. The bottleneck isn't goodwill — it's logistics: who has surplus, who needs it, and how do you move it before it spoils? Most food-waste tools are directories; almost none predict waste, prove their matching is optimal, or rehearse disruptions. We wanted to build the operations layer that food rescue actually needs — with honesty about what the numbers mean.

## What it does
FoodRescue AI is a full food-rescue operations platform:
- **Predicts** weekly food surplus per donor and category with a gradient-boosted model, honestly evaluated on a chronological hold-out against a baseline.
- **Matches** donations to recipient organisations with a 5-factor explainable score — every recommendation shows its factor breakdown, reasons, constraints, and why a recipient was *not* matched.
- **Optimises globally** with a HiGHS linear program (maximising rescued kg + match quality + urgency − distance under hard quantity, storage, demand and safety constraints), benchmarked against the greedy baseline on identical inputs.
- **Executes plans safely**: committing an optimiser plan re-validates every constraint at execution time and skips anything unsafe with an explicit reason.
- **Routes** pickups with capacity-limited vehicle routing (nearest-neighbour + 2-opt), urgent stops first, with before/after distance comparison.
- **Simulates disruptions** — deactivate a shelter, spike surplus, cut storage — and both baseline and scenario are recomputed live by the real engine, never hardcoded.
- **Visualises the network** — an interactive OpenStreetMap view of donor surplus (size-coded, urgency-flagged), recipient capacity and allocated routes (straight-line estimates, clearly labelled).
- **Separates allocated from delivered** — impact analytics distinguish committed food from confirmed deliveries, with allocation rate, unmet demand, recipient coverage and per-category breakdown.
- **Explains itself**: an assistant that answers only from live application data, cites its sources, and refuses to invent statistics.

Food safety is a hard constraint, not a score component: cold-chain mismatches and critically short shelf life are flagged for human review and can never be auto-approved.

## How we built it
- **Backend:** Python FastAPI + SQLAlchemy + SQLite — fully seeded synthetic dataset ("Fairview", a fictional city) auto-generated on startup.
- **ML:** scikit-learn GradientBoostingRegressor for prediction, with a chronological 75/25 train/test split to prevent temporal leakage; the mean-baseline comparison is always shown alongside.
- **Optimisation:** SciPy `linprog(method="highs")` for the assignment LP; nearest-neighbour + 2-opt for routing.
- **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS + Recharts; ten pages including a What-If simulator and a grounded chat assistant.
- **Testing:** 68 pytest cases (capacity rejection, cold-chain blocking, duplicate protection, what-if DB immutability, assistant no-hallucination) plus Playwright end-to-end tests on real Chromium covering every POST flow with request/response/database/UI evidence.

## Challenges we ran into
- **Auditing our own headline number.** Our first benchmark claimed the solver rescued "+446% more food" than greedy. While preparing this submission we audited the statistic and found the *baseline was broken*: the greedy engine allocated only one 0.5 kg lot per donation-recipient pair, artificially handicapping it. We fixed the baseline to multi-pass allocation and re-ran everything. The honest result: **+1.2% total rescued kg, +5.8 points match quality, solver proven optimal in 32/32 scenarios, and it never loses to greedy**. We retracted every inflated figure and shipped the corrected numbers.
- **Fair comparison methodology.** Both engines now receive deep-copied identical inputs and are scored by the same post-hoc metrics — and "optimal" is stated only as optimality of the objective function, never as "maximum possible rescue".
- **Fixing a silent production styling failure.** The first deployment shipped a pale-grey unstyled page: the Tailwind Vite plugin was installed but never registered, so utility classes were silently missing from the production build. A config audit plus live screenshot verification caught it before judges did.
- **Trusting the frontend.** An automation-tooling quirk made POST buttons look broken. We built an instrumented Playwright suite that logs every request, response and database row, proving the app worked and isolating the tooling issue — no guessing.
- **Honest metrics under a small dataset.** With 12 weeks of synthetic history, the GB model could overfit; the chronological split and baseline comparison keep the claim measurable.

## Accomplishments that we're proud of
- A food-safety design where unsafe donations **cannot** be auto-approved by the AI — enforced at the API layer and covered by tests.
- Explainability by construction: every match carries its factor scores, reasons, constraints and unmatched-reasons.
- A What-If simulator that provably never mutates the database while recomputing scenarios with the real engine.
- Catching our own inflated benchmark through internal audit, and publishing the corrected numbers with the story of the mistake.
- Zero paid APIs, 100% open-source stack, 68 automated tests plus browser-level e2e evidence.

## What we learned
- Optimization gains depend entirely on baseline fairness — we learned to benchmark the benchmark before believing a headline number.
- Chronological splits are the only honest way to evaluate time-series predictions.
- "AI recommends, humans approve" is implementable as a hard architectural constraint, not just a slogan.
- Grounded assistants are possible without an LLM: retrieval + live queries + explicit refusal beats confident hallucination.

## What's next for FoodRescue AI
- Real road-distance routing via OSRM and live map visualisation.
- Optional LLM layer on top of the grounded retrieval assistant, with the same no-invention guarantees.
- Multi-day demand forecasting and price/expiry-aware dynamic acceptance windows.
- Authentication with multi-organisation roles, and an audited manual-review queue for flagged donations.
- Piloting with a real food bank would require replacing synthetic data, verified conversion factors, and privacy review — the current release is explicitly a synthetic-data demonstration.

## Theme Track: waste problem and impact measurement
**The specific waste problem:** edible surplus food generated by restaurants and supermarkets is landfilled because matching it to recipients, under time pressure and safety constraints, is operationally hard. Food waste in landfill generates methane; rescuing it also displaces food that would otherwise be produced and transported.

**How we'd measure whether it worked** (on synthetic data, with these exact definitions):
1. **Rescued kg** — kg of accepted, executed assignments per week (primary metric; computed live from the assignments table).
2. **Rescue rate** — rescued kg ÷ registered surplus kg; the What-If simulator reports this before/after every scenario.
3. **Match quality** — mean 5-factor match score of executed assignments; the solver's +5.8-point advantage over greedy is exactly this metric.
4. **Time-to-match** — donation registration → acceptance latency (measurable from timestamps; excluded from the demo claims because the synthetic dataset doesn't exercise it).
5. **Estimated meals & CO₂e avoided** — secondary, clearly labelled demo assumptions (0.45 kg/meal; 2.5 kg CO₂e/kg food), disclosed on the Impact page and via `/api/impact/factors`.

A real-world deployment would validate these against actual landfill-weight records and recipient intake logs; this submission demonstrates the measurement machinery on synthetic data only.

## Built With
fastapi · sqlalchemy · sqlite · scikit-learn · scipy · react · typescript · vite · tailwindcss · recharts · playwright · pytest

---
*All data and metrics in this submission come from synthetic demo datasets. Impact conversion factors are disclosed demo assumptions. No figures represent real-world operational results.*
