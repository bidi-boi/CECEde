# CECEde — Phase 1 Build Brief: Consumer UCRF/TUDF Validation & Serialization Engine

**Status:** Ground-truth spec for an AI coding agent. Do not substitute training-data knowledge of "Metro2" or US credit bureau formats — this is a distinct Indian standard (UCRF), jointly published by Experian/TransUnion CIBIL/CRIF/Equifax, version 3.73 (April 7, 2025). Every rule below is transcribed from that source document. If something you need is not covered here, **stop and ask** rather than inventing bureau logic — silent invention is the primary failure mode this brief exists to prevent.

## 0. Scope for this build session

**In scope:** Consumer UCRF validation engine + TLV serializer, Polars-based Excel ingestion, severity-graded validation report, CLI harness. No web framework, no auth, no persistence, no commercial format.

**Explicitly out of scope (later phases):** Commercial/business lending format (spec not yet sourced — separate document, `Uniform Credit Reporting Format – Commercial Repository`, exists at the same publisher but has not yet been transcribed into a build brief), the actual validator upload/report web app, multi-tenant SaaS concerns, bureau-specific transmission quirks (encryption, portal auth) beyond what's noted below.

**Note on sequencing:** a lightweight marketing/landing page (in `client/`) is now planned to ship *alongside* this engine, not deferred to Phase 3 — see the separate `CECEDE_LANDING_BRIEF.md`. It is deliberately a different, independent piece of work: it doesn't depend on this engine's output format being finalized, and this engine doesn't depend on it. Don't let one block the other, and don't let an agent building one wander into "helpfully" touching the other's files.

**Definition of done for Phase 1:** A Python package that (a) ingests an Excel file of consumer loan records via a column-mapping config, (b) validates every record against every rule below with correct field/segment/record severity classification, (c) produces a DQI-style batch quality summary, (d) serializes valid records into a byte-exact TUDF file, and (e) has a passing test suite that includes at minimum the golden fixtures specified in Section 8.

---

## 1. Architecture directive

- Python 3.11+, **Polars** for all tabular work — no pandas.
- Suggested `src` layout — package name is `cecede` (lowercase, PEP8), and it lives at **`server/cecede/`** in the `bidi-boi/CECEde` repo (which already has a `server/main.py` + `server/requirements.txt` scaffold) so the future FastAPI app in `server/main.py` can `import cecede.consumer` directly once Phase 3 wires up the API — the CLI runs standalone from inside `server/` in the meantime, no FastAPI dependency required yet:
```
server/
  cecede/
    core/                         # format-agnostic — will be reused by the commercial module in Phase 2
    tlv_codec.py                 # generic TLV byte encoder/decoder: tag+length+value framing, fixed-segment
                                  # positional framing, left-space/right-zero padding — takes a schema, knows
                                  # nothing about "consumer" or "TL segments" specifically
    severity.py                  # FIELD / SEGMENT / RECORD enum + classification — generic pattern
    dqi.py                       # DQIScorer protocol/ABC only — no scoring logic lives here
  reference_data/
    shared/
        state_codes.csv          # Appendix B — India-wide fact, not consumer-specific
        pincode_ranges.csv       # Appendix C — same
        allowed_chars.csv        # Appendix A — same
      consumer/
        account_types.csv        # Appendix D — consumer-specific; commercial will likely have its own
                                  # facility-type table once that spec is sourced
    consumer/
      segments.py                # dataclasses/Pydantic models, one per UCRF consumer segment
      validators.py              # pure functions: field-level
      cross_field.py             # the date constraint graph (Section 6) — build as DATA, not nested if/else
      explode.py                 # joint/guarantor/authorised-user record generation (Section 7)
      dqi.py                     # ConsumerDQIScorer(core.dqi.DQIScorer) — Section 9's heuristic lives HERE,
                                  # not in core, so a future CommercialDQIScorer doesn't inherit consumer rules
      ingest.py                  # Excel → normalized row model, via column-mapping config (Section 10)
    cli.py                       # `python -m cecede consumer validate ...` / `... consumer emit ...`
    tests/
      test_tlv_codec_golden.py   # write this file FIRST — exercises core/tlv_codec.py directly, format-agnostic
      test_consumer_field_validators.py
      test_consumer_cross_field_dates.py
      test_consumer_explode.py
      test_consumer_ingest.py
  main.py                        # existing FastAPI placeholder — leave untouched in Phase 1, wired up in Phase 3
  requirements.txt                # add polars, pydantic (or dataclasses only) here — check what's already pinned
                                   # before adding; paste this file's current contents if it's not just the
                                   # FastAPI-tutorial default (fastapi, uvicorn) — changes what Session 1 must add
```

### 1.1 Forward-compatibility with Commercial (Phase 2) — read before naming anything

The rule *content* in this brief is consumer-only and complete — nothing here guesses at commercial rules. But the layout above already anticipates a second format landing in this same repo once the Commercial Repository spec is sourced. These changes cost nothing today and are expensive to retrofit later:

