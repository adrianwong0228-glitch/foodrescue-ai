# Changelog

## Milestone 1 — 2026-12-18

**Database, seed data, donation & recipient management APIs, tests**

- SQLAlchemy models: Organization, Donation, RecipientNeed, Assignment, ImpactLog, SurplusHistory
- Synthetic seed generator (fictional city "Fairview"): 7 donors, 5 recipients,
  open donations, recipient needs, 12 weeks of surplus history per donor/category
- REST APIs: list/create/delete donations, list/create recipients, register needs,
  list organisations; input validation via Pydantic; 409 protection on deleting
  donations with accepted assignments
- Impact conversion helpers (meals / CO₂e) with documented estimate factors
- 11 pytest cases covering normal, boundary (quantity 0/2000/2000.1, negative expiry)
  and error (invalid category, missing recipient) paths — all passing

**Known issues / notes**
- Demo donor for POST /donations is fixed (first donor) until authentication exists
- Storage-capacity enforcement is implemented at matching time (M2), not at API level

## Milestone 2 — 2026-12-18

**Intelligent matching engine**

- Weighted scoring model (quantity 25% / category 20% / distance 20% / shelf
  life 20% / capacity 15%) with full score breakdown, textual reasons and
  constraints per recommendation, and explicit unmatched reasons
- Global assignment across all open donations: splittable 0.5 kg lots,
  greedy score-ordered allocation with hard constraint checks (recipient free
  storage, daily demand, donation remainder), ties broken by distance
- Food safety as hard constraint: cold-chain mismatch blocks auto-accept (409
  safety_review_required); shelf life < 2 h requires manual review via /review
  endpoint; expired donations excluded
- Endpoints: GET recommend/{id}, POST accept, POST review, POST global,
  GET assignments; duplicate-assignment prevention on global rerun
- 12 new tests (total 23 passing): ranking order, accept flow, partial/full
  status transitions, capacity/demand rejection, cold-chain block, short
  shelf-life block, flagged review flow, no-suitable-recipient cases

## Milestone 3 — 2026-12-18

**Impact analytics API**

- /api/impact/summary: rescued kg, meal & CO2e estimates, completion rate,
  match efficiency, recommended-vs-accepted distinction, synthetic-data disclaimer
- /api/impact/factors: conversion factors with sources and caveats exposed for
  UI disclosure; no false agency attribution (EPA/WRAP claims explicitly absent)
- /api/impact/trends and /api/impact/by_category for charts
- 5 new tests (total 28 passing), including empty-state and
  recommended-not-counted-as-rescued checks

## Milestone 4 — 2026-12-18

**Food surplus prediction**

- Chronological 75/25 train/test split (no shuffling — no temporal leakage)
- Baseline (training mean) vs GradientBoostingRegressor comparison
- Real metrics on seeded data: baseline MAE 8.87 kg (R2 -0.01),
  GB MAE 1.83 kg / RMSE 2.63 / R2 0.945 — reported as computed
- 4-week per-donor/category forecast + weekly history series for charts
- Actionable recommendations generated from actual model output
- Graceful not-enough-data path; 3 new tests (total 31 passing)

## Milestone 5 — 2026-12-18

**Route optimisation**

- Vehicle routing over accepted assignments: nearest-neighbour + 2-opt
  improvement, before/after distance comparison (never worsens; guaranteed by
  monotonic acceptance in 2-opt)
- Hard vehicle capacity — jobs packed first-fit into multiple vehicles with
  feasibility flag per route
- Urgency rule: stops expiring within 2 h forced to route front
- Distance clearly labelled as haversine straight-line ESTIMATE, road distance
  noted as future work; estimated duration via 30 km/h urban average + 10 min/stop
- POST /api/routing/optimize with configurable capacity; 6 new tests
  (total 37 passing): empty state, capacity splitting, urgency-first,
  2-opt monotonicity, invalid input

## Milestone 6 — 2026-12-18

**What-If simulator**

