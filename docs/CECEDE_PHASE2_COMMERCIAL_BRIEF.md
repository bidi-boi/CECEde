# CECEde — Phase 2: Commercial UCRF Build Spec (consolidated, fully source-verified)

**Source status:** every segment and every catalogue in the source document has now been read directly, except Currency Code (8.8) and Country Code (8.16) — both hundreds of rows, deliberately not transcribed here, see the note under Catalogues for why that's a considered choice, not a gap. Nothing else in this document should be treated as inferred or summarized-from-memory; where the source itself is ambiguous or inconsistent, that's flagged explicitly below rather than resolved silently.

**Sprint status (as of this revision):**
- **Sprint 1 — done, reviewed.** `core/delimited_codec.py`, all nine segment schemas, reference-data CSVs for the five confirmed catalogues (Legal Constitution, Business Category, Industry Type, Location Type, Relationship Type), PAN structural validation, catalogue-free DDMMYYYY date rule. Remaining catalogues (Currency, Credit Type, Asset Classification/DPD, Account Status, Suit Filed Status, Security Type/Classification, Guarantee/Security Coverage, Repayment Frequency, Assessment Agency, Reason for Dishonour) are still `NotImplementedError` stubs — untouched backlog, not part of any sprint scoped so far.
- **Sprint 2 — done, reviewed.** Annexure B and D as data-driven rule tables, CR's wilful-default and suit-filed clusters, Table 2 sequencing, TS count pre-flight, end-to-end `pipeline.py`. `dpd_encoding.py` (build order item 4) is still unbuilt — Annexure B's DPD check only needed exact-string-equality to `1000`, so its absence hasn't blocked anything yet, but it's still open.
- **Sprint 3 — scoped below, not yet run.** Section 5's two remaining coordinated validators: RS/GS Entity-vs-Individual branching, and the six-way ID clusters for both RS and GS.
- **DQI Commercial scorer — blocked, not scheduled.** See the note under Section 9. Do not build against the "Annex IX" figures referenced anywhere in this project's research history; that summary was never verified against a primary regulatory document, unlike everything else in this spec.
- **CLI harness — not in scope for Sprint 3.** Bundling it with a half-built validator (backlog catalogues still stubbed, DQI blocked) produces a harness with little to report through. Revisit once Sprint 3 is reviewed.

**Source:** `Uniform Credit Reporting Format – Commercial Repository`, v3.9, April 2025 — now at `docs/commercial-ucrf-spec.md`. Consumer spec is at `docs/consumer-ucrf-spec.md` (or equivalent) in the same folder — both versioned independently, don't assume they move together.

**Package placement:** `server/cecede/commercial/`, sibling to `server/cecede/consumer/`.

---

## 1. Architecture directive

Commercial submissions may be fixed-length or pipe-delimited (`|`), **delimited is explicitly preferred by the source document**. Build `core/delimited_codec.py` as a sibling to Phase 1's `core/tlv_codec.py`, not a reuse of it — confirmed by the real sample fixture (see Section 8), which is pipe-delimited throughout, blank fields as consecutive delimiters, `\r\n` segment terminators.

`core/severity.py` (FIELD/SEGMENT/RECORD) and `core/dqi.py`'s pluggable-scorer interface both apply unchanged — those were correctly designed generic in Phase 1.

```
server/cecede/commercial/
  segments.py       # HD/BS/AS/RS/CR/GS/SS/CD/TS schemas
  validators.py      # field-level, per Section 4 below
  clusters.py         # coordinated multi-field validators — Section 5
  sequencing.py        # Table 2 state machine — Section 2
  reference_data/
    legal_constitution.csv, business_category.csv, industry_type.csv,
    location_type.csv, state.csv, relationship_type.csv, credit_type.csv,
    account_status.csv, suit_filed_status.csv, transaction_type.csv,
    security_type.csv, security_classification.csv, security_coverage.csv,
    guarantee_coverage.csv, repayment_frequency.csv, assessment_agency.csv,
    reason_for_dishonour.csv
    currency_code.csv, country_code.csv   # generated, see Section 6 note
  dpd_encoding.py     # the hybrid enum+integer parser for Asset Classification/DPD
  dqi.py              # CommercialDQIScorer(core.dqi.DQIScorer) — new rubric, not adapted from consumer
  ingest.py
  tests/
    fixtures/sample_submission.txt   # the real sample, Section 8
```

---

## 2. Segment sequencing grammar (source Table 2)

