# CECEde — Frontend Foundation Brief: Next.js Migration

**Run this before the landing page or content-plan briefs.** They both assume the route groups this brief creates already exist.

## Why this exists

`client/` currently holds a plain Vite + React + TS scaffold with Tailwind and ESLint configured, built by Jules without the context that came out of later planning: the frontend needs to serve three audiences with genuinely different rendering needs — a marketing page (low stakes either way), a consumer content series (needs to be found via search, which a client-rendered SPA works against), and eventually an authenticated validator app (rendering approach doesn't matter, it's behind a login). Next.js's App Router serves all three from one framework, with static generation as the default for the first two and no penalty for the third. There is currently no real code in `client/` beyond the default template — this is a foundation swap, not a rewrite of working functionality.

## Scope for this session

**In scope:** replace `client/` with a Next.js (App Router, latest stable, TypeScript) foundation; establish route groups; port forward Tailwind/ESLint conventions; one placeholder page per active route group; working build/dev/test commands.

**Explicitly out of scope:** the actual landing page copy/design (`CECEDE_LANDING_BRIEF.md`, separate session), the actual consumer content articles (`CECEDE_CONSUMER_CONTENT_PLAN.md`, ongoing separate track), any part of the authenticated validator app UI (Phase 3, not started).

## Steps

1. **Verify before deleting.** Confirm `client/`'s current contents are genuinely just the Vite template defaults (per Bidish, they are) — check for anything beyond `create-vite`'s standard output before removing it.
2. **Scaffold Next.js fresh** (App Router, TypeScript, latest stable — use whatever `create-next-app`'s current interactive prompts default to, don't assume a remembered version's flags or config shape). Reconfigure Tailwind and ESLint through Next's own setup rather than hand-porting the old Vite config files; there's no custom theme work in the old scaffold worth preserving — verify that's still true before discarding it.
3. **Route groups:**
   - `app/(marketing)/` — the landing page. Server Components / static generation by default; only reach for `"use client"` where a section is genuinely interactive (e.g. a mobile nav toggle).
   - `app/(learn)/` — the consumer content series. Set up MDX (`@next/mdx` or `next-mdx-remote` — check current Next.js docs for the currently-recommended approach) so articles are authored as markdown files with frontmatter (`title`, `date`, `pillar`), not hand-built JSX per article. Statically generated at build time.
   - `app/(app)/` — reserved for Phase 3. **Do not scaffold this now.** Note the intent in a short comment or README so it's not forgotten, but don't create empty placeholder routes for work that hasn't started.
4. **One page per active group** (`(marketing)` and `(learn)`) — a real page if the corresponding brief's content is ready, a clearly-labeled placeholder if not — sufficient to prove the route groups build and serve correctly end to end.
5. **Testing:** the old `App.test.tsx` / `setupTests.ts` tested the Vite counter-template default — nothing there is worth porting. Set up a minimal test (Vitest or Jest + React Testing Library, whichever Next's current tooling defaults toward) asserting each route group's placeholder page renders.

## Definition of done

`npm run build` succeeds. `npm run dev` serves `(marketing)` and `(learn)`. `(app)` is either absent or a one-line documented placeholder, not a built route. Tests pass.

## Non-hallucination note

Next.js's exact CLI flags, the current MDX integration package, and default testing setup shift across versions. Use what `create-next-app` and the current official Next.js docs specify at the time you actually run this — don't reconstruct a config shape from a remembered older version.
