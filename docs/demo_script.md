# FoodRescue AI — 3-Minute Demo Script (v1.4, honest numbers)

> Framing rule for the whole video: open by saying the data is synthetic and
> close the same way. Never present improvement figures as real-world results.

**Recording setup:** fresh DB seed, both servers running, 1280×720, light mode.
Wake the backend first (open Dashboard, wait for KPIs) before recording.
Pre-accept 2–3 donations so the map routes and impact numbers are populated.

---

## 0:00–0:20 — Hook

> "Every day, restaurants throw away edible food while food banks turn people
> away. The bottleneck isn't goodwill — it's logistics. FoodRescue AI is the
> operations layer for food rescue coordinators, NGOs and food banks: it
> predicts surplus, matches it explainably, moves it efficiently — and
> stress-tests the whole system. Everything you'll see runs on synthetic
> demo data for a fictional city — by design, so every number is reproducible."

**Screen:** Landing (hero + four-step section) → Dashboard.

## 0:20–0:40 — Predict

**Screen:** AI Predictions.

> "First, prediction. A gradient-boosted model forecasts each donor's weekly
> surplus. Evaluated on a chronological hold-out — the model never sees the
> test weeks — always shown against the mean baseline. Twelve weeks of
> history, four weeks of forecast, so outreach is scheduled before the waste
> happens. Prevention, not cleanup."

## 0:40–1:10 — Explainable matching

**Screen:** Matching. Click a donation card.

> "Matching is explainable by construction. Each recommendation has a score
> ring, its five-factor breakdown, a plain-language summary, reasons and
> constraints. And the safety design: this donation needs cold chain, this
> recipient has none — flagged, and it cannot be auto-approved. AI recommends;
> humans approve anything risky."

Click **Accept** with a quantity; show remaining-kg update and the
"Other feasible recipients" alternatives panel.

## 1:10–1:40 — Optimisation comparison & plan execution

**Screen:** Matching → **Greedy vs Solver**.

> "Does global optimisation actually beat greedy — fairly? Both engines get
> identical inputs and hard constraints, scored by the same metrics. Across
> 32 synthetic scenarios the solver is proven optimal in every one, rescues
> slightly more food and consistently picks higher-quality, urgency-aware
> plans. When the solver proves optimality, we say exactly that: optimal for
> this objective function — not maximum possible rescue."

Click **Execute optimiser plan**.

> "Executing re-validates every constraint at the moment of truth — capacity,
> demand, expiry, cold chain, duplicates. Unsafe items are skipped with a
> visible reason."

## 1:40–2:00 — Network map

**Screen:** Network Map.

> "This is the coordinator's view: every donor and recipient on the map.
> Marker size shows open kilograms, red rings flag donations expiring within
> six hours, and the dashed lines are allocated routes. We're honest about
> them: they're straight-line estimates, not road distances."

Hover a donor marker; show a tooltip with item-level detail.

## 2:00–2:25 — Impact analytics & What-If

**Screen:** Impact.

> "Impact analytics separate what's *allocated* from what's *confirmed
> delivered* — two different things. Allocation rate, unmet weekly demand,
> recipient coverage, category breakdown. Meals and CO₂e are labelled demo
> assumptions, right on the page."

**Screen:** What-If (brief). Deactivate the largest recipient; run.

> "And the What-If simulator recomputes scenarios live with the real engine —
> the database is never touched. That's resilience planning before a
> disruption happens."

## 2:25–2:45 — Grounded assistant

**Screen:** AI Assistant.

> "The assistant answers only from live data and cites its sources."

Click "How much food has been rescued?" — show the sourced answer.

## 2:45–3:00 — Close

> "FoodRescue AI: predict, match, route, simulate — safety as a hard
> constraint, honesty as a design principle. FastAPI, scikit-learn, HiGHS
> and React; 79 automated tests; zero paid APIs. Synthetic data, disclosed
> assumptions, reproducible numbers. Thank you."

---

### Shot list
1. Landing hero → four-step section
2. Predictions metric cards + area chart
3. Matching score ring + factor bars + NL summary
4. Cold-chain safety flag (red)
5. Accept with quantity + alternatives panel
6. Greedy vs Solver table + "objective proven optimal" badge
7. Plan execution with skip reasons
8. Network Map: legend, markers, dashed routes, marker tooltip
9. Impact: allocated-vs-delivered KPIs, category chart, coverage table
10. What-If before/after KPIs
11. Assistant sourced answer