- Section 4's byte-framing rules (tag+length+value, fixed-segment positional framing, padding, whole-number amounts) are almost certainly shared across both UCRF formats — same four-bureau consortium, same transport convention. Build `core/tlv_codec.py` as a schema-driven codec that knows nothing about "PN" or "TL," rather than hand-writing padding logic inline inside consumer-specific code.
- State codes and PIN-validation ranges (Appendix B/C) are facts about India, not about consumer lending — they belong in `reference_data/shared/`.
- The Account Type table (Appendix D) is very likely consumer-specific — commercial facilities probably have their own type table. Keep these siblings, don't merge speculatively.
- **Do not** design a unified "Party" or "Borrower" abstraction spanning both an individual and a commercial entity before the commercial spec is actually in hand. A commercial borrower's identifiers (likely CIN/GSTIN/Udyam, not PAN/UID/Passport) and roles (promoter/director/guarantor of an entity vs individual/joint/guarantor of a person) are probably different enough that guessing the shared shape now produces an abstraction both formats fight against, not one that saves work. Let real unification happen once both rule sets exist side by side, if it turns out to be justified at all.
- DQI is per-format behind a shared interface (`ConsumerDQIScorer` now, a future `CommercialDQIScorer` later) — business credit-risk signals (turnover, GSTIN validity, promoter concentration) don't map onto Section 9's rubric, so don't try to make it "generic enough" for both. It isn't.

If you (the coding agent) want to unify something not listed above in the name of DRY, stop and flag it instead — premature sharing between formats is a more expensive mistake to unwind than some duplication.
- **Build order — do not skip ahead. Each step needs a passing test suite before the next begins:**
  1. Reference data loaders (Section 11 appendices → CSV, loaded once, never hardcoded inline)
  2. Segment/field schema models (Section 3)
  3. Field-level validators (Section 3, "Rule" column) — pure functions returning a structured result, not exceptions
  4. Cross-field date validators (Section 6) — implement as a rule table iterated over, not hand-written per-field logic, since the same constraint pattern ("≥16 years after DOB") recurs across four different TL fields
  5. Record assembler + severity classification (Section 5)
  6. Joint/guarantor/authorised-user explosion (Section 7)
  7. TLV byte serializer, verified against Section 8 golden fixtures
  8. DQI heuristic scorer (Section 9)
  9. Excel ingestion + column mapping (Section 10)
  10. CLI: `python -m ucrf_consumer validate input.xlsx --report report.html` and `python -m ucrf_consumer emit input.xlsx --out submission.txt`

---

## 2. File envelope

- Exactly ONE Header (`TUDF`) at the absolute start of the file, exactly ONE Trailer (`TRLR`) at the absolute end. Multi-medium submissions need one Header+Trailer pair per medium.
- A **record** = the segment set (PN, ID, PT, EC, PA, TL, TH, ES) for one borrower-account-role.
- Segments within a record MUST serialize in this exact order: **PN → ID → PT → EC → PA → TL → TH → ES**. Field tags within a segment must appear in the table order given below.
- Input filename convention (for the `emit` output): `<REPORTING MEMBER ID>-<DDMMYYYY>-<HHMMSS>.txt` (or `.gpg` if encrypted — encryption itself is out of scope for Phase 1, just support the naming convention).

---

## 3. Segment & field reference (verbatim from spec)

Legend: **Type** = character type (A=alphabetic, N=numeric, D=decimal, A/N=alphanumeric, A/N\*=alphanumeric+space, P=printable ASCII[32-126]/space/–/~). **Len** = F(ixed) or V(ariable), followed by max/fixed byte length. **FieldType** = Required / WhenAvailable / SeeComments (see comments column for the actual condition). **Failure** = the bureau's own severity outcome — this is your ground truth for the FIELD/SEGMENT/RECORD severity classification, don't reinvent it.

### 3.1 Header Segment (TUDF) — Fixed, 146 bytes, exactly 1 per file, ALL fields required or entire file is rejected

| Pos | Field | Type/Len | Rule | Failure |
|---|---|---|---|---|
| 1 | Segment Tag | A, F4 | Must = `TUDF` | reject file |
| 5 | Version | N, F2 | Must = `12` | reject file |
| 7 | Reporting Member/Processor User ID | P, F30 | Assigned by bureau | reject file |
| 37 | Reporting Member/Processor Short Name | A/N\*, F16 | Space-padded | reject file |
| 53 | Cycle Identification | A/N, F2 | Optional batching tag, space-padded if unused | — |
| 55 | Date Reported and Certified | N, F8 | DDMMYYYY; date the *data* is as-of, not extraction/creation date; latest possible = yesterday; becomes default for TL Tag 11 if that's absent | reject file |
| 63 | Reporting Password | P, F30 | Blank-padded if <30 chars | reject file |
| 93 | Authentication Method | A, F1 | `L`=Legacy, `A`=Advanced; invalid value silently resets to `L` | (auto-corrected) |
| 94 | Future Use | P, F5 | Zero-filled, reserved | — |
| 99 | Member Data | P, F48 | Free text, member's own use, space-padded, unprintable chars → spaces | — |

Total: 146 bytes exactly.