```
HD → BS (only)
BS → AS (only)
AS → AS | RS
RS → RS | CR
CR → CR | GS | SS | CD | BS | TS
GS → GS | SS | CD | CR | BS | TS
SS → SS | CD | CR | BS | TS
CD → CD | CR | BS | TS
TS → (terminal)
```
Implement as an explicit adjacency check during parsing, not an assumption baked into read order.

## 3. File-envelope rejection rules

- Any date field not in valid DDMMYYYY → reject.
- A required segment absent for a borrower (e.g. no CR at all) → reject.
- Missing `\r\n` segment terminator → reject.
- **TS's declared borrower/credit-facility counts must equal the file's actual counts** → reject if mismatched. Build as a pre-flight pass, not folded into per-record validation.
- HD's file creation date must be ≥ the reporting/cycle date.
- Member submitting multiple branches: one file per branch, OR merge branches sharing the same reporting period into one file with a separate file required for any branch on a different period. This is assembly logic, handle before per-record validation runs.

## 4. Segment field tables (verbatim, complete)

### 4.1 HD — Header (fixed, exactly 1/file)
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `HD` |
| 2 | Member ID | Required | Text | 10 |
| 3 | Previous Member ID | Conditional | Text | 10 | M&A scenario only |
| 4 | Date of Creation & Certification | Required | Date | 8 |
| 5 | Reporting Cycle Date | Required | Date | 8 | data-as-of, not extraction date |
| 6 | Information Type | Required | Text | 2 | must be `01` |
| 7 | Filler | When Available | Text | 225 | leave blank |

### 4.2 BS — Borrower (1/borrower, repeatable/file)
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `BS` |
| 2 | Member Branch Code | Required | Text | 15 |
| 3 | Previous Member Branch Code | Conditional | Text | 15 |
| 4 | Borrower's Name | Required | Text | 125 |
| 5 | Borrower Short Name | When Available | Text | 20 |
| 6 | Company Registration Number | When Available | Text | 30 |
| 7 | Date of Incorporation | When Available | Date | 8 |
| 8 | PAN | When Available | Text | 15 |
| 9 | CIN | When Available | Text | 30 |
| 10 | TIN | When Available | Text | 30 |
| 11 | Service Tax # | When Available | Text | 30 |
| 12 | Udhyam Registration Number | When Available | Text | 30 |
| 13 | Legal Constitution | Required | Text | 2 | catalogue 8.2 |
| 14 | Business Category | Required | Text | 2 | catalogue 8.3 |
| 15 | Business/Industry Type | Required | Text | 2 | catalogue 8.4 |
| 16 | Class of Activity 1 | Conditional | Text | 5 | mandatory for Individual borrowers |
| 17 | Class of Activity 2 | When Available | Text | 5 |
| 18 | Class of Activity 3 | When Available | Text | 5 |
| 19 | SIC Code | When Available | Text | 20 |
| 20 | Sales Figure | When Available | Numeric | 20 |
| 21 | Financial Year | When Available | Date | 8 |
| 22 | Number of Employees | When Available | Numeric | 8 |
| 23 | Credit Rating | When Available | Text | 10 |
| 24 | Assessment Agency/Authority | Conditional | Text | 2 | required if rating reported; catalogue 8.20 |
| 25 | Credit Rating As On | When Available | Date | 8 |
| 26 | Credit Rating Expiry Date | When Available | Date | 8 |
| 27 | CKYC | When Available | Text | 30 |

### 4.3 AS — Address (≥1/borrower, repeatable)
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `AS` |
| 2 | Location Type | Required | Text | 2 | catalogue 8.5; Registered Address (`01`) mandatory |
| 3 | Office DUNS Number | See desc. | Text | 13 | `999999999` if unassigned |
| 4–6 | Address Line 1–3 | Req./When Avail. | Text | 200 | Line1 required, don't split words |
| 7 | City/Town | When Available | Text | 40 |
| 8 | District | When Available | Text | 40 |
| 9 | State/Union Territory | When Available | Text | 2 | catalogue 8.6 |
| 10 | Pin Code | When Available | Text | 6 |
| 11 | Country | When Available | Text | 3 | default `079` (India), catalogue 8.16 |
| 12–14 | Mobile / Tel. Area Code / Telephone | When Available | Text | 55/6/55 | comma-separated |
| 15 | Future use | — | Text | 6 | blank |
| 16 | Email ID | When Available | Text | 55 | only address type `01` ingested; Annexure C rules |
| 17 | Filler | — | Text | 31 | blank |

### 4.4 RS — Relationship (mandatory, sub-segment of BS, repeatable)
39 fields. Field 3 (Related Type: `1`=Entity-in-India, `2`=Resident Individual, `3`=Entity-outside-India, `4`=NRI Individual) branches requirements throughout.

