"""Step 5: record assembly and FIELD/SEGMENT/RECORD severity classification.

Includes the Section 8 reject-tier fixtures: initials-only name -> RECORD;
one bad address among valid ones -> SEGMENT with the record surviving;
invalid telephone extension -> FIELD with the segment surviving.
"""

from datetime import date

from cecede.consumer.assemble import (
    BatchResult,
    ValidationConfig,
    assemble_batch,
    assemble_record,
)
from cecede.consumer.segments import (
    AccountHistorySegment,
    AccountSegment,
    AddressSegment,
    ConsumerRecord,
    EmailSegment,
    Header,
    IdentificationSegment,
    NameSegment,
    TelephoneSegment,
)
from cecede.core.severity import Severity

FIELD = Severity.FIELD
SEGMENT = Severity.SEGMENT
RECORD = Severity.RECORD


def make_header() -> Header:
    return Header(
        reporting_member_id="MEMBER01",
        member_short_name="TESTBANK",
        date_reported="30062026",
        reporting_password="secret",
        authentication_method="L",
    )


def make_address(**overrides) -> AddressSegment:
    base = dict(line1="12 MG ROAD", line2="SHIVAJI NAGAR", line3="PUNE",
                state_code="27", pin_code="411001", address_category="02",
                residence_code="01")
    base.update(overrides)
    return AddressSegment(**base)


def make_record(**overrides) -> ConsumerRecord:
    record = ConsumerRecord(
        name=NameSegment(name_field1="AMIT KUMAR", date_of_birth="15051990", gender="2"),
        ids=[IdentificationSegment(id_type="01", id_number="ABCPX1234F")],
        telephones=[TelephoneSegment(telephone_number="9822098220", telephone_type="01")],
        emails=[EmailSegment(email_id="AMIT@EXAMPLE.COM")],
        addresses=[make_address()],
        account=AccountSegment(
            reporting_member_code="NBFC00001",
            member_short_name="TESTBANK",
            account_number="LOAN123456",
            account_type="05",
            ownership_indicator="1",
            date_opened="10012020",
            date_last_payment="01052026",
            date_reported="29062026",
            high_credit="500000",
            current_balance="250000",
            days_past_due="0",
            rate_of_interest="14.5",
            repayment_tenure="48",
            emi_amount="12000",
            payment_frequency="03",
            occupation_code="01",
            income="50000",
            net_gross_indicator="N",
            monthly_annual_indicator="M",
        ),
        history=[AccountHistorySegment(history_date="01052026",
                                       asset_classification_or_ndpd="STD",
                                       current_balance="250000")],
    )
    for key, value in overrides.items():
        setattr(record, key, value)
    return record


class TestAcceptedRecord:
    def test_fully_valid_record_has_no_issues(self):
        result = assemble_record(make_record(), make_header())
        assert result.issues == []
        assert not result.rejected

    def test_balance_sign_is_normalized(self):
        result = assemble_record(make_record(), make_header())
        assert result.record.account.current_balance == "250000+"
        assert result.record.history[0].current_balance == "250000+"

    def test_tl_date_reported_defaults_to_header(self):
        record = make_record()
        record.account.date_reported = None
        result = assemble_record(record, make_header())
        assert result.record.account.date_reported == "30062026"
        assert not result.rejected


class TestSeverityTiers:
    def test_record_tier_initials_only_name(self):
        record = make_record()
        record.name.name_field1 = "A. B."
        result = assemble_record(record, make_header())
        assert result.rejected
        assert any(i.code == "PN01_INITIALS_ONLY" and i.severity is RECORD for i in result.issues)

    def test_segment_tier_one_bad_address_among_valid(self):
        record = make_record()
        record.addresses = [make_address(), AddressSegment(line1="X"), make_address(line1="45 FC ROAD")]
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert len(result.record.addresses) == 2
        assert any(i.severity is SEGMENT and i.segment == "PA" for i in result.issues)

    def test_field_tier_invalid_telephone_extension(self):
        record = make_record()
        record.telephones[0].telephone_extension = "12-3"
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert len(result.record.telephones) == 1  # segment survives
        assert result.record.telephones[0].telephone_extension is None  # field dropped
        assert any(i.severity is FIELD and i.code == "PT02_EXTENSION_INVALID" for i in result.issues)