### 3.2 Name Segment (PN) — Variable, max 174 bytes, required, exactly 1/record. Tag 06 reserved (skipped intentionally).

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| PN | Segment Tag | A/N, F3 | Required | Must = `N01` | — |
| 01 | Consumer Name Field1 | P, V26 | Required | Full name across Field1–5; must contain ≥1 word that is not just an initial; no numerals; commercial names not allowed; disallowed chars per Appendix A → reject; do not split a word across two fields; single-word name requires father/mother/husband's name via S/O, W/O, D/O (e.g. `AMIT S/O SUNIL`) | reject record (name = initials only, or invalid chars) |
| 02–04 | Consumer Name Field2–4 | P, V26 | SeeComments | Same rules as Field1 | — |
| 05 | Consumer Name Field5 | P, V26 | SeeComments | Same rules; if the name resolves to one generic word, still invalid | reject record |
| 07 | Date of Birth | N, F8 | SeeComments | Required if account opened ≥ 01-May-2005, else required only if present in member's system. Must be ≥16y before Header's Date Reported & Certified. | reject field (or configurable to reject record) |
| 08 | Gender | N, F1 | SeeComments | Same required-condition as DOB. `1`=Female, `2`=Male, `3`=Transgender | reject field |

Sum: 32 (tags+lengths) + 142 (values) = 174.

### 3.3 Identification Segment (ID) — Variable, max 71 bytes, conditionally required, up to 8/record, ID Types unique within record, 9th+ rejected

Segment-level rule: **Required** if Consumer Name is a single word (must supply ID Type 01/02/06), **or** if account opened ≥ 01-Jun-2007 and no valid Telephone (PT) segment exists (must supply ID Type 01/02/03/04/06). Otherwise the record is rejected.

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| ID | Segment Tag | A, F3 | Required | `I01`…`I08` sequentially | — |
| 01 | ID Type | N, F2 | Required | `01`=PAN, `02`=Passport, `03`=Voter ID, `04`=Driver's License, `05`=Ration Card, `06`=UID, `07`/`08`=reserved/not supported, `09`=CKYC, `10`=NREGA Card | reject segment (07/08 specifically: not supported by bureau) |
| 02 | ID Number | P, V30 | SeeComments | **PAN**: 10 chars, first 5 letters + 4 digits + 1 letter, 4th letter of the 5 must be P or H else the PAN is ignored. **Passport**: 7–10 chars, letter then digits. **Voter ID**: old format 2–3 letters+digits (e.g. `MT/08/039/0060725`), new format `AAA/999999/0`. **UID**: exactly 12 numeric digits, 12th digit is a check digit — invalid check digit rejects the ID. **NREGA**: `SS-DD-BBB-GGG-VVV/HHHSurname` (state-alpha2, district-num2, block-num3, panchayat-num3, village-num3, household alnum). **CKYC**: 14-digit number. All others: no validation, required only if present in member's system. | varies — see per-type |
| 03 | Issue Date | N, F8 | WhenAvailable | ≤ Header Date Reported&Certified; > DOB; < Expiration Date | reject field |
| 04 | Expiration Date | N, F8 | WhenAvailable | > DOB; > Issue Date | reject field |

Sum: 20 + 51 = 71.

### 3.4 Telephone Segment (PT) — Variable, max 28 bytes, conditionally required, up to 10/record

Segment-level rule: Required if no valid ID segment (Types 01/02/03/04/06) exists. For accounts opened ≥ 01-Jun-2007, at least one of {valid PT, valid ID of those types} is mandatory or the record is rejected.

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| PT | Segment Tag | N, F3 | Required | `T01`…`T10` | — |
| 01 | Telephone Number | P, V20 | Required | Min 5 digits; can't start with `1`; Indian mobile (after stripping ISD prefix) starts 6/7/8/9 with ≥10 digits total; ISD numbers need ≥9 digits; multiple numbers only allowed when Type=00 and delimited by `\ / , : ; &`; straight ascending/descending sequences (e.g. `876543`) or repeated-digit numbers (e.g. `222222`) are stripped from input; a truncated trailing number in a delimited list (e.g. `...,012`) is stripped and not validated | reject segment |
| 02 | Telephone Extension | A/N, V10 | WhenAvailable | — | — |
| 03 | Telephone Type | P, F2 | SeeComments | `00`=Not classified (default if missing/invalid), `01`=Mobile, `02`=Home, `03`=Office | — |

Sum: 16 + 12 = 28.

### 3.5 Email Contact Segment (EC) — Variable, max 81 bytes, optional, up to 10/record

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| EC | Segment Tag | A, F3 | Required | `C01`…`C10` | — |
| 01 | E-Mail ID | P, V70 | WhenAvailable | One `@`, ≥1 `.` after `@`, no consecutive dots, local-part charset `A-Z 0-9 . ! # $ % & ' * + - / = ? ^ _ \` { \| } ~`, domain-part charset `A-Z 0-9 . -`, domain can't start/end with `-` or `.` | reject segment |

Sum: 8 + 73 = 81.