| # | Field | Option | Type | Len | Notes |
|---|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `RS` |
| 2 | Relationship DUNS Number | See desc. | Text | 13 |
| 3 | Related Type | Required | Text | 1 | branches everything below |
| 4 | Relationship | Required | Text | 2 | catalogue 8.7 |
| 5 | Business Entity Name | Conditional | Text | 125 | required if Type ∈ {1,3} |
| 6 | Business Category | Conditional | Text | 2 | required if Type ∈ {1,3}, catalogue 8.3 |
| 7 | Business/Industry Type | Conditional | Text | 2 | required if Type ∈ {1,3}, catalogue 8.4 |
| 8 | Individual Name Prefix | When Available | Text | 15 | only Type ∈ {2,4} |
| 9 | Full Name | Conditional | Text | 150 | required if Type ∈ {2,4} |
| 10 | Gender | Conditional | Text | 2 | required if Type ∈ {2,4} |
| 11 | Company Registration Number | When Available | Text | 30 | only Type ∈ {1,3} |
| 12 | Date of Incorporation | When Available | Date | 8 | only Type ∈ {1,3} |
| 13 | Date of Birth | Conditional | Date | 8 | required if Type ∈ {2,4} |
| 14 | PAN | Conditional | Text | 10 | required if Type=1, OR Type=2 and none of fields 15–19 given |
| 15 | Voter ID | Conditional | Text | 30 | required if Type=2 and none of 14,16–19 given |
| 16 | Passport Number | Conditional | Text | 30 | required if Type ∈{2,4} and none of 14,15,17–19 given |
| 17 | Driving Licence ID | Conditional | Text | 30 | required if Type ∈{2,4} and none of 14–16,18,19 given |
| 18 | UID | Conditional | Text | 30 | required if Type=2 and none of 14–17,19 given |
| 19 | Ration Card No | Conditional | Text | 30 | required if Type=2 and none of 14–18 given |
| 20 | CIN | When Available | Text | 30 |
| 21 | DIN | When Available | Text | 12 | source says "only when Type=2 or 4" — unusual for a Director-ID field to gate on Individual types rather than Entity types; flagged, not silently corrected, confirm before building |
| 22 | TIN | When Available | Text | 30 |
| 23 | Service Tax # | When Available | Text | 30 |
| 24 | CKYC | When Available | Text | 30 |
| 25 | Percentage of Control | When Available | Text | 6 | e.g. `9999`=99.99% |
| 26–28 | Address Line 1–3 | Req./When Avail. | Text | 200 |
| 29 | City/Town | When Available | Text | 40 |
| 30 | District | When Available | Text | 40 |
| 31 | State/UT | Required | Text | 2 | required if Type ∈ {1,2} |
| 32 | Pin Code | Required | Text | 6 | required if Type ∈ {1,2} |
| 33 | Country | When Available | Text | 3 |
| 34 | Mobile Number(s) | When Available | Text | 55 |
| 35 | Telephone Number(s) | When Available | Text | 55 |
| 36 | Telephone Area Code | When Available | Text | 6 |
| 37 | Fax Number(s) | When Available | Text | 55 |
| 38 | Fax Area Code | When Available | Text | 6 |
| 39 | Udyam Registration Number | When Available | Text | 30 | Type ∈ {1,2} |

**RBI note in source:** for borrowers reported under new Credit Type `9026` (Factoring without Recourse — Buyer), RS is not mandatory and is excluded from DQI weighting. Build as an explicit exception to "RS is mandatory," not a separate code path.

**Fields 14–19 (the six ID types) are the same "at least one of N" pattern as consumer's ID segment** — build as one coordinated check, same lesson as Phase 1.

