"""UCRF commercial segment schemas (Phase 2 brief Section 4, transcribed verbatim).

Positional field tables for the pipe-delimited codec. Unlike the consumer
package there are no dataclass models here: delimited decoding already yields
plain name -> value dicts, and nothing about the framing needs a second
representation to serialize from.

All nine Table 1 segments are present. CD, deferred through Sprint 3, is
transcribed from source Section 7.8 (read in full for the emit build; the
sample exercises it nowhere, so its tests are spec-text-only). The
sequencing grammar (Table 2, brief Section 2) belongs to sequencing.py,
not here.
"""

from __future__ import annotations

from cecede.core.delimited_codec import (
    FieldSpec,
    FieldType,
    Requirement,
    SegmentSpec,
)

T = FieldType.TEXT
N = FieldType.NUMERIC
D = FieldType.DATE
REQ = Requirement.REQUIRED
COND = Requirement.CONDITIONAL
WA = Requirement.WHEN_AVAILABLE
SD = Requirement.SEE_DESCRIPTION


# 4.1 HD — Header (exactly 1/file)
HD_SPEC = SegmentSpec(
    identifier="HD",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("member_id", T, 10, REQ),
        FieldSpec("previous_member_id", T, 10, COND),   # M&A scenario only
        FieldSpec("date_of_creation_and_certification", D, 8, REQ),
        FieldSpec("reporting_cycle_date", D, 8, REQ),   # data-as-of, not extraction date
        FieldSpec("information_type", T, 2, REQ),       # must be '01'
        FieldSpec("filler", T, 225, WA),                # leave blank
    ),
)

# 4.2 BS — Borrower (1/borrower, repeatable/file)
BS_SPEC = SegmentSpec(
    identifier="BS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("member_branch_code", T, 15, REQ),
        FieldSpec("previous_member_branch_code", T, 15, COND),
        FieldSpec("borrower_name", T, 125, REQ),
        FieldSpec("borrower_short_name", T, 20, WA),
        FieldSpec("company_registration_number", T, 30, WA),
        FieldSpec("date_of_incorporation", D, 8, WA),
        FieldSpec("pan", T, 15, WA),
        FieldSpec("cin", T, 30, WA),
        FieldSpec("tin", T, 30, WA),
        FieldSpec("service_tax_number", T, 30, WA),
        FieldSpec("udyam_registration_number", T, 30, WA),  # source spells "Udhyam" here
        FieldSpec("legal_constitution", T, 2, REQ),         # catalogue 8.2
        FieldSpec("business_category", T, 2, REQ),          # catalogue 8.3
        FieldSpec("business_industry_type", T, 2, REQ),     # catalogue 8.4
        FieldSpec("class_of_activity_1", T, 5, COND),       # mandatory for Individual borrowers
        FieldSpec("class_of_activity_2", T, 5, WA),
        FieldSpec("class_of_activity_3", T, 5, WA),
        FieldSpec("sic_code", T, 20, WA),
        FieldSpec("sales_figure", N, 20, WA),
        FieldSpec("financial_year", D, 8, WA),
        FieldSpec("number_of_employees", N, 8, WA),
        FieldSpec("credit_rating", T, 10, WA),
        FieldSpec("assessment_agency", T, 2, COND),         # required if rating reported; catalogue 8.20
        FieldSpec("credit_rating_as_on", D, 8, WA),
        FieldSpec("credit_rating_expiry_date", D, 8, WA),
        FieldSpec("ckyc", T, 30, WA),
    ),
)

# 4.3 AS — Address (>=1/borrower, repeatable; Registered Address '01' mandatory)
AS_SPEC = SegmentSpec(
    identifier="AS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("location_type", T, 2, REQ),          # catalogue 8.5
        FieldSpec("office_duns_number", T, 13, SD),     # '999999999' if unassigned
        FieldSpec("address_line1", T, 200, REQ),        # don't split words across lines
        FieldSpec("address_line2", T, 200, WA),
        FieldSpec("address_line3", T, 200, WA),
        FieldSpec("city_town", T, 40, WA),
        FieldSpec("district", T, 40, WA),
        FieldSpec("state_ut", T, 2, WA),                # catalogue 8.6
        FieldSpec("pin_code", T, 6, WA),
        FieldSpec("country", T, 3, WA),                 # default '079' India; catalogue 8.16
        FieldSpec("mobile_numbers", T, 55, WA),         # comma-separated
        FieldSpec("telephone_area_code", T, 6, WA),
        FieldSpec("telephone_numbers", T, 55, WA),      # comma-separated
        FieldSpec("future_use", T, 6, WA),              # blank
        FieldSpec("email_id", T, 55, WA),               # type-'01' addresses only; Annexure C rules
        FieldSpec("filler", T, 31, WA),
    ),
)