### 3.6 Address Segment (PA) — Variable, max 259 bytes, required, ≥1 valid of up to 5/record, 6th+ rejected

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| PA | Segment Tag | A/N, F3 | Required | `A01`…`A05` | — |
| 01 | Address Line1 | P, V40 | Required | Min length 3 | reject segment (invalid address) |
| 02–05 | Address Line2–5 | P, V40 | SeeComments | No splitting a word across lines; no truncation; overseas addresses not acceptable; across Line1–5, at least one of {Location, City/Town, District, State} must be identifiable | — |
| 06 | State Code | N, F2 | SeeComments | Required for accounts ≥ 01-Jun-2006, else required-if-present; APO addresses use `99` if unknown; per Appendix B; takes precedence over any free-text state name in the address lines; PIN's first two digits must fall in this state's range per Appendix C or the segment is rejected | reject segment (or reject field if not a required context) |
| 07 | PIN Code | P, V10 | SeeComments | Same required-condition as State Code; strip all non-digit chars; result must be exactly 6 digits; last 3 digits can't be `000`; APO/unknown → any value in 900000–999999; takes precedence over free-text PIN in address lines; cross-check against Appendix C | reject segment (or reject field) |
| 08 | Address Category | N, F2 | SeeComments | `01`=Permanent, `02`=Residence, `03`=Office, `04`=Not categorized (default if missing/invalid), `05`=Mortgage Property | — |
| 09 | Residence Code | N, F2 | WhenAvailable | `01`=Owned, `02`=Rented | reject field |

Sum: 40 + 219 = 259.