### 4.5 CR — Credit Facility (mandatory, ≥1/borrower, repeatable) — 45 fields
| # | Field | Option | Type | Len | Notes |
|---|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `CR` |
| 2 | Account Number | Required | Text | 25 | for CR.7=`0200` (Overdraft) use overall facility number, not drawdown number |
| 3 | Previous Account Number | When Available | Text | 25 |
| 4 | Facility Activation/Sanction Date | Required | Date | 8 | Commercial Paper: Issue Date instead |
| 5 | Sanctioned Amount/Notional Amount | Required | Numeric | 20 | in the currency of field 6 |
| 6 | Currency Code | Required | Text | 3 | catalogue 8.8; applies to field 5 only |
| 7 | Credit Type | Required | Text | 4 | catalogue 8.9 |
| 8 | Tenure/Weighted Avg Maturity | When Available | Numeric | 3 | cap at 999 |
| 9 | Repayment Frequency | Required | Text | 2 | catalogue 8.19 |
| 10 | Drawing Power | Required | Numeric | 20 |
| 11 | Current Balance/Limit Utilized/MTM | Required | Numeric | 20 | **in INR regardless of field 6's currency** — negative = credit balance |
| 12 | Notional Amount of Outstanding Restructured Contracts | When Available | Numeric | 20 | Derivatives only, INR |
| 13 | Loan Expiry/Maturity Date | When Available | Date | 8 |
| 14 | Loan Renewal Date | When Available | Date | 8 |
| 15 | Asset Classification/DPD | Required | Text | 4 | catalogue 8.10 — **hybrid encoding, see Section 6 note** |
| 16 | Asset Classification Date | When Available | Date | 8 | first date moved off Standard |
| 17 | Amount Overdue/Limit Overdue | Required | Numeric | 20 | INR, `0` if none |
| 18–22 | Overdue Buckets 1–5 (1-30/31-60/61-90/91-180/180+ days) | When Available | Numeric | 20 each | INR; **source does not state these must sum to field 17 — don't assume it** |
| 23 | High Credit | When Available | Numeric | 20 | INR |
| 24 | Installment Amount | When Available | Numeric | 20 | INR |
| 25 | Last Repaid Amount | When Available | Numeric | 20 | INR |
| 26 | Account Status | Required | Text | 2 | catalogue 8.11 |
| 27 | Account Status Date | When Available | Date | 8 |
| 28 | Written Off Amount | When Available | Numeric | 20 | INR |
| 29 | Settled Amount | When Available | Numeric | 20 | INR |
| 30 | Major Reasons for Restructuring | When Available | Text | 2 | `01`=Non-Performance, `02`=Natural Calamity, `03`=COVID-19, `99`=Others |
| 31 | Amount of Contracts Classified as NPA | When Available | Numeric | 20 | Derivatives only, INR |
| 32 | Security Coverage | When Available | Text | 2 | catalogue 8.17 |
| 33 | Guarantee Coverage | When Available | Text | 2 | catalogue 8.18 |
| 34 | Bank Remark Code | When Available | Text | 100 | report `JOINT` for joint loans w/ co-borrower(s) |
| 35 | Wilful Default Status | Required | Numeric | 1 | `0`/`1` |
| 36 | Date Classified as Wilful Default | Conditional | Date | 8 | required if 35=`1` |
| 37 | Suit Filed Status | When Available | Text | 2 | catalogue 8.12 |
| 38 | Suit Reference Number | Conditional | Text | 25 | required if 37≠`00` |
| 39 | Suit Amount | Conditional | Numeric | 20 | required if 37≠`00`, INR |
| 40 | Date of Suit | Conditional | Date | 8 | required if 37≠`00` |
| 41 | Dispute ID No. | When Available | Text | 20 | bureau-assigned, not for regular submission |
| 42 | Transaction Type Code | When Available | Text | 2 | catalogue 8.13, defaults to `01` |
| 43 | OTHER_BK | When Available | Text | 42 | other banks/FIs, comma-separated, abbreviated |
| 44 | UFCE (Amount) | When Available | Numeric | 20 | Future Use |
| 45 | UFCE Date | When Available | Date | 8 | Future Use |

**RBI/ARC note embedded in segment description:** CIs whose licence/CoR was cancelled by RBI must keep reporting existing borrowers until loan lifecycle completion; sanctioned date must predate the cancellation date for such CIs, else reject.

