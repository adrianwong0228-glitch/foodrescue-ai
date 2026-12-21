# Changelog

## v1.4-dev (branch `v1.4-dev`, pending merge approval) — 2026-12-19

**P0 Production verification**
- Live API probe: 8 GET endpoints + create/global/compare/predict mutations all 200
- Local real-Chromium e2e: 10-point regression + 3-flow diagnose all green
  (one stale selector fixed post-v1.3 redesign; backend restarted with
  DEMO_MODE=true for the reset test path)

**P4 Advanced impact analytics**
- New GET /api/impact/analytics: allocated_kg vs delivered_kg (strictly
  separated — accepted ≠ delivered), allocation rate, unallocated surplus,
  unmet weekly demand, recipient coverage %, avg match quality, per-category
  allocated/unallocated breakdown, per-recipient distribution table
- Impact page rewritten: 8 KPI cards, category stacked bar chart, coverage
  table with progress bars; meals/CO2e remain labelled demo assumptions
- 7 new tests (79 total passing)

**P2 Network map**
- New GET /api/map/network: markers (donors with inline open donations +
  urgent counts; recipients with demand/storage) and straight-line route legs
  per accepted assignment, with explicit "not road distance" disclosure
- New Network Map page: Leaflet + OpenStreetMap tiles, size-coded donor
  markers (urgent = red ring), gold recipient markers, dashed route polylines,
  full legend, tile-failure warning, fit-bounds, OSM attribution
- 4 new tests

**P3 Explainable decision intelligence**
- Matching recommendations now include a natural-language summary generated
  purely from computed factors/flags (no invented statistics) and an
  "Other feasible recipients" alternatives panel (rank 2–3 unflagged)

**P5 Positioning**
- Landing copy now addresses food rescue coordinators, NGOs, food banks and
  community redistribution networks

**Tests: 79 pytest passing + e2e suites green. Zero algorithm changes.**

---

## v1.3.1 polish — 2026-12-19

- Seed/demo-reset expiry now relative to seed time (6–72 h mix)
- Fixed double-Z date parse in Surplus expiry column
- Matching gold score rings; landing full-bleed hero; card hover lift
- 68 pytest passing; live screenshots verified

## v1.3 — UI redesign (see git history)
## v1.2 — submission prep (see git history)
## v1.1 — final audit (see git history)
## v1.0 RC / M1–M7 (see git history)

## v1.4.1 hotfix — 2026-12-19

**Numeric input formatting bug (production UX)**
- All five numeric inputs (Surplus quantity/expiry, Matching accept quantity,
  Routing capacity, What-If storage) migrated to a shared NumInput component:
  fields can be fully cleared while typing, leading zeros are stripped live
  ("020" → "20"), decimals are preserved ("12.5"), and blur normalises
  ("12." → "12", empty → min). Backend logic untouched.
- Verified in-browser: clear→"20" shows exactly "20"; "020"→"20"; "12.5"
  kept; blur normalisation correct.
- e2e selectors updated for the new input role; 79 pytest + 10-point UI
  regression + 3-flow POST diagnosis all green; zero console errors.

## v1.4.2 hotfix — 2026-12-19

**AI Assistant chat bubble fix**
- User messages were invisible: the `.card` component class (white background,
  applied later in the class string) overrode `bg-forest text-white` due to
  Tailwind's layer ordering. User bubbles now use explicit styles without the
  `.card` class: forest-green background with white text in light mode; sage
  background with charcoal text in dark mode. AI reply bubbles unchanged.
- Verified in-browser: user bubble computed style rgb(22,61,44) with white
  text; sources line recoloured for contrast.

## v1.4.3 hotfix — 2026-12-19

**AI Assistant response quality**
- Meaningless/unsupported input now returns the concise refusal: "Sorry, I
  couldn't understand your question. Please ask me about food allocation,
  donations, food safety or delivery routes." — no more generic system
  statistics dumps (grounded: false, sources: [])
- Terminology: accepted assignments are described as "allocated" (matching
  the analytics disclosure) instead of "rescued"; delivered remains separate
- Normal answers trimmed: forecast/weight boilerplate removed, sources and
  estimate disclosures preserved
- Tests updated + 2 new (fallback for nonsense input, inventory still works);
  81 pytest passing

## v1.4.4 — 2026-12-19

**Conversational AI Assistant**
- Friendly, concise answers: no API paths, no database table names in the
  main bubble
- Technical provenance (sources, calculation assumptions, allocated-vs-
  delivered breakdown) moved into an expandable "View details" section
- Greeting intent ("hi"/"hello") gets a friendly intro; every data answer
  suggests follow-up question chips for a chat-like flow
- Safety answers adapt tone ("All clear ✅" when nothing is flagged)
- Frontend: follow-up chips replace the static suggestion list per turn;
  DetailsBlock toggle component; premium identity unchanged
- All grounding guarantees retained: live queries only, no invented stats,
  synthetic-data and estimate disclosures in details, fallback refusal for
  unsupported input
- 83 pytest passing (assistant suite adapted + extended)