### 3.7 Account Segment (TL) — Variable, max 433 bytes, required, exactly 1/record. Tags 06, 07, 23–25, 27–33 reserved.

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| TL | Segment Tag | A/N, F4 | Required | Must = `T001` | reject field |
| 01 | Current/New Reporting Member Code | A/N, F10 | Required | If changed, put new code here and old code in Tag 16 | reject record |
| 02 | Current/New Member Short Name | A/N\*, V16 | Required | Same change-tracking pattern, old value → Tag 17 | reject record |
| 03 | Current/New Account Number | P, V25 | Required | Min length varies by Account Type (`02`→4, `05`→4, `10`→7, `16`→10, else bureau-configured default); if not unique across branches, prefix with branch/office code; for credit-card-like account types, must differ from the card number itself; changed number → old value in Tag 18 | reject record |
| 04 | Account Type | N, F2 | Required | Per Appendix D. Changed → old value in Tag 19 | reject record |
| 05 | Ownership Indicator | N, F1 | Required | `1`=Individual, `2`=Authorised User (requires Account Type=`10`), `3`=Guarantor, `4`=Joint, `5`=Deceased. Changed → old value in Tag 20 | reject record |
| 08 | Date Opened/Disbursed | N, F8 | Required | Date of first disbursement (or card-activation date for credit/fleet cards). See Section 6 for cross-date rules. | reject record |
| 09 | Date of Last Payment | N, F8 | WhenAvailable | See Section 6 | reject field |
| 10 | Date Closed | N, F8 | WhenAvailable | Populate ONLY if Current Balance (Tag 13) = 0. See Section 6 | reject field |
| 11 | Date Reported and Certified | N, F8 | SeeComments | Defaults to Header's value if absent; max 1 year old; latest = yesterday. See Section 6 | default, or reject record |
| 12 | High Credit/Sanctioned Amount | N, V9 | Required | For Account Types `10`,`16`,`31`,`35`: highest historical credit used. Otherwise: sanctioned loan amount. Whole number ≥0, INR. **Note: v3.72 changed this from field-level to record-level rejection** | reject record |
| 13 | Current Balance | N, V10 | Required | 9 digits + trailing sign char; positive(+)=debit, negative(-)=credit; 0 for all closed accounts; sign defaults to positive if omitted; inclusive of interest for Account Type `10`, exclusive for others | reject record |
| 14 | Amount Overdue | N, V9 | WhenAvailable | Whole ≥0, INR; if Account Type≠`10` and Number of Days Past Due (Tag 15) > 0, this must be >0 | reject record (treated as unreported) |
| 15 | Number of Days Past Due | N, V3 | SeeComments | 0 if current; max 900 (cap actual values above it); if Account Type≠`10` and Amount Overdue (Tag 14) > 0, this must be >0; **either this field or Asset Classification (Tag 26) must be present** | reject record if neither present; reject record if inconsistent with Tag 14; cap at 900 if overflow |
| 16 | Old Reporting Member Code | A/N, F10 | WhenAvailable | Required if Tag 17 given | reject record |
| 17 | Old Member Short Name | A/N\*, V16 | WhenAvailable | Required if Tag 16 given | reject record |
| 18 | Old Account Number | P, V25 | WhenAvailable | — | reject record |
| 19 | Old Account Type | N, F2 | WhenAvailable | Per Appendix D | reject record |
| 20 | Old Ownership Indicator | N, F1 | WhenAvailable | — | reject record |
| 21 | Suit Filed/Wilful Default | N, F2 | WhenAvailable | `00`=None, `01`=Suit filed, `02`=Wilful default, `03`=Both | reject field |
| 22 | Credit Facility Status | N, F2 | WhenAvailable | `00`=Restructured, `01`=Restructured(Govt), `02`=Written-off, `03`=Settled, `04`=Post(WO)Settled, `05`=Account Sold, `06`=Written-off&Sold, `07`=Purchased, `08`=Purchased&WrittenOff, `09`=Purchased&Settled, `10`=Purchased&Restructured, `11`=Restructured-NaturalCalamity, `12`=Restructured-COVID19, `13`=PostWriteOffClosed, `14`=Restructured&Closed, `15`=Auctioned&Settled, `16`=Repossessed&Settled, `17`=GuaranteeInvoked, `99`=ClearExistingStatus. **Cross-checks:** status ∈{02,03,04,13,15,16} requires Tags 41 & 42 populated; status ∈{15,16} additionally requires Tag 43; status=`17` requires Tag 05 (Ownership Indicator) = `3` (Guarantor) | reject field if invalid code; configurable-to-reject-record on cross-check failure |
| 26 | Asset Classification | N, F2 | SeeComments | `01`=Standard, `02`=Substandard, `03`=Doubtful, `04`=Loss, `05`=SMA. Either this or Tag 15 must be present; **if both present, Tag 15 (NDPD) takes precedence** | reject record if neither present; reject field if both present (NDPD wins) |
| 34 | Value of Collateral | N, V9 | WhenAvailable | Whole ≥0, INR | reject field if Tag 35 absent or `00` |
| 35 | Type of Collateral | N, F2 | WhenAvailable | `00`=None, `01`=Property, `02`=Gold, `03`=Shares, `04`=Savings+FD, `05`=Multiple Securities, `06`=Others | reject field |
| 36 | Credit Limit (short) | N, V6 | SeeComments | Only valid if Account Type=`10`; must NOT appear otherwise; must be >0 | reject field |
| 37 | Credit Limit (long) | N, V9 | SeeComments | Same rules as Tag 36 at a different max length — spec defines both, unclear why both exist; implement both, do not deduplicate without confirming with bureau | reject field |
| 38 | Rate of Interest | D, V8 | WhenAvailable | ≤4 digits before decimal, ≤3 after (truncate any beyond 3, don't round) | reject field if >4 digits before decimal or value = 0.0 |
| 39 | Repayment Tenure | N, V3 | WhenAvailable | Count of months | reject field if 0 |
| 40 | EMI Amount | N, V9 | SeeComments | Required except when Account Type is `10` or `12`; must NOT appear for those two | reject field |
| 41 | Written-off Amount (Total) | N, V9 | SeeComments | Required if Credit Facility Status ∈ {02,03,04,13,15,16}; must not appear otherwise; can't be 0 if Tag 42 is also 0 | reject field; configurable-to-reject-record if both 41 & 42 missing when required |
| 42 | Written-off Amount (Principal) | N, V9 | SeeComments | Same trigger set as Tag 41; **can't exceed Tag 41's value** | reject field; configurable-to-reject-record if both missing when required |
| 43 | Settlement Amount | N, V9 | SeeComments | Required if Credit Facility Status ∈ {03,04,15,16}; must not appear otherwise | reject field |
| 44 | Payment Frequency | N, F2 | WhenAvailable | `01`=Weekly,`02`=Fortnightly,`03`=Monthly,`04`=Quarterly,`05`=Bullet,`06`=Daily,`07`=Half-yearly,`08`=Yearly,`09`=On-demand | — |
| 45 | Actual Payment Amount | N, V9 | WhenAvailable | Whole ≥0 | reject field if 0 |
| 46 | Occupation Code | N, F2 | WhenAvailable | `01`=Salaried,`02`=Self-Employed Professional,`03`=Self-Employed,`04`=Others | — |
| 47 | Income | N, V9 | WhenAvailable | Whole ≥0 | reject field if 0 |
| 48 | Net/Gross Income Indicator | A, F1 | WhenAvailable | `G`/`N`; required if Tag 47 present | reject field |
| 49 | Monthly/Annual Income Indicator | A, F1 | WhenAvailable | `M`/`A`; required if Tag 47 present | reject field |

Sum: 152 + 281 = 433.

### 3.8 Account History Segment (TH) — Variable, max 117 bytes, optional, per-record cap **see flagged discrepancy below**

> **SPEC INCONSISTENCY — do not silently resolve:** The overview table (spec p.8) caps TH at 35 entries per record. The TH detail section (spec p.44) says "maximum of 47 times per record" and shows segment tags running `H01`…`H47`. These contradict each other in the source document itself. **Implement the cap as a named constant (`TH_MAX_ENTRIES_PER_RECORD`) defaulting to 35** (the more conservative, and the one in the authoritative overview table), with a comment pointing to this note, so it's a one-line change if Bidish confirms otherwise with a bureau.

Business context: TH is explicitly for **initial historical backfill only**, not ongoing reporting — CECEde likely only needs to populate it during a lender's first onboarding submission, not every cycle.

| Tag | Field | Type/Len | FieldType | Rule | Failure |
|---|---|---|---|---|---|
| TH | Segment Tag | A/N, F3 | Required | `H01`… (see cap note above) | — |
| 01 | Account History Date | N, F8 | Required | Day always resets to `01`; ≤ previous month of TL's Date Reported&Certified (Tag 11); ≥36 months before that same date; **must be unique within the record** | reject segment if date already used |
| 02 | Asset Classification/NDPD | P, F3 | Required | `STD`/`SUB`/`DBT`/`LSS`/`SMA`, or a 3-digit NDPD number (`###`) | reject segment |
| 03 | Amount Overdue | N, V9 | WhenAvailable | Whole ≥0, INR | reject segment |
| 04 | High Credit/Sanctioned Amount | N, V9 | WhenAvailable | Whole ≥0, INR | **reject record** (unusual — a When-Available field with record-level failure; implement exactly as specified, don't "correct" it to segment-level) |
| 05 | Credit Limit | N, V9 | SeeComments | Only if the parent TL's Account Type = `10` | reject field if 0, or if TL type ≠10 |
| 06 | Cash Limit | N, V9 | SeeComments | Only if the parent TL's Account Type = `10` | reject field if 0, or if TL type ≠10 |
| 07 | Current Balance | N, V10 | Required | Same sign/zero rules as TL Tag 13 | reject segment |
| 08 | Date of Last Payment | N, F8 | WhenAvailable | ≤ Header's date; ≤ this TH entry's Account History Date | reject field |
| 09 | Actual Payment Amount | N, V9 | WhenAvailable | Whole ≥0 | reject field if 0 |

Sum: 40 + 77 = 117.

### 3.9 End of Subject Segment (ES) — Fixed, 6 bytes, required, exactly 1/record

| Pos | Field | Type/Len | Rule |
|---|---|---|---|
| 1 | End Segment | A/N, F6 | Must contain `ES02**` where `**` = 2 "end characters" |

> **AMBIGUITY — flag, don't guess:** the spec does not define what the literal 2 end characters should be. Treat as a named constant `ES_END_CHARACTERS` defaulting to `"00"`, isolated in one place in the code so it can be corrected without touching the serializer logic if a real bureau test file shows otherwise.

### 3.10 Trailer Segment (TRLR) — Fixed, 4 bytes, required, exactly 1/file

| Pos | Field | Type/Len | Rule |
|---|---|---|---|
| 1 | Trailer Segment | A, F4 | Must = `TRLR` |

---

## 4. Byte formatting rules (apply globally)

- **A/N and A fixed-length fields**: left-justified, pad with **spaces**.
- **N fixed-length fields**: right-justified, pad with **zeros**.
- **Signed numeric**: sign character (`+`/`-`) occupies the rightmost position.
- **Monetary amounts**: whole numbers only (`51693`, never `51693.00`).
- **Type mismatch is a hard reject**: an alphabetic character in a Numeric field rejects that field, and vice versa.
- **Variable-length segment encoding**: each field is `[2-byte tag][2-byte length][value]`. Worked example straight from the spec: the name `HAREN PATEL` in Name Field1 serializes as `0111HAREN PATEL` — `01` is the tag, `11` is the length of `HAREN PATEL` (11 chars). **Use this as your first unit test.**
- Fixed-length segments (Header/ES/Trailer only) contain no tags or length prefixes — pure positional bytes.

---

## 5. Severity taxonomy

Map every "Failure" outcome above into exactly one of:

- **FIELD** — the field is dropped or defaulted; the segment and record survive. ("Reject Field" in the spec.)
- **SEGMENT** — the whole segment instance is dropped; the record may survive if the segment was optional or repeatable and other valid instances remain (e.g., 1 bad PA out of 5 valid ones; 1 bad ID out of 8). ("Reject Segment.")
- **RECORD** — the entire borrower-account record is rejected. ("Reject Record.")

Several fields are marked **"Configurable to Reject Record"** in the spec — these should be a strictness setting in config (e.g. `strict_mode: bool`), not hardcoded either way, since real bureaus let members choose this behavior.

---

## 6. Cross-field date constraint graph

All dates: `DDMMYYYY`, exactly 8 digits (else reject record), must be `> 01011900` and `≤ min(Header.DateReportedCertified, today)`.

Implement as an iterable rule table — e.g. a list of `(field, comparator, other_field_or_offset)` tuples — not hand-written per-field branches, since the same pattern repeats:

| Field | Constraint |
|---|---|
| `PN.DOB` (07) | ≥16y before `Header.DateReportedCertified` (when required) · `<` `TL.DateOpened` (08) · `<` `TL.DateOfLastPayment` (09) · `<` `TL.DateClosed` (10) |
| `ID.IssueDate` (03) | `≤ Header.DateReportedCertified` · `>` `PN.DOB` · `<` `ID.ExpirationDate` |
| `ID.ExpirationDate` (04) | `>` `PN.DOB` · `>` `ID.IssueDate` |
| `TL.DateOpened` (08) | `≤ Header.DateReportedCertified` · `≥` `PN.DOB + 16y` · `≤` `TL.DateOfLastPayment` · `≤` `TL.DateClosed` · `≤` `TL.DateReportedCertified` |
| `TL.DateOfLastPayment` (09) | `≤ Header.DateReportedCertified` · `≥` `PN.DOB + 16y` · `≥` `TL.DateOpened` · `≤` `TL.DateClosed` · `≤` `TL.DateReportedCertified` |
| `TL.DateClosed` (10) | `≤ Header.DateReportedCertified` · `≥` `PN.DOB + 16y` · `≥` `TL.DateOpened` · `≥` `TL.DateOfLastPayment` · `≤` `TL.DateReportedCertified` · populate **only if** `TL.CurrentBalance = 0` |
| `TL.DateReportedCertified` (11) | `≤ Header.DateReportedCertified` · `≥` `PN.DOB + 16y` · `≥` `TL.DateOpened` · `≥` `TL.DateOfLastPayment` · defaults to `Header.DateReportedCertified` if absent · max 1 year old · latest = yesterday |
| `TH.AccountHistoryDate` (01) | day always = `01` · `≤` month/year of `TL.DateReportedCertified` · `≥` 36 months before that same date |
| `TH.DateOfLastPayment` (08) | `≤ Header.DateReportedCertified` · `≤ TH.AccountHistoryDate` |

---

## 7. Joint / Guarantor / Authorised User record explosion

- A borrower with **multiple credit facilities** → each facility is a **separate record**.
- A **joint account** → split into multiple distinct records, one per party, all sharing `Ownership Indicator = 4` (Joint). Same rule applies to Authorised User (`Ownership Indicator = 2`, only valid when Account Type = `10`) and Guarantor (`Ownership Indicator = 3`).
- Example from spec: Mr. Atul Patel & Mrs. Veena Patel on a joint account → Record 1 = Atul Patel (Ownership=4), Record 2 = Veena Patel (Ownership=4). Both records otherwise carry the same TL data for that facility.
- **Non-individual (commercial) accounts and overseas addresses are explicitly out of scope for this format** — the bureau's own spec says to reject these outright, not attempt to report them here. (This is *why* a separate commercial format exists — don't try to make this engine handle both.)

**Ingestion assumption (confirmed):** target lenders' source data very likely arrives **pre-split — one row per reporting role already** (primary/joint/guarantor as separate rows). Build `explode.py` as a pass-through by default. Still implement and unit-test the one-row-per-loan-with-named-co-applicant-columns explosion path (Section 8's Atul/Veena fixture must pass either way), but gate it behind an explicit `needs_explosion: true` flag in the lender's mapping config, **off by default**. The flag exists precisely because "very likely" isn't "always" — don't delete this path to simplify Phase 1.

