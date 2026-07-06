"""UCRF consumer segment models and their byte-schema tables (spec Section 3).

Two things live here, deliberately side by side so they cannot drift apart:

* plain dataclasses holding one record's raw field values (always strings,
  exactly as they will appear on the wire — dates stay ``DDMMYYYY`` text;
  validators in later build steps interpret them), and
* ``SEGMENT_SPECS``, the transcription of Section 3's field tables into
  :class:`~cecede.core.tlv_codec.SegmentSpec`, which drives both validation
  metadata and the TLV serializer.

Unset fields are ``None``; a TLV field that is ``None`` is simply not emitted.
"""

from __future__ import annotations

from dataclasses import dataclass, field as dc_field

from cecede.core.tlv_codec import (
    CharType,
    FieldSpec,
    Framing,
    Requirement,
    SegmentSpec,
)

A = CharType.ALPHA
N = CharType.NUMERIC
D = CharType.DECIMAL
AN = CharType.ALPHANUMERIC
ANS = CharType.ALPHANUMERIC_SPACE
P = CharType.PRINTABLE
REQ = Requirement.REQUIRED
WA = Requirement.WHEN_AVAILABLE
SC = Requirement.SEE_COMMENTS

# Segments within a record MUST serialize in this exact order (spec Section 2).
RECORD_SEGMENT_ORDER = ("PN", "ID", "PT", "EC", "PA", "TL", "TH", "ES")

# SPEC INCONSISTENCY (build brief Section 3.8): the overview table caps TH at
# 35 entries per record, the TH detail section says 47 (H01..H47). Defaulting
# to the conservative overview value; change here if a bureau confirms 47.
TH_MAX_ENTRIES_PER_RECORD = 35

# SPEC AMBIGUITY (build brief Section 3.9): the ES segment is `ES02**` and the
# spec never defines the two end characters. Correct here if a real bureau
# test file shows otherwise — nothing else in the codebase spells this value.
ES_END_CHARACTERS = "00"


# --------------------------------------------------------------------------
# Dataclass models (raw string values, None = not supplied)
# --------------------------------------------------------------------------


@dataclass
class Header:
    """TUDF file header — fixed 146 bytes, exactly one per file."""

    reporting_member_id: str | None = None
    member_short_name: str | None = None
    cycle_id: str | None = None
    date_reported: str | None = None       # DDMMYYYY; data as-of date
    reporting_password: str | None = None
    authentication_method: str | None = None  # L / A; invalid resets to L
    future_use: str | None = None
    member_data: str | None = None


@dataclass
class NameSegment:
    """PN — required, exactly 1 per record. Tag 06 reserved (skipped)."""

    name_field1: str | None = None
    name_field2: str | None = None
    name_field3: str | None = None
    name_field4: str | None = None
    name_field5: str | None = None
    date_of_birth: str | None = None       # tag 07, DDMMYYYY
    gender: str | None = None              # tag 08: 1=Female 2=Male 3=Transgender


@dataclass
class IdentificationSegment:
    """ID — conditionally required, up to 8 per record, ID types unique."""

    id_type: str | None = None             # tag 01: 01=PAN .. 10=NREGA
    id_number: str | None = None           # tag 02
    issue_date: str | None = None          # tag 03, DDMMYYYY
    expiration_date: str | None = None     # tag 04, DDMMYYYY


@dataclass
class TelephoneSegment:
    """PT — conditionally required, up to 10 per record."""

    telephone_number: str | None = None    # tag 01
    telephone_extension: str | None = None  # tag 02
    telephone_type: str | None = None      # tag 03: 00/01/02/03


@dataclass
class EmailSegment:
    """EC — optional, up to 10 per record."""

    email_id: str | None = None            # tag 01


@dataclass
class AddressSegment:
    """PA — required, at least 1 valid of up to 5 per record."""

    line1: str | None = None
    line2: str | None = None
    line3: str | None = None
    line4: str | None = None
    line5: str | None = None
    state_code: str | None = None          # tag 06, Appendix B
    pin_code: str | None = None            # tag 07
    address_category: str | None = None    # tag 08: 01..05
    residence_code: str | None = None      # tag 09: 01=Owned 02=Rented