# 4.4 RS — Relationship (mandatory sub-segment of BS, repeatable).
# Field 3 (Related Type: 1=Entity-in-India, 2=Resident Individual,
# 3=Entity-outside-India, 4=NRI Individual) branches requirements throughout;
# that branching plus the six-way ID mutual requirement (fields 14-19) are
# cluster validators (brief Section 5), not schema concerns.
# RBI exception: not mandatory for borrowers under Credit Type 9026.
RS_SPEC = SegmentSpec(
    identifier="RS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("relationship_duns_number", T, 13, SD),
        FieldSpec("related_type", T, 1, REQ),
        FieldSpec("relationship", T, 2, REQ),               # catalogue 8.7
        FieldSpec("business_entity_name", T, 125, COND),    # required if Type in {1,3}
        FieldSpec("business_category", T, 2, COND),         # required if Type in {1,3}; catalogue 8.3
        FieldSpec("business_industry_type", T, 2, COND),    # required if Type in {1,3}; catalogue 8.4
        FieldSpec("individual_name_prefix", T, 15, WA),     # only Type in {2,4}
        FieldSpec("full_name", T, 150, COND),               # required if Type in {2,4}
        FieldSpec("gender", T, 2, COND),                    # required if Type in {2,4}
        FieldSpec("company_registration_number", T, 30, WA),  # only Type in {1,3}
        FieldSpec("date_of_incorporation", D, 8, WA),       # only Type in {1,3}
        FieldSpec("date_of_birth", D, 8, COND),             # required if Type in {2,4}
        FieldSpec("pan", T, 10, COND),                      # fields 14-19: "at least one of" cluster
        FieldSpec("voter_id", T, 30, COND),
        FieldSpec("passport_number", T, 30, COND),
        FieldSpec("driving_licence_id", T, 30, COND),
        FieldSpec("uid", T, 30, COND),
        FieldSpec("ration_card_no", T, 30, COND),
        FieldSpec("cin", T, 30, WA),
        # SOURCE FLAG (brief 4.4): source gates DIN on Type in {2,4} — odd for
        # a Director-ID field; transcribed as flagged, confirm before relying.
        FieldSpec("din", T, 12, WA),
        FieldSpec("tin", T, 30, WA),
        FieldSpec("service_tax_number", T, 30, WA),
        FieldSpec("ckyc", T, 30, WA),
        FieldSpec("percentage_of_control", T, 6, WA),       # e.g. '9999' = 99.99%
        FieldSpec("address_line1", T, 200, REQ),
        FieldSpec("address_line2", T, 200, WA),
        FieldSpec("address_line3", T, 200, WA),
        FieldSpec("city_town", T, 40, WA),
        FieldSpec("district", T, 40, WA),
        FieldSpec("state_ut", T, 2, REQ),                   # description: required if Type in {1,2}
        FieldSpec("pin_code", T, 6, REQ),                   # description: required if Type in {1,2}
        FieldSpec("country", T, 3, WA),
        FieldSpec("mobile_numbers", T, 55, WA),
        FieldSpec("telephone_numbers", T, 55, WA),
        FieldSpec("telephone_area_code", T, 6, WA),
        FieldSpec("fax_numbers", T, 55, WA),
        FieldSpec("fax_area_code", T, 6, WA),
        FieldSpec("udyam_registration_number", T, 30, WA),  # Type in {1,2}
    ),
)