---

## 8. Test fixtures (write before the serializer)

1. **Golden fixture, Name field**: input `"HAREN PATEL"` in Consumer Name Field1 (tag `01`) → must serialize to exactly `0111HAREN PATEL`. Assert byte-for-byte.
2. **Golden fixture, segment sums**: for each segment, assert the serializer's maximum possible output length matches the spec's stated max (PN=174, ID=71, PT=28, EC=81, PA=259, TL=433, TH=117, Header=146 fixed, ES=6 fixed, TRLR=4 fixed).
3. **Padding fixtures**: one fixed A/N field under-length (assert left-justified + space-padded), one fixed N field under-length (assert right-justified + zero-padded), one signed numeric field (assert sign at rightmost position).
4. **Reject-tier fixtures**: at least one hand-built example per severity tier (FIELD/SEGMENT/RECORD) drawn directly from the "Failure" column above — not synthetic, use the spec's own stated conditions (e.g. Name made of initials only → RECORD; single bad PA among 3 valid ones → SEGMENT with record surviving; invalid Telephone Extension → FIELD).
5. **Cross-field date fixture**: one record violating exactly one rule from Section 6 at a time, to confirm each edge of the constraint graph is actually wired up (this rule set has ~9 fields each with 3-5 comparators — a single end-to-end test does not exercise most of them).
6. **Explosion fixture**: the Atul/Veena joint-account example from Section 7, verbatim.