### 4.6 GS — Guarantor (when-available, sub-segment of CR, repeatable) — 38 fields
Mirrors RS's Entity/Individual branching (field 3: Guarantor Type, same four values) nearly field-for-field, with its own embedded address block rather than referencing AS:
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `GS` |
| 2 | Guarantor DUNS Number | See desc. | Text | 13 |
| 3 | Guarantor Type | Required | Text | 1 | same 4-way split as RS.3 |
| 4 | Business Category | Conditional | Text | 2 | Type ∈{1,3} |
| 5 | Business/Industry Type | Conditional | Text | 2 | Type ∈{1,3} |
| 6 | Guarantor Entity Name | Conditional | Text | 125 | Type ∈{1,3} |
| 7 | Individual Name Prefix | When Available | Text | 15 | Type ∈{2,4} |
| 8 | Full Name | Conditional | Text | 150 | Type ∈{2,4} |
| 9 | Gender | When Available | Text | 2 | Type ∈{2,4} |
| 10 | Company Registration Number | When Available | Text | 30 | Type ∈{1,3} |
| 11 | Date of Incorporation | When Available | Date | 8 | Type ∈{1,3} |
| 12 | Date of Birth | When Available | Date | 8 | Type ∈{2,4} |
| 13–18 | PAN / Voter ID / Passport / Driving Licence / UID / Ration Card | When Available | Text | 10/30/30/30/30/30 | Type ∈{2,4}. **Resolved for Sprint 3:** the source's Option column marks these "When Available," not "Conditional" like RS's equivalent fields — a real, source-grounded distinction, not just an assumption. Build the same "at least one required" shape as RS's cluster anyway (same severity, same code convention, no special-casing), since an unbuilt check is worse than a provisional one — but treat the RS/GS distinction in severity or UX as an open decision to revisit once Sprint 3's output is visible, not something to resolve now. |
| 19 | CIN | When Available | Text | 30 |
| 20 | DIN | When Available | Text | 12 | Type ∈{2,4}, same odd gating as RS.21 |
| 21 | TIN | When Available | Text | 30 |
| 22 | Service Tax # | When Available | Text | 30 |
| 23 | CKYC | When Available | Text | 30 |
| 24–26 | Address Line 1–3 | Req./When Avail. | Text | 200 |
| 27 | City/Town | When Available | Text | 40 |
| 28 | District | When Available | Text | 40 |
| 29 | State/UT | When Available | Text | 2 | Type ∈{1,2} |
| 30 | Pin Code | When Available | Text | 6 | Type ∈{1,2} |
| 31 | Country | When Available | Text | 3 | Type ∈{1,2} |
| 32 | Mobile Number(s) | When Available | Text | 55 |
| 33 | Telephone Area Code | When Available | Text | 6 |
| 34 | Telephone Number(s) | When Available | Text | 55 |
| 35 | Fax Area Code | When Available | Text | 6 |
| 36 | Fax Number(s) | When Available | Text | 55 |
| 37 | Guarantee Invocation Date | When Available | Text | 58 |
| 38 | Udyam Registration Number (mislabeled "CKYC" in source table) | When Available | Text | 30 | Type ∈{1,2} — **the source's own field-name column says "CKYC" but the description text says "Udyam Registration Number"; this is the source's error, not a transcription error here — confirm which is intended before building, don't silently pick one** |

**Worth flagging, not resolving:** the sample shows the same real person (e.g. RAJU) appearing as both an RS party and a GS guarantor for the same facility, with matching name/PAN. The source states no cross-segment consistency rule for this — don't invent one, but it's worth raising with a bureau contact.

### 4.7 SS — Security (when-available, sub-segment of CR, repeatable)
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `SS` |
| 2 | Value of Security | Required | Numeric | 20 |
| 3 | Currency Type | Required | Text | 3 | catalogue 8.8 |
| 4 | Type of Security | Required | Text | 3 | catalogue 8.14 |
| 5 | Security Classification | Required | Text | 2 | catalogue 8.15 |
| 6 | Date of Valuation | When Available | Date | 8 |
| 7 | Filler | When Available | Text | 38 |

### 4.8 CD — Dishonour of Cheques (when-available, sub-segment of CR, repeatable)
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `CD` |
| 2 | Date of Dishonour | Required | Date | 8 |
| 3 | Amount | Required | Numeric | 20 |
| 4 | Instrument/Cheque Number | Required | Text | 30 |
| 5 | Number of times dishonoured | Required | Numeric | 10 |
| 6 | Cheque Issue Date | Conditional | Date | 8 | only if a single cheque dishonoured |
| 7 | Reason for Dishonour | Required | Text | 2 | catalogue 8.21 — **only one code exists, see discrepancy note under Catalogues** |
| 8 | Filler | When Available | Text | 18 |

Only cheques dishonoured for Insufficient Funds *or Closed Accounts* are reportable per the segment description — but see the catalogue note, there's no code for the second reason.

### 4.9 TS — File Closure (terminal, exactly 1/file)
| # | Field | Option | Type | Len |
|---|---|---|---|---|
| 1 | Segment Identifier | Required | Text | 2 | `TS` |
| 2 | Number of Borrower Segments | Required | Numeric | 10 |
| 3 | Number of Credit Facility Segments | Required | Numeric | 15 |
| 4 | Filler | When Available | Text | 65 |

---

## 5. Coordinated multi-field validators (build as single units, not independent field checks)

**Sprint 2 built and reviewed:** CR wilful-default cluster (field 35 gates 36), CR suit-filed cluster (field 37 gates 38–40 together), Annexure B, Annexure D. Details unchanged from prior revision, kept below for reference.

