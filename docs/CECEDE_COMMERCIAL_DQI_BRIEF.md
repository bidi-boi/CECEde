# Commercial DQI — Build Spec (Annex VI)

**Source:** `RBI-CICs-MASTER-DIRECTIONS-2025-01-07-26.md` — the "Reserve Bank of India (Credit Information Companies) Directions, 2025 (Updated as on July 01, 2026)" document. This is the current, in-force text; the Jan 2025 original is superseded for citation purposes.

**Annex number:** VI. Confirmed via the table of contents (`Annex VI ..... 84`) and Section 20's cross-reference ("...as given in Annex V, Annex VI, and Annex VII respectively"). The `## Annex VI` heading itself is missing from the extracted markdown — it falls between `## Annex V` (Consumer) and `## Annex VII` (Microfinance) with no header of its own, almost certainly a dropped page header during extraction. Flagging this explicitly rather than silently treating the section as unlabeled; the identification is verified, not assumed.

**Correction to this session's kickoff framing:** the request that opened this chat described the guarantor-not-reported reallocation as changing "three category weights at once." Verified against the source below: it changes exactly **two** — Relationship and Guarantor. Address, Borrower, and Credit Facility are unaffected by this particular trigger. (Credit Facility has its own, unrelated conditional — see §5 — which may be what was being conflated with it.)

---

## Execution mode