class TestStrictMode:
    def test_configurable_issue_stays_field_by_default(self):
        record = make_record()
        record.name.date_of_birth = "01012015"  # under 16 everywhere
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert result.record.name.date_of_birth is None  # dropped, record survives

    def test_strict_mode_upgrades_to_record(self):
        record = make_record()
        record.name.date_of_birth = "01012015"
        result = assemble_record(record, make_header(), ValidationConfig(strict_mode=True))
        assert result.rejected


class TestConditionalSegmentRequirements:
    def test_single_word_name_needs_pan_passport_or_uid(self):
        record = make_record()
        record.name.name_field1 = "AMIT S/O SUNIL"
        assert not assemble_record(record, make_header()).rejected

        record = make_record()
        record.name.name_field1 = "AMIT S/O SUNIL"
        record.ids = []
        result = assemble_record(record, make_header())
        assert result.rejected
        assert any(i.code == "ID_REQUIRED_SINGLE_WORD_NAME" for i in result.issues)

    def test_post_2007_account_needs_phone_or_strong_id(self):
        record = make_record()
        record.ids = []
        record.telephones = []
        result = assemble_record(record, make_header())
        assert result.rejected
        assert any(i.code == "ID_OR_PHONE_REQUIRED" for i in result.issues)

    def test_valid_phone_alone_satisfies_the_rule(self):
        record = make_record()
        record.ids = []
        assert not assemble_record(record, make_header()).rejected

    def test_duplicate_id_types_drop_the_later_entry(self):
        record = make_record()
        record.ids = [
            IdentificationSegment(id_type="01", id_number="ABCPX1234F"),
            IdentificationSegment(id_type="01", id_number="XYZPA9876B"),
        ]
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert len(result.record.ids) == 1
        assert any(i.code == "ID01_DUPLICATE_TYPE" and i.severity is SEGMENT for i in result.issues)


class TestTlCleanup:
    def test_ndpd_wins_over_asset_classification(self):
        record = make_record()
        record.account.days_past_due = "30"
        record.account.amount_overdue = "15000"
        record.account.asset_classification = "01"
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert result.record.account.asset_classification is None
        assert any(i.code == "TL26_NDPD_TAKES_PRECEDENCE" for i in result.issues)

    def test_date_closed_with_nonzero_balance_is_dropped(self):
        record = make_record()
        record.account.date_closed = "01062026"
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert result.record.account.date_closed is None
        assert any(i.code == "TL10_BALANCE_NOT_ZERO" for i in result.issues)

    def test_missing_required_tl_field_rejects_record(self):
        record = make_record()
        record.account.high_credit = None
        result = assemble_record(record, make_header())
        assert result.rejected


class TestHistoryCleanup:
    def test_duplicate_history_month_dropped(self):
        record = make_record()
        record.history = [
            AccountHistorySegment(history_date="15052026", asset_classification_or_ndpd="STD", current_balance="1000"),
            AccountHistorySegment(history_date="20052026", asset_classification_or_ndpd="STD", current_balance="2000"),
        ]
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert len(result.record.history) == 1
        assert result.record.history[0].history_date == "01052026"

    def test_history_high_credit_failure_is_record_level(self):
        record = make_record()
        record.history[0].high_credit = "12.5"
        result = assemble_record(record, make_header())
        assert result.rejected  # spec quirk: TH tag 04 is record-level


class TestAddressRequirements:
    def test_no_valid_address_rejects_record(self):
        record = make_record()
        record.addresses = [AddressSegment(line1="X")]
        result = assemble_record(record, make_header())
        assert result.rejected
        assert any(i.code == "PA_NONE_VALID" for i in result.issues)

    def test_sixth_address_is_dropped(self):
        record = make_record()
        record.addresses = [make_address() for _ in range(6)]
        result = assemble_record(record, make_header())
        assert not result.rejected
        assert len(result.record.addresses) == 5
        assert any(i.code == "PA_MAX_EXCEEDED" for i in result.issues)


class TestBatch:
    def test_bad_header_rejects_file(self):
        header = make_header()
        header.reporting_password = None
        result = assemble_batch([make_record()], header, today=date(2026, 7, 6))
        assert result.file_rejected

    def test_batch_processes_records_and_normalizes_header(self):
        header = make_header()
        header.authentication_method = "X"
        result: BatchResult = assemble_batch(
            [make_record(), make_record()], header, today=date(2026, 7, 6)
        )
        assert not result.file_rejected
        assert result.header.authentication_method == "L"
        assert len(result.accepted_records()) == 2