@dataclass
class AccountSegment:
    """TL — required, exactly 1 per record. Tags 06, 07, 23-25, 27-33 reserved."""

    reporting_member_code: str | None = None      # tag 01
    member_short_name: str | None = None          # tag 02
    account_number: str | None = None             # tag 03
    account_type: str | None = None               # tag 04, Appendix D
    ownership_indicator: str | None = None        # tag 05: 1..5
    date_opened: str | None = None                # tag 08
    date_last_payment: str | None = None          # tag 09
    date_closed: str | None = None                # tag 10
    date_reported: str | None = None              # tag 11
    high_credit: str | None = None                # tag 12
    current_balance: str | None = None            # tag 13, signed
    amount_overdue: str | None = None             # tag 14
    days_past_due: str | None = None              # tag 15
    old_reporting_member_code: str | None = None  # tag 16
    old_member_short_name: str | None = None      # tag 17
    old_account_number: str | None = None         # tag 18
    old_account_type: str | None = None           # tag 19
    old_ownership_indicator: str | None = None    # tag 20
    suit_filed_wilful_default: str | None = None  # tag 21
    credit_facility_status: str | None = None     # tag 22
    asset_classification: str | None = None       # tag 26: 01..05
    value_of_collateral: str | None = None        # tag 34
    type_of_collateral: str | None = None         # tag 35
    credit_limit_short: str | None = None         # tag 36
    credit_limit_long: str | None = None          # tag 37
    rate_of_interest: str | None = None           # tag 38
    repayment_tenure: str | None = None           # tag 39
    emi_amount: str | None = None                 # tag 40
    written_off_total: str | None = None          # tag 41
    written_off_principal: str | None = None      # tag 42
    settlement_amount: str | None = None          # tag 43
    payment_frequency: str | None = None          # tag 44
    actual_payment_amount: str | None = None      # tag 45
    occupation_code: str | None = None            # tag 46
    income: str | None = None                     # tag 47
    net_gross_indicator: str | None = None        # tag 48: G/N
    monthly_annual_indicator: str | None = None   # tag 49: M/A


@dataclass
class AccountHistorySegment:
    """TH — optional (initial backfill only), capped per TH_MAX_ENTRIES_PER_RECORD."""

    history_date: str | None = None               # tag 01, day always 01
    asset_classification_or_ndpd: str | None = None  # tag 02: STD/SUB/DBT/LSS/SMA or ###
    amount_overdue: str | None = None             # tag 03
    high_credit: str | None = None                # tag 04
    credit_limit: str | None = None               # tag 05, only if TL type = 10
    cash_limit: str | None = None                 # tag 06, only if TL type = 10
    current_balance: str | None = None            # tag 07, signed
    date_last_payment: str | None = None          # tag 08
    actual_payment_amount: str | None = None      # tag 09


@dataclass
class ConsumerRecord:
    """One borrower-account-role: the PN..ES segment set (spec Section 2)."""

    name: NameSegment = dc_field(default_factory=NameSegment)
    ids: list[IdentificationSegment] = dc_field(default_factory=list)
    telephones: list[TelephoneSegment] = dc_field(default_factory=list)
    emails: list[EmailSegment] = dc_field(default_factory=list)
    addresses: list[AddressSegment] = dc_field(default_factory=list)
    account: AccountSegment = dc_field(default_factory=AccountSegment)
    history: list[AccountHistorySegment] = dc_field(default_factory=list)


# --------------------------------------------------------------------------
# Byte-schema tables (spec Section 3, transcribed verbatim)
# --------------------------------------------------------------------------

HEADER_SPEC = SegmentSpec(
    name="HEADER",
    framing=Framing.FIXED,
    max_bytes_declared=146,
    tag_value_literal="TUDF",
    fields=(
        FieldSpec(None, "segment_tag", A, 4, True, REQ),
        FieldSpec(None, "version", N, 2, True, REQ),
        FieldSpec(None, "reporting_member_id", P, 30, True, REQ),
        FieldSpec(None, "member_short_name", ANS, 16, True, REQ),
        FieldSpec(None, "cycle_id", AN, 2, True, SC),
        FieldSpec(None, "date_reported", N, 8, True, REQ),
        FieldSpec(None, "reporting_password", P, 30, True, REQ),
        FieldSpec(None, "authentication_method", A, 1, True, REQ),
        FieldSpec(None, "future_use", P, 5, True, SC),
        FieldSpec(None, "member_data", P, 48, True, SC),
    ),
)

