# FoodRescue AI — 3-Minute Demo Script (v1.1, honest numbers)

> Framing rule for the whole video: open by saying the data is synthetic and
> close the same way. Never present improvement figures as real-world results.

**Recording setup:** fresh DB (`python seed.py`), both servers running,
1280×720, light mode, browser zoom 100%. Pre-run "Run global assignment" once
so the Matching page has data.

---

## 0:00–0:20 — Hook

> "Every day, restaurants throw away edible food while food banks turn people
> away. The bottleneck isn't goodwill — it's logistics. FoodRescue AI is the
> operations layer for food rescue: it predicts surplus, matches it
> explainably, moves it efficiently — and stress-tests the whole system.
> Everything you'll see runs on synthetic demo data for a fictional city —
> by design, so every number is reproducible."

**Screen:** Landing page → Dashboard.

## 0:20–0:45 — Predict

**Screen:** AI Predictions.

> "First, prediction. A gradient-boosted model forecasts each donor's weekly
> surplus. We evaluate it on a chronological hold-out — the model never sees
> the test weeks — and we always show the mean baseline next to it. The chart
> shows twelve weeks of history and four weeks of forecast, so outreach can
> be scheduled before the waste happens. Prevention, not cleanup."

## 0:45–1:20 — Explainable matching

**Screen:** Matching. Select a donation.

> "Matching is explainable by construction. Every recommendation shows its
> five-factor breakdown — quantity, category, distance, shelf life, capacity —
> plus reasons and constraints. Watch the safety design: this donation needs
> cold chain, this recipient has none — it's flagged and can't be
> auto-approved. AI recommends; humans approve anything risky."

Click **Accept** with a quantity; show the remaining-kg update.

## 1:20–1:55 — Solver comparison & plan execution

**Screen:** Matching → **Greedy vs Solver** button.

> "Now the core question: does global optimisation actually beat a greedy
> baseline — fairly? Both engines get identical inputs and hard constraints,
> and we score them with the same metric. Across 32 synthetic scenarios the
> solver is proven optimal in every one, rescues slightly more food — 1.2%
> total — and consistently picks higher-quality, more urgent-aware plans:
> almost 6 score points better. And it never loses. When the solver proves
> optimality, we say exactly what that means: optimal for this objective
> function, not maximum possible rescue."

Click **Execute optimiser plan**.

> "Executing the plan re-validates every constraint at the moment of truth —
> capacity, demand, expiry, cold chain, duplicates. Anything unsafe is skipped
> with a reason, visible right here."

## 1:55–2:25 — What-If

**Screen:** What-If. Deactivate the largest recipient; run.

> "What if a shelter goes offline? What if a surplus spike hits? Both the
> baseline and the scenario are recomputed live by the real matching engine —
> nothing is hardcoded, and the database is provably untouched. You see the
> rescued-kg delta instantly: that's resilience planning before disruption."

## 2:25–2:45 — Impact & grounded assistant

**Screen:** Impact → Assistant.

> "Impact analytics report rescued kilograms, meals and CO₂e — with the
> conversion factors disclosed as demo assumptions, right on the page. And
> the assistant answers only from live data."

Type: "how much food has been rescued?" — show the sourced answer.

## 2:45–3:00 — Close

> "FoodRescue AI: predict, match, route, simulate — with safety as a hard
> constraint and honesty as a design principle. FastAPI, scikit-learn, HiGHS
> and React; 68 automated tests; zero paid APIs. Synthetic data, disclosed
> assumptions, reproducible numbers. Thank you."

---

### Shot list
1. Landing → Dashboard (3s pan)
2. Predictions page (hold 4s on metrics)
3. Matching recommendation breakdown (zoom factor bars)
4. Cold-chain flag demo
5. Accept with quantity
6. Greedy vs Solver table + proven-optimal badge
7. Plan execution with skip reasons
8. What-If before/after KPIs
9. Assistant sourced answer
10. Impact disclosure panel
