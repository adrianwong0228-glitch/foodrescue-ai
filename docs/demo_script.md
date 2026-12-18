# FoodRescue AI — 3-Minute Demo Script

> Everything shown runs on synthetic demo data for the fictional city of
> "Fairview". Say this explicitly once at the start — it pre-empts the "is
> this real data?" question and shows integrity.

## 0:00–0:20 — Hook & problem

"The average supermarket throws away food every single day while food banks
turn people away. The bottleneck isn't goodwill — it's logistics: who has
surplus, who needs it, and how do you get it there before it spoils?
FoodRescue AI tackles exactly that, in the Rethinking Waste theme."

## 0:20–0:50 — Prediction (technical credibility)

Open **AI Predictions**.
- "We trained a gradient-boosted model on twelve weeks of surplus history
  from seven donors. It's evaluated on a chronological hold-out — no leakage —
  and we always show the baseline next to it: MAE drops from 8.9 kilograms to
  1.8. That's honest, measured model value."
- Point at the history-vs-forecast chart and the recommendation card:
  "next week's peak is ~417 kg, so the platform schedules extra recipient
  outreach in advance — prevention, not cleanup."

## 0:50–1:30 — Explainable matching

Open **Matching**, select a donation.
- "Every recommendation is explainable. Here: score 61 — the factors are
  shown: category need 100, distance 90, capacity 6. Reasons, constraints,
  and distance are all visible."
- Click **Accept** — show the donation's remaining kg drop.
- Safety story: pick a ❄️ donation for a non-cold recipient — "cold-chain
  mismatch is a hard constraint. The system flags it for manual review and
  refuses to auto-approve. AI recommends; humans approve anything risky."
- Click **Run global assignment** — "one click matches all open surplus
  across the city, splitting lots between recipients, never exceeding demand
  or storage."
- Click **Greedy vs Solver** — "same inputs, same hard constraints, two
  engines. On synthetic scenarios the solver averages +446% more rescued kg
  (median +189%); worst case is a tie — it never does worse. When the solver
  proves optimality we say exactly that: optimal for this objective function,
  not maximum possible rescue." All figures are on synthetic demo data.
- Click **Execute optimiser plan** — "committing the plan re-validates every
  constraint at execution time: capacity, demand, expiry, cold chain,
  duplicates. Anything unsafe is skipped with a reason — humans stay in the
  loop."

## 1:30–2:05 — Routing

Open **Routes**, press **Optimise**.
- "Accepted assignments become vehicle routes. Capacity-limited, urgent
  stops first — anything expiring within two hours goes to the front."
- "Optimised versus naive: we saved X kilometres on this run. We're honest
  about distance: it's a straight-line estimate; road distance needs a
  routing service."

## 2:05–2:40 — What-If simulator

Open **What-If**.
- "What if a shelter goes offline? What if a supermarket surplus spike hits?"
  Deactivate the largest recipient, run it.
- "Both baseline and scenario are recomputed live by the real matching engine
  — nothing is hardcoded, the database is never touched. Rescued food drops
  by Y kilograms; that's the resilience answer before the disruption
  actually happens."

## 2:40–3:00 — Impact & assistant, close

Open **Impact** briefly: "kg rescued, meals and CO₂e — all labelled as
estimates with disclosed conversion factors; we never fake provenance."

Open **Assistant**: ask "how much food has been rescued?" — "the assistant
answers only from live data and refuses to invent numbers."

Close: "FoodRescue AI — predict waste before it happens, match it
explainably, route it efficiently, and stress-test the whole system. Built
with FastAPI, scikit-learn and React, fully open-source, zero paid APIs.
Every number you saw came from synthetic demo data with disclosed
assumptions. Thank you."

---

### Recording notes
- 1280×720, dark mode off, seed a fresh DB first (`python seed.py` after
  deleting foodrescue.db) so numbers look clean.
- Pre-accept 2–3 donations before recording the routing segment so the map
  has data.
- Keep cursor movements slow; each page transition ≤2 s.
