# CECEde

Monorepo: `server/` (Python — UCRF bureau-data validation engine) and `client/` (Next.js — marketing site, consumer content, future app UI).

## Before starting any work
Read the relevant file in `docs/` first. Bureau field codes, catalogue values, and validation rules come from those specs — never invent or infer one from memory. If something needed isn't covered there, stop and ask rather than guessing.

## Environment
`server/`: run `scripts/setup-dev.ps1` before anything else. It creates `.venv` if missing and installs `requirements.txt`. Do not reinstall Python if it's already resolvable on PATH — check with `python --version` first.

## Working discipline
- Never push or open a PR unless explicitly asked. Commit locally, report what changed, stop.
- When following a `docs/` build spec's numbered steps: commit and run the full test suite after each step before starting the next. Don't batch multiple steps into one commit.
- Known-bad data (test fixtures, real sample files) gets treated like any other invalid input — described plainly, rejected by the ordinary generic validator. Don't build named "anomaly" classes or special-cased leniency around a specific dataset's defects; that overstates a one-off as a permanent, designed-for accommodation.
