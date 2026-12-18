# Release Candidate v1.0 — Test Report (2026-12-18)

## Scope

v0.9 Reliability & Optimisation: P0 frontend POST verification, P1 HiGHS
optimisation upgrade, P2 demo readiness. No new features beyond the approved
comparison panel, demo reset, and status feedback.

## P0 — POST button issue: resolved with evidence

**Method:** instrumented Playwright run against a real headless Chromium,
logging console output, every network request/response, and database state
before/after each action (`e2e/p0-diagnose.mjs`).

**Result:** all three previously-failing flows PASS end-to-end:

| Flow | Click fires | POST sent | API response | DB change | UI feedback |
|---|---|---|---|---|---|
| Surplus create | ✅ | ✅ POST /donations | 201 | donations 16→17 | form cleared |
| Matching accept | ✅ | ✅ POST /matching/accept | 200 | assignments 1→2 | msg shown |
| What-If simulate | ✅ | ✅ POST /whatif/simulate | 200 | DB untouched (by design) | result panel |

Zero console errors in all runs. **Conclusion (evidence-based, not assumed):**
the application was never broken; the earlier failures were an
in-app-browser automation environment quirk with React 19 synthetic events.
The earlier report's suspicion was wrong to leave unverified — this run
verifies it with request/response/DB/page-level proof.

Improvements shipped anyway: network-level failures now surface an explicit
error message in the UI ("Network error reaching the API…"), and all POST
buttons show busy/success/error states.

## P1 — Greedy vs HiGHS LP solver

New `ml/optimizer.py`: `scipy.optimize.linprog(method="highs")` maximising
`kg + 0.6·quality + 0.4·urgency − 0.02·distance` per kg shipped, subject to
donation quantity, recipient storage, daily demand, and hard safety
eligibility. Greedy engine retained as baseline/fallback.

**Live comparison on identical seeded data (262.8 kg open surplus):**

| Engine | Rescued | Avg score | Unmatched | Time |
|---|---|---|---|---|
| Greedy (score-ordered lots) | 37.5 kg | 62.5 | 225.3 kg | 1.2 ms |
| **HiGHS LP** | **94.2 kg** | **83.8** | 168.6 kg | **14.2 ms** |

The solver rescues **+151 % more food** at higher match quality, and its
status is `optimal` — the UI only displays "proven global optimal" when the
solver returns that status; otherwise it never claims optimality.
Exposed at `POST /api/optimisation/compare` and a Matching-page panel.

## P2 — Demo readiness

- **Demo reset:** sidebar button → `POST /api/demo/reset`; verified it clears
  assignments and user records (DB check in e2e).
- **Donor identity:** POST /donations accepts explicit `donor_id`; Surplus
  form has a donor dropdown (demo fallback documented in code).
- **Status feedback:** Success/Error/Loading on create, delete, accept,
  simulate, reset, compare.
- **Layout:** 390×844 mobile viewport shows no horizontal overflow on
  Dashboard; desktop 1280×720 verified across all pages.
- **Factors:** 0.45 kg/meal (food-bank convention, Feeding America ~0.54 kg
  referenced in code comments); 2.5 kg CO₂e/kg food (published LCA
  order-of-magnitude range, explicitly *not* attributed to EPA/WRAP —
  enforced by automated tests).

## Test totals

- Backend pytest: **59 passing** (52 prior + 7 optimizer), including
  safety-block, capacity, demand, immutability and no-hallucination cases.
- Playwright e2e: **8/8 passing** (`e2e/v09-regression.mjs`):
  donor select, create+success msg, compare panel (proven-optimal badge),
  demo reset (UI + DB), mobile layout, dark mode, zero console errors.
- P0 diagnostic: 3/3 flows pass (`e2e/p0-diagnose.mjs`).

## Known limitations

1. Distance is haversine straight-line (labelled); road distance needs a
   routing service (OSRM) — future work.
2. Matching-page "Accept 1.0 kg" accepts a fixed 1 kg lot; a quantity picker
   would be nicer but was deferred to avoid scope creep in v0.9.
3. The MILP is an LP (continuous kg), not integer lots — quantities can be
   fractional, which is realistic for bulk food but not "items".
4. Single-vehicle demo fleet default (capacity configurable per request).
5. No authentication; donor identity is a dropdown in demo mode.
6. e2e runs against dev servers on fixed ports 5180/8000.

## How to run the tests

```bash
cd backend && python -m pytest tests/ -q        # 59 unit/integration tests
cd e2e && node p0-diagnose.mjs                  # POST-flow verification
cd e2e && node v09-regression.mjs               # 8-point regression
```


---

# v1.1 Final Audit Addendum (2026-12-18)

1. **Quantity acceptance & plan execution**: Accept now takes any kg amount
   (with Max shortcut); `POST /api/plan/execute` commits a full optimiser plan
   with execution-time re-validation (capacity, demand, stock, cold chain,
   expiry, duplicate protection). 9 new tests (68 total).
2. **Fairness benchmark** (`tests/benchmark_fairness.py`): 32 synthetic
   scenarios, identical deep-copied inputs, identical post-hoc metrics,
   independent timing. Solver proven optimal 32/32; mean kg improvement
   +446 % (median +189 %, synthetic data); worst case 0 % (tie); greedy
   wins-or-ties 7/32; avg score delta +5.8. No cherry-picking — seed fixed at
   123, scenario shapes randomised.
3. **Wording audit**: "proven optimal" everywhere now refers to the objective
   function optimum, never "maximum possible food rescue". UI badge text:
   "objective proven optimal" with explanatory tooltip. The +151 % single-run
   figure in the v1.0 report is superseded by the 32-scenario benchmark and
   explicitly labelled synthetic.
4. **Synthetic labelling**: README banner strengthened; Impact page disclosure
   now covers improvement percentages; compare panel caption states synthetic
   data; assistant and demo script close on synthetic framing.
5. **Factors**: meals & CO2e reclassified as "DEMO ASSUMPTION" in code, API
   (/api/impact/factors) and UI. No agency attribution claimed.
6. **Demo reset gating**: 403 unless `DEMO_MODE=true` (tested).
7. **Regression**: 68 backend pytest + 10-point Playwright e2e all passing,
   zero console errors; production `npm run build` clean (805 KB dist).


---

# v1.1 Final Audit — Benchmark Statistics Correction (2026-12-18)

Your audit request surfaced a real fairness bug. The greedy baseline had been
allocating **one 0.5 kg lot per donation-recipient pair** (single pass over
pairs), while the LP solver allocates continuously — artificially handicapping
the baseline and inflating the solver advantage to "+446 %".

**Fix:** greedy now allocates lots across repeated sweeps until no constraint
allows more (ml/matching.py). All 68 tests still pass.

**Honest 32-scenario results after the fix (seed 123, synthetic data):**
- aggregate: greedy 838.3 kg vs solver 848.2 kg → **+1.2 % total kg**
- solver better in 11/32 scenarios, ties 21/32, greedy wins 0/32
- mean per-scenario improvement +1.1 %, median 0 %, best +10.3 %
- match-quality delta +5.8 score points (solver's main advantage is picking
  equal-volume plans with better quality/urgency, not raw volume)
- solver proven optimal 32/32

**Retracted:** "+446 % mean / +151 %" from earlier reports were artefacts of
the unfair baseline. All Devpost/README material uses only the post-fix,
honest numbers labelled as synthetic-data results.