PN_SPEC = SegmentSpec(
    name="PN",
    framing=Framing.TLV,
    max_bytes_declared=174,
    max_per_record=1,
    tag_value_literal="N01",
    fields=(
        FieldSpec("PN", "segment_tag", AN, 3, True, REQ),
        FieldSpec("01", "name_field1", P, 26, False, REQ),
        FieldSpec("02", "name_field2", P, 26, False, SC),
        FieldSpec("03", "name_field3", P, 26, False, SC),
        FieldSpec("04", "name_field4", P, 26, False, SC),
        FieldSpec("05", "name_field5", P, 26, False, SC),
        # tag 06 reserved — intentionally absent
        FieldSpec("07", "date_of_birth", N, 8, True, SC),
        FieldSpec("08", "gender", N, 1, True, SC),
    ),
)

ID_SPEC = SegmentSpec(
    name="ID",
    framing=Framing.TLV,
    max_bytes_declared=71,
    max_per_record=8,
    tag_value_prefix="I",
    fields=(
        FieldSpec("ID", "segment_tag", A, 3, True, REQ),
        FieldSpec("01", "id_type", N, 2, True, REQ),
        FieldSpec("02", "id_number", P, 30, False, SC),
        FieldSpec("03", "issue_date", N, 8, True, WA),
        FieldSpec("04", "expiration_date", N, 8, True, WA),
    ),
)

PT_SPEC = SegmentSpec(
    name="PT",
    framing=Framing.TLV,
    # SPEC INCONSISTENCY: the overview table says 28 bytes max, but Section
    # 3.4's own field lengths (F3 + V20 + V10 + F2, TLV-framed) sum to 51.
    # Declared value kept verbatim; max_bytes_computed() exposes the real sum.
    max_bytes_declared=28,
    max_per_record=10,
    tag_value_prefix="T",
    fields=(
        FieldSpec("PT", "segment_tag", N, 3, True, REQ),
        FieldSpec("01", "telephone_number", P, 20, False, REQ),
        FieldSpec("02", "telephone_extension", AN, 10, False, WA),
        FieldSpec("03", "telephone_type", P, 2, True, SC),
    ),
)

EC_SPEC = SegmentSpec(
    name="EC",
    framing=Framing.TLV,
    max_bytes_declared=81,
    max_per_record=10,
    tag_value_prefix="C",
    fields=(
        FieldSpec("EC", "segment_tag", A, 3, True, REQ),
        FieldSpec("01", "email_id", P, 70, False, WA),
    ),
)

PA_SPEC = SegmentSpec(
    name="PA",
    framing=Framing.TLV,
    max_bytes_declared=259,
    max_per_record=5,
    tag_value_prefix="A",
    fields=(
        FieldSpec("PA", "segment_tag", AN, 3, True, REQ),
        FieldSpec("01", "line1", P, 40, False, REQ),
        FieldSpec("02", "line2", P, 40, False, SC),
        FieldSpec("03", "line3", P, 40, False, SC),
        FieldSpec("04", "line4", P, 40, False, SC),
        FieldSpec("05", "line5", P, 40, False, SC),
        FieldSpec("06", "state_code", N, 2, True, SC),
        FieldSpec("07", "pin_code", P, 10, False, SC),
        FieldSpec("08", "address_category", N, 2, True, SC),
        FieldSpec("09", "residence_code", N, 2, True, WA),
    ),
)

