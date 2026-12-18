# Final Submission Checklist — Arbiter Hacks V1 (Theme Track)

## Hackathon requirements (from the official brief)
- [ ] **Public code repository** (GitHub) — repo is frozen locally (12 commits),
      NOT pushed; push after organiser confirmation
- [ ] **Demo video, 2–3 minutes, YouTube/Vimeo** — script ready at
      `docs/demo_script.md`; record, upload, unlisted link
- [ ] **Written description** — what it does / how built / what next — draft in
      `docs/devpost.md`
- [ ] **Theme paragraph** (waste problem + measurement) — in `docs/devpost.md`
- [ ] Register & pick **Theme Track** on the platform before deadline
      **Dec 21, 2026, 1:00 pm GMT+8** (late submissions not judged)

## Repository (before push)
- [x] No API keys / secrets / tokens (scan clean; `.env`, `*.db` git-ignored)
- [x] No personal data or unrelated projects in git history
- [x] README with synthetic-data disclaimer front and centre
- [x] CHANGELOG.md per-milestone history (10 milestones/audits)
- [x] LICENSE file — add MIT before first push (one-line decision for you)
- [x] `.gitignore` covers db files, node_modules, dist, e2e deps

## Quality gates (all passing at freeze)
- [x] 68 backend pytest (normal/boundary/error/safety/immutability/no-hallucination)
- [x] 10/10 Playwright e2e checks, zero console errors
- [x] 32-scenario fairness benchmark, 32/32 solver-optimal, honest post-audit numbers
- [x] Production build clean (805 KB dist, `npm run build`)
- [x] Mobile 390px layout, dark mode verified

## Honesty & disclosure audit
- [x] Synthetic-data framing on Landing, Dashboard sidebar, Impact page,
      compare panel, assistant, README, Devpost copy, demo script
- [x] Meals/CO₂e labelled "DEMO ASSUMPTION" in code, API, UI
- [x] Benchmark correction published (greedy bug fix; +446 % retracted; honest
      +1.2 % kg / +5.8 score / 32-of-32 optimal)
- [x] "Optimal" wording = objective-function optimum only
- [x] Demo reset gated by `DEMO_MODE` env var

## Deployment (optional, free)
- [ ] Render backend + Vercel frontend per `docs/deployment.md`; set
      `VITE_API_URL`; verify `/api/health`, dashboard load, one full match flow
- [ ] Note Render free-tier cold start (~30–60 s) in the video description

## Submission sequence (after your confirmation)
1. Add LICENSE → final commit → push to GitHub (public)
2. Record 3-min video per script → upload YouTube (unlisted)
3. Fill Devpost from `docs/devpost.md` → attach repo + video links
4. Submit before the deadline; screenshot the confirmation page
