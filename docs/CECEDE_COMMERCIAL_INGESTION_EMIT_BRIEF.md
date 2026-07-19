# Commercial Ingestion + Emit — Build Specs for 2 Parallel Fable Sessions

**Source verified directly, not inferred from the sample alone:** Section 3 segment table and sequencing table, `CIBIL-Uniform-Credit-Reporting-Format-Commercial-Repository.md` (lines 135–143, 287–295). The golden samples you provided are saved at `fixtures/commercial_sample.txt` and `fixtures/consumer_sample.txt`.

**Corrected structural model** (the sample alone would have hidden this — only one CR per BS block in your example):

```
HD  (1 per file)
  BS  (n per file)               — Borrower
    AS  (n per Borrower)         — Address
    RS  (n per Borrower)         — Relationship, Required* (conditional, see RBI Master Directions §16(6))
    CR  (n per Borrower)         — Credit Facility
      GS  (n per Credit Facility)  — Guarantor
      SS  (n per Credit Facility)  — Security
      CD  (n per Credit Facility)  — Dishonour of Cheques
TS  (1 per file)
```

**Design decision, now made** (you asked me to call it): commercial ingestion gets its **own schema**, not a literal reuse of consumer's `columns: {str: ColumnTarget}` + `#n`/`CO<n>` mini-language — that language solves "multiple instances in one flat row," a problem your dynamic/long, multi-sheet choice already designs away. What carries over is the *philosophy*: one YAML per lender, hand-written against a real file, mapping arbitrary headers to canonical targets.

```yaml
header:
  reporting_member_id: NBFC00001
sheets:
  Borrower:
    key: "Borrower Ref"                  # synthetic, ingestion-time only — see open item 1
    columns:
      "Legal Name": BS.03
      "PAN":        BS.09
  Address:
    key: "Borrower Ref"
    columns: {...}
  Relationship:
    key: "Borrower Ref"
    columns: {...}
  Credit Facility:
    key: "Borrower Ref"
    columns:
      "Loan Account No": CR.02           # candidate natural key for the level below — open item 2
      ...
  Guarantor:
    key: "Credit Facility Ref"           # scoped to CR, NOT Borrower Ref — the correction above
    columns: {...}
  Security:
    key: "Credit Facility Ref"
    columns: {...}
  Dishonour:
    key: "Credit Facility Ref"
    columns: {...}
```

**Critical separation of concerns, stated explicitly so neither session re-derives it wrong:** the join keys above (`Borrower Ref`, `Credit Facility Ref`) are CECEde-internal grouping constructs. They do not appear anywhere in emitted TUDF output — the sample proves grouping there is pure sequence/position. Ingestion's job is correct grouping; emit's job is correct ordering. Don't let either session conflate them.

---

## Execution mode — applies to both sessions