# 4.5 CR — Credit Facility (mandatory, >=1/borrower, repeatable).
# Amount fields 11 onward are INR regardless of field 6's currency, which
# applies to field 5 (sanctioned amount) only. The wilful-default (35->36)
# and suit-filed (37->38-40) gates are cluster validators.
CR_SPEC = SegmentSpec(
    identifier="CR",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("account_number", T, 25, REQ),        # Overdraft (0200): overall facility number
        FieldSpec("previous_account_number", T, 25, WA),
        FieldSpec("sanction_date", D, 8, REQ),          # Commercial Paper: Issue Date instead
        FieldSpec("sanctioned_amount", N, 20, REQ),     # in the currency of field 6
        FieldSpec("currency_code", T, 3, REQ),          # catalogue 8.8; applies to field 5 only
        FieldSpec("credit_type", T, 4, REQ),            # catalogue 8.9
        FieldSpec("tenure", N, 3, WA),                  # cap at 999
        FieldSpec("repayment_frequency", T, 2, REQ),    # catalogue 8.19
        FieldSpec("drawing_power", N, 20, REQ),
        FieldSpec("current_balance", N, 20, REQ),       # INR; negative = credit balance
        FieldSpec("notional_amount_restructured", N, 20, WA),  # Derivatives only, INR
        FieldSpec("loan_expiry_date", D, 8, WA),
        FieldSpec("loan_renewal_date", D, 8, WA),
        FieldSpec("asset_classification_dpd", T, 4, REQ),  # catalogue 8.10 — hybrid encoding
        FieldSpec("asset_classification_date", D, 8, WA),  # first date moved off Standard
        FieldSpec("amount_overdue", N, 20, REQ),        # INR, '0' if none
        # Overdue buckets: the source does NOT state these must sum to field
        # 17 — don't assume it (brief 4.5).
        FieldSpec("overdue_bucket_1_30", N, 20, WA),
        FieldSpec("overdue_bucket_31_60", N, 20, WA),
        FieldSpec("overdue_bucket_61_90", N, 20, WA),
        FieldSpec("overdue_bucket_91_180", N, 20, WA),
        FieldSpec("overdue_bucket_180_plus", N, 20, WA),
        FieldSpec("high_credit", N, 20, WA),
        FieldSpec("installment_amount", N, 20, WA),
        FieldSpec("last_repaid_amount", N, 20, WA),
        FieldSpec("account_status", T, 2, REQ),         # catalogue 8.11
        FieldSpec("account_status_date", D, 8, WA),
        FieldSpec("written_off_amount", N, 20, WA),
        FieldSpec("settled_amount", N, 20, WA),
        FieldSpec("restructuring_reason", T, 2, WA),    # 01/02/03/99
        FieldSpec("npa_contracts_amount", N, 20, WA),   # Derivatives only, INR
        FieldSpec("security_coverage", T, 2, WA),       # catalogue 8.17
        FieldSpec("guarantee_coverage", T, 2, WA),      # catalogue 8.18
        FieldSpec("bank_remark_code", T, 100, WA),      # 'JOINT' for joint loans
        FieldSpec("wilful_default_status", N, 1, REQ),  # 0/1
        FieldSpec("wilful_default_date", D, 8, COND),   # required if field 35 = 1
        FieldSpec("suit_filed_status", T, 2, WA),       # catalogue 8.12
        FieldSpec("suit_reference_number", T, 25, COND),  # required if field 37 != '00'
        FieldSpec("suit_amount", N, 20, COND),            # required if field 37 != '00', INR
        FieldSpec("date_of_suit", D, 8, COND),            # required if field 37 != '00'
        FieldSpec("dispute_id", T, 20, WA),             # bureau-assigned
        FieldSpec("transaction_type_code", T, 2, WA),   # catalogue 8.13, defaults to '01'
        FieldSpec("other_bk", T, 42, WA),               # other banks/FIs, comma-separated
        FieldSpec("ufce_amount", N, 20, WA),            # Future Use
        FieldSpec("ufce_date", D, 8, WA),               # Future Use
    ),
)