**Sprint 3 scope — the two items Section 5 still lacked:**
- **RS/GS Entity-vs-Individual branch** — one function per segment (RS field 3 Related Type; GS field 3 Guarantor Type — same four-value split) deciding which fields are required, not scattered per-field conditionals.
- **RS's six-way ID mutual-requirement** (fields 14–19) — same discipline as Phase 1's consumer PT/ID logic.
- **GS's six-way ID cluster** (fields 13–18) — build the same shape as RS's (at least one required), same severity, same code family. See the resolved note under Section 4.6: this is provisional, not a claim that RS and GS should be treated identically forever — just that an unbuilt check is worse than a provisional one, and the RS-vs-GS distinction is a decision for after this sprint's output is visible.

**Already built (Sprint 2), unchanged:**
- **CR wilful-default cluster** — field 35 gates field 36.
- **CR suit-filed cluster** — field 37 gates fields 38–40 together.
- **Annexure B (ARC rules)**, verbatim:
  - Account Status=`10` → Current Balance must = 0; Amount Overdue must = 0; Asset Classification/DPD must = `1000`; Date Closed cannot be blank.
  - Account Status=`11` → Current Balance must be > 0; Amount Overdue must be > 0; Sanctioned Date cannot be blank.
- **Annexure D (Legal Constitution × Relationship Type validity matrix)** — build as a lookup table (Legal Constitution code → set of valid Relationship codes), not nested conditionals. Full matrix:

  | Legal Constitution | Valid Relationship codes |
  |---|---|
  | 11 Private Limited | 10, 11, 12, 51, 52, 53, 54, 56 |
  | 12 Public Limited | 10, 11, 12, 51, 52, 53, 54, 56 |
  | 20 Statutory Entity | 10, 11, 12, 52, 53, 54, 56, 60 |
  | 30 Proprietorship | 20 |
  | 40 Partnership | 30 |
  | 50 Trust | 40 |
  | 55 HUF | 70 |
  | 60 Co-operative Society | 10, 40, 51, 52, 53, 54, 60 |
  | 70 Association of Persons | 40, 60 |
  | 80 Government | 60 |
  | 85 Self Help Group | 55 |

## 6. Catalogues (full, except two deliberately excluded)

**Currency Code (8.8) and Country Code (8.16) are hundreds of rows each and already exist as clean markdown tables in `docs/commercial-ucrf-spec.md`.** Write a one-time script to parse them directly out of that file into `reference_data/currency_code.csv` and `country_code.csv` — don't hand-transcribe an already-structured source.

**8.2 Legal Constitution:** `11`=Private Ltd, `12`=Public Ltd, `20`=Statutory Entity, `30`=Proprietorship, `40`=Partnership, `50`=Trust, `55`=HUF, `60`=Co-op Society, `70`=AOP, `80`=Government, `85`=SHG.

**8.3 Business Category:** `01`=MSME, `02`=SME, `03`=Micro, `04`=Small, `05`=Medium, `06`=Large, `07`=Others.

**8.4 Business/Industry Type:** `01`=Manufacturing, `02`=Distribution, `03`=Wholesale, `04`=Trading, `05`=Broking, `06`=Service Provider, `07`=Importing, `08`=Exporting, `09`=Agriculture, `10`=Dealers, `11`=Others.

**8.5 Location Type:** `01`=Registered Office (mandatory), `02`=Branch/Regional, `03`=Warehouse, `04`=Plant/Factory, `05`=Others, `06`=Mortgage Property.

**8.6 State:** 36 codes, India-only, `01`–`36` mapping to states/UTs per Indian Census conventions (Andaman & Nicobar through Telangana) — distinct numbering from consumer's Appendix B, don't assume they match.

**8.7 Type of Relationship:** `10`=Shareholder, `11`=Holding Co, `12`=Subsidiary, `20`=Proprietor, `30`=Partner, `40`=Trustee, `51`=Promoter Director, `52`=Nominee Director, `53`=Independent Director, `54`=Director-Since-Resigned, `55`=Individual Member of SHG, `56`=Other Director, `60`=Others, `70`=Karta (HUF).

**8.9 Credit Type** (4-digit codes; a representative, non-exhaustive-in-prose-but-complete-in-source list spanning `0100`–`9999`): fund-based (`0100`–`1100`: cash credit, overdraft, demand loan, term loans, export/import bill facilities, lease finance, hire purchase), non-fund-based (`2000`–`3100`: bank guarantee, deferred payment guarantee, letters of credit, corporate credit card), specialized (`4000`–`6200`: commercial vehicle loan, equipment financing, unsecured business loan, derivatives and their sub-types), and a `9xxx` block covering modern/aggregate types including `9001`=Auto Loan, `9002`=Property Loan, `9003`=Gold Loan, `9007`=Factoring with Recourse (Seller), `9013`/`9014`=ARC Secured/Unsecured (Annexure B applies), `9021`=GECL Loan, `9026`=Factoring without Recourse — Buyer (RS exemption applies, Section 4.4), `9999`=Others. **Transcribe the full ~50-row table from the source directly into `credit_type.csv` — don't hand-retype from this summary, it's intentionally abbreviated here.**