Plan → confirm → execute, not step-by-step approval. Read this entire document and the referenced files first (the whole thing applies to you, not just your own session's section — especially the corrected structural model and the open items below). Produce a complete plan — design decisions, file list, test list, and how you're resolving each open item below — and present that plan once for confirmation. Once confirmed, execute the full build in one continuous pass: implementation, tests, and pinned assertions together. Don't stop for approval on each file or function along the way. The only reason to interrupt outside that one confirmation point is hitting something that genuinely can't be resolved without a real answer — not a preference call you're capable of pinning yourself.

## Open items — neither session should resolve these by inference

1. **Does BS have a natural business key**, or must `Borrower Ref` stay fully synthetic? Not yet checked — Session 1 must read the full BS field list (`CIBIL-...-Commercial-Repository.md` §7.2, "Borrower Segment") before finalizing. If BS carries something like a member-assigned internal reference number, prefer it over a synthetic key.
2. **Is CR's "Loan Account No" (or equivalent) guaranteed unique within a file**, suitable as `Credit Facility Ref`? Likely yes, but confirm against §7.5 (Credit Facility Segment) rather than assume from the sample's two examples. If it's not enforced-unique, ingestion needs its own duplicate-detection, flagged as a validation issue rather than silently misattributing GS/SS/CD rows to the wrong facility.
3. **RS's "Required\*"** — the asterisk in the segment table ties to the Master Directions' conditional (mandatory only for accounts opened on/after 1 July 2018). Session 1's validation needs this exact date-gate, not a blanket "RS always required."
4. **CD (Dishonour) has zero coverage in the sample.** Both sessions must build and test this path from the spec text alone — don't skip it for being unexercised, and don't let its absence from the sample read as "optional to implement."

---

## Session 1 — Commercial Excel Ingestion

**Scope:** multi-sheet workbook → grouped, canonical-tagged records ready for `assemble`-equivalent validation. Mirrors consumer's *philosophy* (per-lender YAML, `polars` only, no pandas), not its literal schema (see correction above).

**Reference material to read first:** `consumer/ingest.py` in full (the pattern to adapt, not copy), `commercial/segments.py`, `commercial/pipeline.py` (existing decode-only pipeline this needs to feed into), the YAML sketch above, open items 1–3.

**Deliverable:** `commercial/ingest.py` — `MappingConfig` (sheet-keyed, per the sketch above), a parser/validator for it, and a function that reads a workbook + config into grouped canonical records at the right nesting (Borrower → [Address*, Relationship*, CreditFacility → [Guarantor*, Security*, Dishonour*]]).

**Test with:** `fixtures/commercial_sample.txt`, but note — that's TUDF output, not an ingestion input. Build the reverse fixture: hand-construct a small multi-sheet workbook whose ingested-and-then-emitted output should reproduce (at least in content, not necessarily formatting) the two borrower blocks in that sample. This makes the fixture do double duty across both sessions.

**Convention:** `polars` only, no `pandas` anywhere — matching consumer's `ingest.py` and the rest of the codebase.

---

## Session 2 — Commercial Emit + CLI

**Scope:** grouped canonical records → correctly-sequenced TUDF text, plus CLI wiring. **Does not depend on Session 1 landing first** — bootstrap test records by decoding the golden sample instead:

```python
# core/delimited_codec.py's decode already exists and works — use it to generate
# test input for the emit path without waiting on Session 1's ingestion module.
records = decode_file(open("fixtures/commercial_sample.txt").read())
output = encode_file(records)
assert output == original_sample_content  # round-trip, byte for byte
```

This is the concrete mechanism that makes the two sessions genuinely parallel rather than sequential-in-disguise — Session 2 has a real, working source of test data from turn one.

**Reference material to read first:** `core/delimited_codec.py`, `commercial/sequencing.py` (existing RS/CR state machine — extend, don't replace, for GS/SS/CD using the corrected table above), `consumer/cli.py`'s existing `consumer validate`/`consumer emit` subcommands (mirror the argparse structure for a new `commercial` subparser).

**Re-verify before starting, don't assume it still holds:** as of the last check, `encode_segment`/`encode_file` were called only by the codec's own golden tests, never by any commercial application code. Confirm with `grep -rn "encode_segment\|encode_file" server/cecede/ --include="*.py" | grep -v /tests/`. If that's changed since, treat it as new information to work from, not a contradiction of this spec.

**Deliverable:** wire `encode_segment`/`encode_file` into a real commercial emit path, extend `sequencing.py`'s state machine for GS/SS/CD nesting, add `commercial validate`/`commercial emit` to `cli.py`.

**Explicitly deferred, don't block on it:** DQI-tagging of emitted output. Commercial DQI scorer isn't implemented yet — emit should work and be tested independently of it, with DQI integration as a follow-on once that scorer lands.

---

## Standing expectations, both sessions

- Pin every judgment call with an assertion, not just a comment — matching every other spec produced for this project.
- Flag genuine ambiguity back rather than resolving it silently. The open items above are the ones already known; if a fifth one turns up, add it, don't infer past it.
- Don't invent scope beyond what's specified here. If something looks missing, say so.

## Worktree mechanics for actual parallelism

Both sessions touch the `commercial` track, so running them in the same worktree at the same time will collide. For genuine parallel execution: Session 1 in `cecede-commercial` (existing worktree, on a fresh branch off `main`), Session 2 in a new second worktree on its own fresh branch — e.g. `git worktree add ../cecede-commercial-emit -b commercial-emit main`. Merge both back once done. If you'd rather run them sequentially in one worktree instead of standing up a second one, that's a real option too — just not "parallel" in the sense of running at the same time.