# 4.6 GS — Guarantor (when-available sub-segment of CR, repeatable).
# Mirrors RS's Entity/Individual branching on field 3, with its own embedded
# address block. Per the brief, fields 13-18 are NOT stated to carry RS's
# "at least one of" rule — don't assume it.
GS_SPEC = SegmentSpec(
    identifier="GS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("guarantor_duns_number", T, 13, SD),
        FieldSpec("guarantor_type", T, 1, REQ),         # same 4-way split as RS.3
        FieldSpec("business_category", T, 2, COND),     # Type in {1,3}
        FieldSpec("business_industry_type", T, 2, COND),  # Type in {1,3}
        FieldSpec("guarantor_entity_name", T, 125, COND),  # Type in {1,3}
        FieldSpec("individual_name_prefix", T, 15, WA),    # Type in {2,4}
        FieldSpec("full_name", T, 150, COND),              # Type in {2,4}
        FieldSpec("gender", T, 2, WA),                     # Type in {2,4}
        FieldSpec("company_registration_number", T, 30, WA),  # Type in {1,3}
        FieldSpec("date_of_incorporation", D, 8, WA),      # Type in {1,3}
        FieldSpec("date_of_birth", D, 8, WA),              # Type in {2,4}
        FieldSpec("pan", T, 10, WA),
        FieldSpec("voter_id", T, 30, WA),
        FieldSpec("passport_number", T, 30, WA),
        FieldSpec("driving_licence_id", T, 30, WA),
        FieldSpec("uid", T, 30, WA),
        FieldSpec("ration_card_no", T, 30, WA),
        FieldSpec("cin", T, 30, WA),
        FieldSpec("din", T, 12, WA),                    # same odd Type in {2,4} gating as RS.21
        FieldSpec("tin", T, 30, WA),
        FieldSpec("service_tax_number", T, 30, WA),
        FieldSpec("ckyc", T, 30, WA),
        FieldSpec("address_line1", T, 200, REQ),
        FieldSpec("address_line2", T, 200, WA),
        FieldSpec("address_line3", T, 200, WA),
        FieldSpec("city_town", T, 40, WA),
        FieldSpec("district", T, 40, WA),
        FieldSpec("state_ut", T, 2, WA),                # Type in {1,2}
        FieldSpec("pin_code", T, 6, WA),                # Type in {1,2}
        FieldSpec("country", T, 3, WA),                 # Type in {1,2}
        FieldSpec("mobile_numbers", T, 55, WA),
        FieldSpec("telephone_area_code", T, 6, WA),
        FieldSpec("telephone_numbers", T, 55, WA),
        FieldSpec("fax_area_code", T, 6, WA),
        FieldSpec("fax_numbers", T, 55, WA),
        # SOURCE VERBATIM (brief 4.6): typed Text 58 in the source despite the
        # "Date" name — transcribed as printed, not corrected to Date 8.
        FieldSpec("guarantee_invocation_date", T, 58, WA),
        # SOURCE FLAG (brief 4.6): the source's field-name column says "CKYC"
        # but its description says "Udyam Registration Number". Transcribed
        # under the description's name; confirm with the bureau before
        # building logic on either reading.
        FieldSpec("udyam_registration_number", T, 30, WA),  # Type in {1,2}
    ),
)

# 4.7 SS — Security (when-available sub-segment of CR, repeatable)
SS_SPEC = SegmentSpec(
    identifier="SS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("value_of_security", N, 20, REQ),
        FieldSpec("currency_type", T, 3, REQ),          # catalogue 8.8
        FieldSpec("security_type", T, 3, REQ),          # catalogue 8.14
        FieldSpec("security_classification", T, 2, REQ),  # catalogue 8.15
        FieldSpec("date_of_valuation", D, 8, WA),
        FieldSpec("filler", T, 38, WA),
    ),
)

# 4.8 CD — Dishonour of Cheques (when-available sub-segment of CR, repeatable).
# Only cheques dishonoured for Insufficient Funds or Closed Accounts are
# reportable per the segment description — yet catalogue 8.21 defines a single
# code ('01' Insufficient Funds). That gap lives with the catalogue validator
# stub, not here.
CD_SPEC = SegmentSpec(
    identifier="CD",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("date_of_dishonour", D, 8, REQ),      # the cycle of dishonour
        FieldSpec("amount", N, 20, REQ),
        FieldSpec("instrument_cheque_number", T, 30, REQ),
        FieldSpec("number_of_times_dishonoured", N, 10, REQ),
        FieldSpec("cheque_issue_date", D, 8, COND),     # only if a single cheque dishonoured
        FieldSpec("reason_for_dishonour", T, 2, REQ),   # catalogue 8.21
        FieldSpec("filler", T, 18, WA),
    ),
)

# 4.9 TS — File Closure (terminal, exactly 1/file). Declared counts must
# equal the file's actual BS/CR counts — a pre-flight envelope check
# (brief Section 3), not per-record validation.
TS_SPEC = SegmentSpec(
    identifier="TS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("number_of_borrower_segments", N, 10, REQ),
        FieldSpec("number_of_credit_facility_segments", N, 15, REQ),
        FieldSpec("filler", T, 65, WA),
    ),
)

SEGMENT_SPECS: dict[str, SegmentSpec] = {
    spec.identifier: spec
    for spec in (
        HD_SPEC,
        BS_SPEC,
        AS_SPEC,
        RS_SPEC,
        CR_SPEC,
        GS_SPEC,
        SS_SPEC,
        CD_SPEC,
        TS_SPEC,
    )
}

# Field counts as printed in the brief's Section 4 tables (including field 1,
# the segment identifier). Pinned so a dropped/duplicated transcription line
# fails loudly.
DECLARED_FIELD_COUNTS = {
    "HD": 7, "BS": 27, "AS": 17, "RS": 39, "CR": 45, "GS": 38, "SS": 7,
    "CD": 8, "TS": 4,
}