**8.10 Asset Classification/DPD — hybrid encoding, build a dedicated parser:**
- `0001`=Standard, `0002`=Sub-standard, `0004`=Loss, `0006`/`0007`/`0008`=SMA-0/1/2, `0009`/`0010`/`0011`=Doubtful-1/2/3, `0012`=NPA, `0013`=ARC Loan (Annexure B applies).
- `1000`=0 days past due; `1001`–`1998`=that many days past due (e.g. `1214` = 214 days); `1999`=999 or more days past due.
- The parser must check whether the code starts with `1` and, if so, extract the integer from the remaining three digits — this is not a static lookup table like every other catalogue in this document.

**8.11 Account Status:** `01`=Open, `02`=Closed By Payment, `03`=Settled & Closed, `04`=Restructured, `05`=Written Off, `06`=Settled Post Write Off, `07`=Invoked, `08`=Devolved, `09`=Restructured Due to Natural Calamity, `10`=Sold to ARC (Annexure B), `11`=Purchase from Bank (Annexure B), `12`=Restructured & Closed.

**8.12 Suit Filed Status:** `00`=Not a Suit Filed Case, `01`=Suit Filed, `02`=Trial in Progress, `03`=Decree issued by court, `04`=Execution of Decree, `05`=NCLT/NCLAT Suit Filed.

**8.13 Transaction Type Code:** `01`=Normal Submission (default), `02`=Dispute Corrected, `03`=Dispute Rejected.

**8.14 Security Type:** `001`=Cash/Bullion/Bank Deposits, `002`=Shares/Bonds/Securities, `003`=Inventory, `004`=Accounts Receivable, `005`=Other Current Assets, `006`=Plant & Machinery/Equipment, `007`=Land & Buildings, `008`=Other Fixed Assets, `009`=Other Assets, `010`=Aggregate Current Assets, `011`=Aggregate Fixed Assets.

**8.15 Security Classification:** `01`=Primary-First Charge, `02`=Primary-Second Charge, `03`=Primary-Third Charge, `04`=Primary-Parri Passu, `21`–`24`=Collateral-First/Second/Third Charge/Parri Passu (same four-tier pattern, Collateral prefix).

**8.17 Security Coverage:** `01`=Full, `02`=Partial, `03`=Nil.

**8.18 Guarantee Coverage:** `01`=Full, `02`=Partial, `03`=Nil.

**8.19 Repayment Frequency:** `01`=Monthly, `02`=Quarterly, `03`=Half-yearly, `04`=Annual, `05`=On Demand, `06`=Bullet, `07`=Rolling, `08`=Others.

**8.20 Assessment Agency/Authority:** `01`=CARE, `02`=CRISIL, `03`=ICRA, `04`=ONICRA, `05`=SMERA, `06`=Fitch, `07`=Others.

**8.21 Reason for Dishonour:** `01`=Insufficient Funds. **That's the entire catalogue — one code, despite the CD segment's own description naming two reportable reasons ("Insufficient Funds or Closed Accounts"). This is a real gap in the source document. Do not invent a `02` code to fill it — implement only what's documented, and flag this for a bureau contact rather than guessing.**

## 7. Character rules and email validation