---

## 9. DQI v1 heuristic (PROPOSED — this is CECEde's own product design, not a bureau-mandated formula; a bureau's real DQI is proprietary and not disclosed to reporting members)

Starting point only — expect to tune weights against real data:

- Start each record at 100.
- No PAN, no UID, no Passport present at all: −15 (soft — doesn't block submission, flags data richness).
- Address line contains a junk placeholder (`SAME AS ABOVE`, `N/A`, `-`, `.`, or similarly generic): −10 per occurrence.
- Any populated "When Available" field beyond a core-richness set (Income, Occupation Code, Rate of Interest, Payment Frequency) is *absent*: −2 each, capped at −10 total (this rewards completeness, doesn't penalize legitimately-optional gaps).
- Do **not** double-penalize conditions already caught as hard FIELD/SEGMENT/RECORD failures — DQI scores only records/fields that passed hard validation; a hard rejection is reported separately, not folded into this score.
- Batch DQI = simple average of record-level scores. Report both the batch average and the count/percentage of records at each severity tier — that split is more actionable to an ops team than one blended number.

---

## 10. Ingestion layer

**Confirmed target demographic: RBI base-layer NBFCs and smaller** (per RBI's Scale Based Regulation four-tier NBFC framework — Base Layer is the smallest, least systemically important tier, typically non-deposit-taking). This has real architectural consequences, not just a market-sizing footnote:

- These lenders will not have standardized internal schemas or dedicated data-engineering staff. A fixed input template is the wrong call — **flexible column-mapping config stays as designed, this is confirmed, not just a fallback.**
- Expect CECEde's own team to author most lenders' mapping configs, at least early on — optimize the config format for *you* to write quickly from a sample file, not for a lender's ops person to self-serve on day one. A mapping-assist feature (fuzzy-matching source headers against canonical field names) is a reasonable Phase 2+ addition — don't build it now.
- The rendered validation report (Section 1, build step 10) should favor plain-language descriptions over raw UCRF field-tag jargon — e.g. "Date of Birth must be at least 16 years before the reporting date" rather than "PN.07 constraint violation." This audience is unlikely to have staff fluent in bureau terminology. Keep the underlying error objects tag-addressable for debugging; only the *rendered* report needs to read that way.

- Column-mapping config (YAML), one file per lender, mapping arbitrary source Excel headers → canonical UCRF field tags (e.g. `"Borrower Full Name": "PN.01"`), plus the `needs_explosion` flag from Section 7 (default `false`).
- Use Polars for the read + validate pass — don't materialize to pandas at any point.

---

## 11. Reference data (Appendices — transcribe exactly, do not regenerate from memory)

### Appendix A — Allowed/Disallowed characters in Consumer Name Field1–5

**Allowed:** `. \` ' ; : " - _ ( ) [ ] { } < > /` `\`
**Disallowed:** `~ ! # $ % ^ & * = | ? + , @ / \`

Note the front-slash and back-slash appear in BOTH lists — they are allowed **only** as part of `S/O`, `S\O`, `W/O`, `W\O`, `D/O`, `D\O`; any other use of `/` or `\` rejects the record.

### Appendix B — State/Union Territory codes

```
01 Jammu & Kashmir      02 Himachal Pradesh    03 Punjab
04 Chandigarh           05 Uttaranchal         06 Haryana
07 Delhi                08 Rajasthan           09 Uttar Pradesh
10 Bihar                11 Sikkim              12 Arunachal Pradesh
13 Nagaland             14 Manipur             15 Mizoram
16 Tripura              17 Meghalaya           18 Assam
19 West Bengal          20 Jharkhand           21 Orissa
22 Chhattisgarh         23 Madhya Pradesh      24 Gujarat
25 Daman & Diu          26 Dadra & Nagar Haveli 27 Maharashtra
28 Andhra Pradesh       29 Karnataka           30 Goa
31 Lakshadweep          32 Kerala              33 Tamil Nadu
34 Pondicherry          35 Andaman & Nicobar Islands  36 Telangana
99 APO Address
```

### Appendix C — PIN code first-two-digit validation range, by State Code

```
State  Min  Max      State  Min  Max      State  Min  Max
01     18   19        13     79   79       25     36   39
02     17   17        14     79   79       26     39   39
03     14   16        15     79   79       27     40   44
04     16   16        16     72   79       28     50   56
05     24   26        17     79   79       29     53   59
06     12   13        18     78   79       30     40   40
07     11   11        19     70   74       31     67   68
08     30   34        20     81   83       32     67   69
09     20   28        21     75   77       33     53   66
10     80   85        22     46   49       34     53   67
11     73   73        23     45   48       35     74   74
12     78   79        24     36   39       36     50   56
                                             99     90   90
```

### Appendix D — Account Type table

```
01 Auto Loan (Personal)                          02 Housing Loan
03 Property Loan                                 04 Loan Against Shares/Securities
05 Personal Loan                                 06 Consumer Loan
07 Gold Loan                                      08 Education Loan
09 Loan to Professional                           10 Credit Card
11 Leasing                                        12 Overdraft
13 Two-Wheeler Loan                               14 Non-Funded Credit Facility
15 Loan Against Bank Deposits                     16 Fleet Card
17 Commercial Vehicle Loan                        18 Telco – Wireless (future use)
19 Telco – Broadband (future use)                 20 Telco – Landline (future use)
21 Seller Financing                               23 GECL Loan Secured
24 GECL Loan Unsecured                            31 Secured Credit Card
32 Used Car Loan                                  33 Construction Equipment Loan
34 Tractor Loan                                   35 Corporate Credit Card
36 Kisan Credit Card                              37 Loan on Credit Card
38 PM Jaan Dhan Yojana – Overdraft                39 Mudra Loans – Shishu/Kishor/Tarun
40 Microfinance – Business Loan                   41 Microfinance – Personal Loan
42 Microfinance – Housing Loan                    43 Microfinance – Others
44 PM Awas Yojana – Credit Link Subsidy (MAY CLSS) 45 P2P Personal Loan
46 P2P Auto Loan                                  47 P2P Education Loan
50 Business Loan – Secured                        51 Business Loan – General
52 Business Loan – Priority Sector – Small Business  53 Business Loan – Priority Sector – Agriculture
54 Business Loan – Priority Sector – Others       55 Business Non-Funded Credit Facility – General
56 Business Non-Funded – Priority Sector – Small Business  57 Business Non-Funded – Priority Sector – Agriculture
58 Business Non-Funded – Priority Sector – Others 59 Business Loan Against Bank Deposits
61 Business Loan – Unsecured                      69 Short Term Personal Loan
70 Priority Sector – Gold Loan                    71 Temporary Overdraft
00 Other
```

(Codes 18–20 are marked "Future" use in the spec — flag if encountered but do not treat as invalid; codes 22 and 48–49, 60, 62–68 are simply absent from the published table, not typos — do not fill gaps with guesses.)

---

## 12. Non-hallucination directive (read this twice)

If, while implementing, you hit a rule that seems to require a value not given above (a bureau member code format, a specific PIN, an actual production password, a real reporting member ID) — **stop and ask, do not invent a plausible-looking placeholder and move on silently.** The cost of a wrong guess here is a corrupted submission file that a real bureau will reject in production, which is the exact failure this tool exists to prevent upstream.
