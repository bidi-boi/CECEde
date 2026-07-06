# CECEde — Landing Page Build Brief (independent of the Phase 1 engine)

**Where this lives:** inside `client/`'s `app/(marketing)/` route group, per `CECEDE_FRONTEND_FOUNDATION_BRIEF.md` (Next.js App Router — the earlier Vite scaffold is being replaced, see that brief for why). Run the foundation brief first if it hasn't already; this brief assumes the route groups exist. This page has zero dependency on `server/cecede/` being finished; it can ship first, last, or in parallel.

## Goal

Convert a visitor who already has *some* reason to be here (direct link, GitHub referral, early outreach to a lender) into one of: downloading the sample data to see what the tool actually produces, starring/reading the repo, or emailing Bidish directly. This is not a lead-gen funnel with forms and tracking — it's a credibility page for a pre-launch tool.

## Recommended tool split

- **Claude Design** for the visual direction — this is the one piece of this whole project where Design is actually the right call *now* (not deferred like the app UI), because it's static, standalone, and doesn't depend on any backend contract. Budget matters here: Pro-plan Design usage is tight enough that reviewers commonly exhaust a week's allowance in 3-5 prompts. Spend them deliberately — get one solid direction (hero + "how it works" section) before iterating, rather than exploring five different styles.
- **Claude Code** for implementation once the direction is picked — Design has a direct hand-off to Code for exactly this.

## Sections (in order)

1. **Hero** — one line naming the problem, one line naming the fix. Not "AI-powered credit intelligence platform" — closer to "Bureau submissions fail silently. This catches it before the bureau does." Sub-line: who it's for (lenders preparing CIBIL/Experian/Equifax/CRIF submissions), not what it's built with.
2. **The problem** — 2-3 short beats: bad data doesn't error, it silently degrades your DQI; bureaus reject records after the fact, not before; small lenders currently hand-roll fragile scripts for this. Keep it concrete, not abstract ("a wrong byte in a TUDF file corrupts the submission" beats "data quality matters").
3. **How it works** — 3-4 step visual: Excel in → validated against the real UCRF ruleset → graded report (field/segment/record severity, plain language) → bureau-ready file out. This is the same shape as the pitch already agreed on — don't reinvent the framing here, just visualize it.
4. **Try it** — a downloadable sample input file + a pre-generated sample output report, both static assets checked into the repo (`client/public/sample-data/`). **Not a live demo.** Do not wire this button to a real upload endpoint in this phase — that's the actual app, later. Generate the sample report once Phase 1's CLI produces real HTML output, then just serve it as a static file here.
5. **Roadmap** — brief, honest: Phase 1 (consumer engine, in progress), Phase 2 (commercial + full app), Phase 3 (SaaS + consumer knowledge section). Sets expectations that this is early without undermining credibility.
6. **Contact** — a plain `mailto:` link is enough for now; do not build a backend-driven contact form for this traffic volume. Add a form later only if volume justifies it.
7. **Footer** — GitHub link, prominent, not buried.

## Explicit non-goals for this build

- No auth, no database, no real file upload/processing on this page.
- No CMS. Content is hardcoded/static for now.
- No analytics/tracking setup unless separately requested — don't add this silently.

## Resolved: rendering approach

An earlier version of this brief flagged that a plain Vite SPA would be tolerable for this page but not for the consumer content series, and warned against inheriting one answer for both without noticing. That's moot now — the Next.js migration gives both `(marketing)` and `(learn)` static generation by default, so there's one resolved approach instead of two different tradeoffs to track.