**Appendix A** (RS/GS individual names only — Business Entity names aren't covered by this rule): allowed — `. \` ' ( ) [ ] { } /  \`; disallowed — `~ ! @ # $ % ^ & * / \ + - : ; < > , —`. Note `/` and `\` appear in both lists: allowed only as part of S/O, S\O, W/O, W\O, D/O, D\O — identical exception to consumer's Appendix A, reuse that logic rather than reimplementing it.

**Annexure C — email validation, 11 explicit rules, materially more prescriptive than consumer's EC segment. Write this fresh, don't adapt consumer's validator:**
1. Exactly one email address, exactly one `@`, at least one `.`.
2. At least 2 alphanumeric characters before `@`.
3. At least 2 alphanumeric characters immediately after `@` (start of domain).
4. At least 2 characters between `@` and the next `.`.
5–6. At least 2 alphanumeric characters after the `.` (examples given: `abc@gmail.com`, `kumar@yahoo.co.in`).
7. Cannot end with `@` or `.`.
8. No more than two `.` after the `@`.
9. No spaces anywhere in the address — reject if found.
10. Before `@`: letters, digits, `.`, `-`, `_` allowed; nothing else.
11. Case-insensitive.

## 8. Real sample fixture — save and build regression tests around it

Save the provided sample verbatim at `server/cecede/commercial/tests/fixtures/sample_submission.txt`.

**Required test — date-length anomaly.** Every date-shaped field in CR and SS (both facility dates, both valuation dates, across both borrower blocks) is **9 characters against the spec's 8**, all sharing a leading `"01"` — while HD's own dates in the same file are correctly 8 digits. Assert the validator **rejects with a specific length-mismatch message**, not a silent truncation or crash. Don't alter the fixture to make it pass.

**Secondary test — placeholder PAN.** The all-alphabetic `AABBCCDDEE`-style values in PAN-designated fields should cleanly fail PAN format.

**Positive case — TS count check.** `TS|2|2|` correctly matches the file's actual 2 BS / 2 CR segments — use as the passing fixture for the Section 3 integrity check.

**Sample decodes confirmed against the tables above:** Credit Type `9002` = Property Loan (both facilities); Legal Constitution `40` (New Hotel, a partnership) and `11` (Noble Company — the source shows `11`=Private Limited, worth double-checking against the actual BS line since Noble Company also carries a CIN-shaped value `U85110KL2013PTC035786`, consistent with being an actual registered company rather than a partnership — flag and confirm rather than assume the sample has no errors of its own beyond the two already identified).

## 9. Build order

1. ~~`core/delimited_codec.py`~~ — **done, Sprint 1.**
2. ~~Segment schemas for all nine segments~~ — **done, Sprint 1.**
3. ~~Reference-data CSVs, five confirmed catalogues~~ — **done, Sprint 1.** Currency/Country script-extraction and the remaining stubbed catalogues (Credit Type, Asset Classification/DPD, Account Status, Suit Filed Status, Security/Guarantee types, Repayment Frequency, Assessment Agency, Reason for Dishonour) are untouched backlog — not scoped into Sprint 3.
4. `dpd_encoding.py` — **still unbuilt.** Not blocking anything so far (Annexure B's DPD check only needed string-equality to `1000`), but any future work on Account Status or Credit Type will need it. Not in Sprint 3 scope unless you decide otherwise.
5. ~~Field-level validators, five confirmed catalogues~~ — **done, Sprint 1.**
6. Coordinated cluster validators per Section 5:
   - ~~CR wilful-default, CR suit-filed, Annexure B, Annexure D~~ — **done, Sprint 2.**
   - **RS/GS Entity-vs-Individual branching, RS's six-way ID cluster, GS's six-way ID cluster — Sprint 3, scoped above.**
7. ~~Section 2 sequencing + Section 3 file-envelope checks (TS count cross-check)~~ — **done, Sprint 2.**
8. ~~Run the full pipeline against the sample fixture end-to-end~~ — **done, Sprint 2**; re-run after Sprint 3 to confirm the pinned issue inventory changes only if the real sample actually trips one of the new clusters — don't assume either way without checking.
9. `commercial/dqi.py` — **blocked, do not build.** No primary source for commercial DQI weighting exists in this project. The "Annex IX, 100 points across Address/Borrower/Relationship/Guarantor/Credit Facility" figures that have circulated came from an early research summary of the RBI Master Direction, never verified against that document directly — unlike every other rule in this spec, which was read from the source firsthand. Acquire and read the actual primary source before this step is even planned, the same discipline applied to Annexures B and D.
10. CLI harness — **not in Sprint 3.** Revisit once the validator's remaining backlog (item 4, item 9) has a clearer shape.

## 10. Non-hallucination directive

This document is now complete against the source except the two large lookup catalogues (deliberately deferred to programmatic extraction, not a knowledge gap) and the items explicitly flagged inline above (GS's mislabeled CKYC/Udyam field, RS.21/GS.20's odd DIN gating, the missing "Closed Accounts" dishonour code, the overdue-bucket sum question, the RS-GS cross-consistency question, and now the RS-vs-GS ID-cluster severity/UX question deferred to post-Sprint-3). Where this document flags something as unconfirmed, it means exactly that — read the source directly before building the corresponding logic, don't resolve it by inference a second time.

**One more, added this revision, more serious than the others:** the "Commercial DQI = Annex IX, 100 points across five weighted categories" figure that has circulated in this project's planning is not sourced from `docs/commercial-ucrf-spec.md` at all — it's from an early deep-research summary of a separate document (the RBI Master Direction) that nobody on this project has read directly. Every other rule in this spec was verified against a primary text before being written down here. That one wasn't, and it should not be treated as equivalent in reliability to anything else in this document until it is.