TL_SPEC = SegmentSpec(
    name="TL",
    framing=Framing.TLV,
    # SPEC INCONSISTENCY: overview says 433; Section 3.7's field lengths sum
    # to 430 (the spec's own value subtotal says 281 where its listed lengths
    # add to 278). Declared value kept verbatim.
    max_bytes_declared=433,
    max_per_record=1,
    tag_value_literal="T001",
    fields=(
        FieldSpec("TL", "segment_tag", AN, 4, True, REQ),
        FieldSpec("01", "reporting_member_code", AN, 10, True, REQ),
        FieldSpec("02", "member_short_name", ANS, 16, False, REQ),
        FieldSpec("03", "account_number", P, 25, False, REQ),
        FieldSpec("04", "account_type", N, 2, True, REQ),
        FieldSpec("05", "ownership_indicator", N, 1, True, REQ),
        # tags 06, 07 reserved
        FieldSpec("08", "date_opened", N, 8, True, REQ),
        FieldSpec("09", "date_last_payment", N, 8, True, WA),
        FieldSpec("10", "date_closed", N, 8, True, WA),
        FieldSpec("11", "date_reported", N, 8, True, SC),
        FieldSpec("12", "high_credit", N, 9, False, REQ),
        FieldSpec("13", "current_balance", N, 10, False, REQ, signed=True),
        FieldSpec("14", "amount_overdue", N, 9, False, WA),
        FieldSpec("15", "days_past_due", N, 3, False, SC),
        FieldSpec("16", "old_reporting_member_code", AN, 10, True, WA),
        FieldSpec("17", "old_member_short_name", ANS, 16, False, WA),
        FieldSpec("18", "old_account_number", P, 25, False, WA),
        FieldSpec("19", "old_account_type", N, 2, True, WA),
        FieldSpec("20", "old_ownership_indicator", N, 1, True, WA),
        FieldSpec("21", "suit_filed_wilful_default", N, 2, True, WA),
        FieldSpec("22", "credit_facility_status", N, 2, True, WA),
        # tags 23-25 reserved
        FieldSpec("26", "asset_classification", N, 2, True, SC),
        # tags 27-33 reserved
        FieldSpec("34", "value_of_collateral", N, 9, False, WA),
        FieldSpec("35", "type_of_collateral", N, 2, True, WA),
        FieldSpec("36", "credit_limit_short", N, 6, False, SC),
        FieldSpec("37", "credit_limit_long", N, 9, False, SC),
        FieldSpec("38", "rate_of_interest", D, 8, False, WA),
        FieldSpec("39", "repayment_tenure", N, 3, False, WA),
        FieldSpec("40", "emi_amount", N, 9, False, SC),
        FieldSpec("41", "written_off_total", N, 9, False, SC),
        FieldSpec("42", "written_off_principal", N, 9, False, SC),
        FieldSpec("43", "settlement_amount", N, 9, False, SC),
        FieldSpec("44", "payment_frequency", N, 2, True, WA),
        FieldSpec("45", "actual_payment_amount", N, 9, False, WA),
        FieldSpec("46", "occupation_code", N, 2, True, WA),
        FieldSpec("47", "income", N, 9, False, WA),
        FieldSpec("48", "net_gross_indicator", A, 1, True, WA),
        FieldSpec("49", "monthly_annual_indicator", A, 1, True, WA),
    ),
)

TH_SPEC = SegmentSpec(
    name="TH",
    framing=Framing.TLV,
    max_bytes_declared=117,
    max_per_record=TH_MAX_ENTRIES_PER_RECORD,
    tag_value_prefix="H",
    fields=(
        FieldSpec("TH", "segment_tag", AN, 3, True, REQ),
        FieldSpec("01", "history_date", N, 8, True, REQ),
        FieldSpec("02", "asset_classification_or_ndpd", P, 3, True, REQ),
        FieldSpec("03", "amount_overdue", N, 9, False, WA),
        FieldSpec("04", "high_credit", N, 9, False, WA),
        FieldSpec("05", "credit_limit", N, 9, False, SC),
        FieldSpec("06", "cash_limit", N, 9, False, SC),
        FieldSpec("07", "current_balance", N, 10, False, REQ, signed=True),
        FieldSpec("08", "date_last_payment", N, 8, True, WA),
        FieldSpec("09", "actual_payment_amount", N, 9, False, WA),
    ),
)

ES_SPEC = SegmentSpec(
    name="ES",
    framing=Framing.FIXED,
    max_bytes_declared=6,
    tag_value_literal="ES02" + ES_END_CHARACTERS,
    fields=(FieldSpec(None, "end_segment", AN, 6, True, REQ),),
)

TRAILER_SPEC = SegmentSpec(
    name="TRLR",
    framing=Framing.FIXED,
    max_bytes_declared=4,
    tag_value_literal="TRLR",
    fields=(FieldSpec(None, "trailer_segment", A, 4, True, REQ),),
)

SEGMENT_SPECS: dict[str, SegmentSpec] = {
    spec.name: spec
    for spec in (
        HEADER_SPEC,
        PN_SPEC,
        ID_SPEC,
        PT_SPEC,
        EC_SPEC,
        PA_SPEC,
        TL_SPEC,
        TH_SPEC,
        ES_SPEC,
        TRAILER_SPEC,
    )
}

# TL tags reserved in the spec — must never appear in TL_SPEC nor in output.
TL_RESERVED_TAGS = frozenset({"06", "07", "23", "24", "25", "27", "28", "29", "30", "31", "32", "33"})
PN_RESERVED_TAGS = frozenset({"06"})