- POST /api/whatif/simulate with four scenario levers: deactivate a recipient,
  multiply surplus, multiply demand, reduce storage capacity
- Both baseline AND simulated results are recomputed live with the real
  matching engine on in-memory copies — nothing hardcoded, database untouched
- Returns baseline vs simulated allocations, avg score, rescued kg delta
  (absolute and %) plus explicit methodology note
- No-op scenario and unknown recipient rejected with 422/404
- 8 new tests (total 45 passing), including database-immutability check

## Milestone 7 — 2026-12-18

**Retrieval-based AI assistant**

- POST /api/assistant/ask: intent detection over six areas (impact, waste,
  matching, safety, routing, inventory) with live database retrieval
- Every number in an answer is queried from the DB at ask-time; answers cite
  their sources; unknown questions explicitly refuse rather than invent
- Explains specific match decisions (score, reasons, weights) by donation id
- No external LLM calls — fully offline and deterministic
- 7 new tests (total 52 passing), including live-number-match and
  no-hallucinated-agency-claims checks

## Milestone 8 — 2026-12-18

**Frontend, docs, demo materials**

- React 19 + TypeScript + Tailwind v4 SPA: Landing, Dashboard, Surplus,
  Recipients, Predictions, Matching, Routing, What-If, Impact, Assistant
  (10 pages), light/dark mode, loading/empty/error states throughout
- Matching UI: ranked recommendations with factor bars, reasons, constraints,
  safety flags; accept + manual-review buttons wired to API
- Predictions UI: baseline-vs-GB metric cards, history/forecast area chart,
  per-donor forecast table, model-generated recommendations
- Routing UI: capacity input, per-vehicle stop list, naive-vs-optimised KPIs,
  straight-line estimate disclosure
- What-If UI: four scenario levers, baseline/simulated KPI comparison,
  allocation tables; explicit "recomputed live" note
- Assistant UI: chat with source citations; only-grounded-answers disclaimer
- Docs: architecture.md, algorithms.md, 3-minute demo script
- 52 backend tests passing at commit time

**Known issues**
- GUI browser-automation session could not exercise POST-button flows
  (Surplus create / Matching accept / What-If simulate): clicks register no
  network request and show no error, while GET buttons and the Assistant POST
  work in the same environment. Backend POST endpoints are verified working
  via curl/pytest. Suspected in-app-browser automation quirk vs React 19
  synthetic events; needs a manual human-browser pass before recording the
  demo video.

## v1.0 Release Candidate — 2026-12-18

**P0 — POST verification (resolved)**
- Instrumented Playwright run on real Chromium: Surplus create / Matching
  accept / What-If simulate all pass with request, response, DB and UI-level
  evidence; zero console errors. Earlier failures confirmed as an
  in-app-browser automation environment quirk, not an application bug.
- Network failures now surface explicit UI errors; POST buttons have
  busy/success/error states.

**P1 — Global optimisation**
- ml/optimizer.py: HiGHS LP (scipy linprog) maximising kg + quality +
  urgency − distance under quantity/storage/demand/safety constraints;
  greedy retained as baseline and fallback.
- POST /api/optimisation/compare runs both engines on identical data.
  Live result: greedy 37.5 kg (score 62.5) vs HiGHS 94.2 kg (score 83.8,
  proven optimal) — +151% rescued food, 14.2 ms solve time.
- UI: Matching page comparison panel; "proven global optimal" badge shown
  only when solver status is optimal.

**P2 — Demo readiness**
- POST /api/demo/reset + sidebar Demo reset button (state feedback included)
- Explicit donor_id on POST /donations + donor dropdown in Surplus form
- Mobile (390px) layout verified, no horizontal overflow; dark mode verified
- docs/test_report_v1.md: full evidence report

**Tests:** 59 backend pytest + 8/8 Playwright e2e, all passing.

## v1.1 Final Release — 2026-12-18