Plan → confirm → execute, not step-by-step approval. Read this whole doc first. Present a complete plan (design decisions, file list, tests, how you're resolving the two remaining open items) once, get one confirmation, then execute fully in one pass. Pin every judgment call with an assertion. Flag genuine ambiguity rather than resolving it silently — the open items below are the known ones; add a new one if you find it, don't infer past it.

## Category structure

| Category | Base weight | Weight if guarantor segment not reported for ≥1 trade |
|---|---|---|
| Address (Borrower-level) | 15 | 15 — unaffected |
| Borrower | 20 | 20 — unaffected |
| Relationship | 20 | 30 |
| Guarantor | 10 | 0 |
| Credit Facility | 35 | 35 — unaffected by *this* trigger (has its own, see §5) |
| **Total** | **100** | **100** |

Both branches sum to 100 — verified by addition, not assumed from the prose description.

```python
# Pin this — do not let the reallocation logic drift from these two literal totals.
assert BASE_WEIGHTS["Relationship"] + BASE_WEIGHTS["Guarantor"] == 30
assert REALLOCATED_WEIGHTS["Relationship"] + REALLOCATED_WEIGHTS["Guarantor"] == 30
assert sum(BASE_WEIGHTS.values()) == 100
assert sum(REALLOCATED_WEIGHTS.values()) == 100
```

---

## 1. Address (15) — verbatim

| Attribute | Measurement Criteria | Weight |
|---|---|---|
| Address | Minimum length 5 (letters/characters); junk not allowed (e.g. 'Same as above', 'null', '#NA', 'zzzzz', 'none', 'abcde', special-characters-only) | 3 |
| City | Valid city/town/district of India* | 3 |
| Pin Code | Valid 6-digit post code applicable for the State | 3 |
| State | State Code as per Data Submission Guide | 3 |
| Telephone | Valid phone with STD Code or Mobile Number | 3 |

**\*City footnote** (stated once in the source, attached physically to this row, but the wording is generic — "the 'City' attribute," not "the Address category's City attribute"). City also appears under Relationship and Guarantor below. Judgment call, pinned rather than silently assumed: this footnote's validation rule applies to *all three* occurrences of "City" in this annex, not just this one.

- (i) Length check: min 3, max 40; special characters and alphanumerics allowed.
- (ii) Validate against the CIC-maintained junk-value list (cross-CIC, shared).

```python
# Judgment call: footnote scope. Flip to False + case citation if RBI clarifies otherwise.
CITY_FOOTNOTE_APPLIES_TO_ALL_OCCURRENCES = True  # Address, Relationship, Guarantor
```

---

## 2. Borrower (20) — verbatim

| Attribute | Measurement Criteria | Weight |
|---|---|---|
| Business Category | Catalogue value excluding 07 (Others) | 2 |
| CIN / PAN / TIN / Service Tax | At least 1 valid identifier — PAN format check / TIN / Service Tax number per MCA/NSDL-approved format | 10 |
| Class of Activity | Per RBI handbook of BSR | 2 |
| Industry Type | Catalogue value excluding 11 (Others) | 2 |
| Legal Constitution | Accurate mapping per Data Submission Guide | 4 |

**Ambiguity, not resolved:** "at least 1 valid identifier" is a single 10-point binary gate across four possible identifier types (CIN/PAN/TIN/Service Tax). The source gives no partial-credit language — unlike, say, Annex V's Consumer Identifier row, which is *also* a single binary gate across three types (PAN/Voter ID/UID), so the pattern is at least internally consistent with Consumer. Still: nothing here says what happens if, e.g., a PAN is present but fails its own format check while no other identifier is offered — is that a hard 0 for this attribute, or is malformed-but-present different from absent? Pin as binary-pass-fail-only (present-and-valid vs. everything else) unless told otherwise, and mark it as an assumption in code, not a silent default.

---

## 3. Relationship (20 or 30) — verbatim, both weight columns

| Attribute | Measurement Criteria | Weight (guarantor reported) | Weight (guarantor NOT reported) |
|---|---|---|---|
| Address | Min length 5; junk not allowed (same rule as §1) | 2 | 3 |
| City | Valid city/town/district of India* | 2 | 3 |
| PAN/CIN/Passport/DIN | Valid PAN / CIN / Passport / Director Identification Number | 5 | **5 — unchanged** |
| Pin Code | Valid 6-digit post code for the State | 2 | 3 |
| State | State Code per Data Submission Guide | 2 | 3 |
| Relationship + Related Type | Valid catalogue value excluding 60 (Others), consistent with Borrower's Legal Constitution (e.g. Legal Constitution 11 = Private Ltd → allowed Relationship values include 10/11/12/51/52/53/54/56) | 5 | 10 |
| Telephone | Valid phone with STD Code or Mobile Number | 2 | 3 |
| **Row total** | | **20** | **30** |

**This is the load-bearing detail the kickoff message understated.** The +10 shift is *not* a uniform "+X% to every field" and *not* dumped onto a single field. It is: five attributes each +1, one attribute (Relationship + Related Type) +5, and one attribute (PAN/CIN/Passport/DIN) completely untouched at 5 in both branches. An implementation that tries to derive this from a formula ("guarantor-not-reported → multiply relationship weights by 1.5") will silently produce the wrong numbers for the untouched attribute and the disproportionately-shifted one. This table must be hardcoded, not generated.

```python
# Pin the exact distribution — this is not derivable from a generic scaling rule.
RELATIONSHIP_WEIGHTS = {
    "guarantor_reported":     {"address": 2, "city": 2, "pan_cin_passport_din": 5, "pincode": 2, "state": 2, "relationship_related_type": 5, "telephone": 2},
    "guarantor_not_reported": {"address": 3, "city": 3, "pan_cin_passport_din": 5, "pincode": 3, "state": 3, "relationship_related_type": 10, "telephone": 3},
}
assert sum(RELATIONSHIP_WEIGHTS["guarantor_reported"].values()) == 20
assert sum(RELATIONSHIP_WEIGHTS["guarantor_not_reported"].values()) == 30
assert RELATIONSHIP_WEIGHTS["guarantor_reported"]["pan_cin_passport_din"] == RELATIONSHIP_WEIGHTS["guarantor_not_reported"]["pan_cin_passport_din"] == 5
```

---

## 4. Guarantor (10 or 0) — verbatim

| Attribute | Measurement Criteria | Weight |
|---|---|---|
| Address | Min length 5; junk not allowed (same rule as §1) | 3 |
| City | Valid city/town/district of India | 2 |
| PAN/CIN/Passport/DIN | Valid PAN / CIN / Passport / DIN | 3 |
| Pin Code + STATE Code | Valid 6-digit post code for the State furnished — **both must be valid** | 2 |
| **Row total** | | **10** |

**Two ambiguities, not resolved:**

1. **"Pin Code + STATE Code" is one combined attribute, not two.** Structurally different from §1's Address category, which scores Pin Code (3) and State (3) as separate rows. Here they're bundled at 2 points with an explicit "both to be valid" conjunction. No partial-credit language anywhere in this annex, so binary-on-the-conjunction is the reasonable default — but it's an assumption, pin it.
2. **Trigger scope for zeroing this category is unclear.** The source says: <cite index="16-2">"In case member is not reporting Guarantor for atleast 1 trade, then the GS Segment weightage will be 0."</cite> Read literally, this could mean: (a) the *entire file/CI-month* zeroes out guarantor weight if even one trade in it lacks a GS segment, even if other trades in the same file have one; (b) the trigger is scoped per-Borrower; or (c) per-Credit-Facility-record. The text gives no scoping keyword ("file," "CI," "borrower," "facility") to disambiguate. This is a business/product call, not something to infer from the sentence structure. **Do not silently pick (a); get sign-off before building.**

```python
# RESOLVED — signed off 2026-07-20: scoped per borrower. Any CR of a given borrower
# lacking a GS sub-segment zeroes that borrower's guarantor weight (and moves its
# Relationship to the 30-point column); other borrowers in the file are unaffected.
# Chosen over (a) file-level because a member-wide zero from one unrelated trade is
# disproportionate, and over (c) facility-level because the reallocation target
# (Relationship) is borrower-level — facility scoping is incoherent with it.
GUARANTOR_TRIGGER_SCOPE = "borrower"
```

---

## 5. Credit Facility (35) — verbatim, with its own independent conditional

| Attribute | Measurement Criteria | Weight | Weight if Wilful-Defaulter instructions inapplicable to entity |
|---|---|---|---|
| Credit Type | Valid catalogue value excluding 9999 (Others) | 8 | 8 |
| Asset Classification / DPD | Accurate reporting of Asset Class (SMA 0/1/2; Doubtful-1/2/3) or valid DPD | 8 | 11 |
| Facility/Loan Activation/Sanction Date | Valid DDMMYYYY + cross-validation with Reporting Date | 3 | 3 |
| Suit Filed | Suit-filed data reporting | 3 | 3 |
| Wilful Default | Per Data Submission Guide | 3 | 0 |
| Account Status | Per Data Submission Guide | 10 | 10 |
| **Row total** | | **35** | **35** |

This is a **second, separate conditional mechanism** from the guarantor-not-reported one — different trigger condition (entity-level regulatory exemption from Wilful Defaulter instructions, not a reporting-completeness gap), different category, and it self-cancels (+3 on Asset Classification/DPD, −3 on Wilful Default) rather than reallocating across categories.

**RESOLVED — source: RBI-NBFC-Wilful-Large-Defaulters.md §2(1).** The trigger is not per-borrower or per-facility — it's the *reporting NBFC's own regulatory layer*. These Directions apply only to NBFC-Middle-Layer and above; Base Layer NBFCs are categorically exempt from Wilful Defaulter classification entirely. So: `wilful_defaulter_exempt = (reporting_member.layer == "Base")`, a single config value set once per reporting member, not evaluated per record. Given `consumer/ingest.py`'s own docstring targets base-layer NBFCs, this branch is plausibly the *default* case for CECEde's actual customers, not a rare edge case — size the implementation and tests accordingly, don't treat it as a low-probability path.

```python
assert reporting_member.layer in {"Base", "Middle", "Upper", "Top"}
wilful_defaulter_exempt = reporting_member.layer == "Base"
```

---

## Combined-conditions check

The guarantor-reporting conditional (§3–4) and the Wilful-Defaulter conditional (§5) sit on different categories and are independent — both could be active simultaneously for the same borrower/facility (e.g., no guarantor reported *and* the entity is Wilful-Defaulter-exempt). They should combine additively, not be treated as mutually exclusive branches of one state machine. Worth an explicit test case combining both, so a Fable session doesn't accidentally couple them.

```python
# Both conditionals active at once — must still total 100.
weights = (
    ADDRESS_WEIGHT  # 15, always
    + BORROWER_WEIGHT  # 20, always
    + RELATIONSHIP_WEIGHTS["guarantor_not_reported"]  # 30
    + GUARANTOR_WEIGHT_ZEROED  # 0
    + CREDIT_FACILITY_WEIGHTS["wilful_defaulter_exempt"]  # 35 (redistributed internally)
)
assert sum(weights) == 100
```

---

## Open items — sign-off record (2026-07-20, built in `server/cecede/commercial/dqi.py`)

1. ~~Guarantor-not-reported trigger scope~~ — RESOLVED by sign-off: **per borrower** — §4.
2. ~~Source of the Wilful-Defaulter-exemption flag~~ — RESOLVED, §5: it's `reporting_member.layer == "Base"`, per-member config, not per-record.
3. Guarantor's "Pin Code + STATE Code" combined-attribute semantics — built as the pinned default, binary-on-conjunction; still unconfirmed by a bureau — §4.
4. City-validation footnote scope across Address/Relationship/Guarantor — built as the pinned default, applies to all three; still unconfirmed — §1.

Two new items were found during the build (not inferred past, per Execution mode) and signed off the same day:

5. **Aggregation across repeated segments** (multiple AS/RS/CR/GS per borrower) — Annex VI is silent. RESOLVED by sign-off: **proportional**, attribute score = weight × pass-fraction over instances; the record total rounds to an integer at the end. Zero instances earn zero.
6. **Credit Type 9026 interaction** — the UCRF source's RBI note says RS is not mandatory and is "excluded from DQI weighting" for Factoring-without-Recourse (Buyer) borrowers. RESOLVED by sign-off: a borrower whose **every** facility is 9026 and who reports no RS drops the Relationship category entirely and the remaining categories renormalize (denominator 80, or 70 when the guarantor reallocation is also active); any non-9026 facility keeps Relationship mandatory.

Depth limitations pinned in code (not open items — they resolve only if a primary source lands in `docs/`): pin-code↔state applicability map, the CIC-maintained junk list (the annex's verbatim examples + special-characters-only serve meanwhile), the India city/town/district gazetteer, MCA/NSDL formats for CIN/TIN/Service-Tax (presence-only), and the BSR Class of Activity handbook (presence-only).
