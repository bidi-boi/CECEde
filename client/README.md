This is the CECEde frontend, a [Next.js](https://nextjs.org) app (App Router, TypeScript, Tailwind CSS).

## Getting started

```bash
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

## Route groups

- `app/(marketing)/` — the public landing page. Server Components / static generation by default.
- `app/(learn)/` — the consumer content series, authored as MDX files with frontmatter under `content/learn/`. Statically generated at build time via `generateStaticParams`.
- `app/(app)/` — **reserved for Phase 3** (the authenticated validator app). Not started; intentionally not scaffolded. Create it when that work actually begins.

## Testing

```bash
npm run test
```

Vitest + React Testing Library, asserting each active route group's page renders.