- Accept any kg amount (input + Max shortcut); POST /api/plan/execute commits
  a whole optimiser plan with execution-time re-validation and duplicate
  protection (9 new tests)
- 32-scenario fairness benchmark (identical inputs, same post-hoc metrics):
  solver proven optimal 32/32; mean kg improvement +446% (median +189%),
  worst case 0% tie; greedy never worse — all figures synthetic-data results
- Wording audit: "objective proven optimal" everywhere; never claims maximum
  possible rescue; single-run +151% figure superseded and labelled synthetic
- Meals & CO2e factors reclassified as DEMO ASSUMPTION in code, API and UI
- /api/demo/reset gated by DEMO_MODE env (403 otherwise, tested)
- Synthetic-data labelling strengthened across README, UI, docs, demo script
- Regression: 68 pytest + 10/10 Playwright e2e + clean production build

## v1.2 Submission Prep — 2026-12-18

**Benchmark statistics audit (requested) — found & fixed a fairness bug**
- Greedy baseline had allocated only ONE 0.5 kg lot per donation-recipient
  pair (single pass), artificially handicapping it; fixed to multi-pass
  allocation until constraints block. All 68 tests still pass.
- Honest 32-scenario results: aggregate 838.3 → 848.2 kg (+1.2%), solver
  better in 11/32, ties 21/32, greedy wins 0/32, score delta +5.8,
  32/32 proven optimal. "+446%/+151%" RETRACTED as artefacts of the unfair
  baseline; all docs/UI/Devpost copy use only post-fix numbers.
- Zero-baseline convention audited: no zero-greedy scenarios in the seed set;
  +100% cap documented; aggregate-kg statistic added as the robust primary.

**Submission package**
- README rewritten (disclaimer, benchmark table, limitations, honest audit note)
- docs/deployment.md (Render + Vercel free tier, VITE_API_URL support added)
- docs/devpost.md (full English submission copy, all sections)
- docs/demo_script.md rewritten around honest numbers + plan execution
- docs/SUBMISSION_CHECKLIST.md (final gates before push/submit)
- Sensitive-data scan clean; API base URL made deployment-configurable

## v1.3 UI/UX Redesign — 2026-12-19 (final freeze)

**Brand system** (frontend only — zero backend/algorithm changes)
- Palette: Forest Green #163D2C / Sage #A3C585 / Warm Cream #F7F4EC /
  Warm Gold #E0AA60 / Charcoal #202522; dark mode on Forest-deep #0E261B
- Typography: Fraunces (display) + Plus Jakarta Sans (UI), self-hosted woff2
- Photography: 8 Unsplash images (bakery/produce/dairy/prepared/frozen/
  packaged + 2 hero), self-hosted in frontend/public/img with license record
- Navigation: Lucide icons replace all emojis; Forest sidebar; landing page
  uses a standalone top nav (sidebar only after entering the app)
- Flagship Matching page: category thumbnails, Fraunces 4xl match scores,
  gold factor bars for the top recommendation
- Skeleton loaders, page fade transitions, hover states; no gradients, no
  extra cards, no decorative text

**Verification**
- 68 pytest passing (backend untouched)
- Live visual checks on https://foodrescue-ai-sigma.vercel.app: Landing
  (desktop+mobile), Matching recommendations panel, Dashboard (light+dark),
  Impact — all confirmed via browser screenshots
- Known automation limitation unchanged: POST buttons unverifiable in the
  automation browser; verified previously in real-Chromium e2e (10/10)

## v1.3.1 Polish — 2026-12-19

- Seed/demo-reset expiry now generated relative to seed time (6–72 h mix,
  realistic fresh/urgent balance); real expiry logic in engines untouched
- Fixed double-Z date parse in Surplus expiry column (backend returns ISO-Z;
  "expired" was displayed for all rows)
- Matching: gold score rings (SVG) with animated fill replace plain numbers
- Landing: full-bleed hero, gold step lines, image zoom; card hover lift and
  table row hover across the app
- 68 pytest passing; live screenshots verified on Vercel
