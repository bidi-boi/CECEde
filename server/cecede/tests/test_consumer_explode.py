"""Step 6: record explosion, including the spec's Atul/Veena joint fixture."""

from cecede.consumer.explode import CoApplicant, SourceRecord, explode
from cecede.consumer.segments import (
    AccountSegment,
    AddressSegment,
    ConsumerRecord,
    NameSegment,
)


def make_source(ownership="1", co_applicants=None) -> SourceRecord:
    record = ConsumerRecord(
        name=NameSegment(name_field1="ATUL PATEL", date_of_birth="15051980", gender="2"),
        addresses=[AddressSegment(line1="12 MG ROAD", state_code="27", pin_code="411001")],
        account=AccountSegment(
            reporting_member_code="NBFC00001",
            member_short_name="TESTBANK",
            account_number="LOAN123456",
            account_type="02",
            ownership_indicator=ownership,
            date_opened="10012020",
            high_credit="2500000",
            current_balance="1800000",
            days_past_due="0",
        ),
    )
    return SourceRecord(record=record, co_applicants=co_applicants or [])


class TestPassThroughDefault:
    def test_flag_off_returns_rows_unchanged(self):
        sources = [make_source(), make_source()]
        result = explode(sources, needs_explosion=False)
        assert result == [sources[0].record, sources[1].record]

    def test_flag_off_ignores_attached_co_applicants(self):
        source = make_source(co_applicants=[
            CoApplicant(name=NameSegment(name_field1="VEENA PATEL"), role="4")
        ])
        result = explode([source])
        assert len(result) == 1
        assert result[0].account.ownership_indicator == "1"


class TestJointExplosion:
    """The spec's own example: Atul & Veena Patel on one joint account."""

    def make_joint(self):
        return make_source(co_applicants=[
            CoApplicant(
                name=NameSegment(name_field1="VEENA PATEL", date_of_birth="20081982", gender="1"),
                addresses=[AddressSegment(line1="12 MG ROAD", state_code="27", pin_code="411001")],
                role="4",
            )
        ])

    def test_two_records_both_marked_joint(self):
        atul, veena = explode([self.make_joint()], needs_explosion=True)
        assert atul.account.ownership_indicator == "4"
        assert veena.account.ownership_indicator == "4"

    def test_both_records_carry_the_same_tl_data(self):
        atul, veena = explode([self.make_joint()], needs_explosion=True)
        for attr in ("account_number", "account_type", "date_opened", "high_credit", "current_balance"):
            assert getattr(atul.account, attr) == getattr(veena.account, attr)

    def test_each_record_has_its_own_person_segments(self):
        atul, veena = explode([self.make_joint()], needs_explosion=True)
        assert atul.name.name_field1 == "ATUL PATEL"
        assert veena.name.name_field1 == "VEENA PATEL"
        assert veena.name.gender == "1"

    def test_records_are_independent_copies(self):
        atul, veena = explode([self.make_joint()], needs_explosion=True)
        atul.account.current_balance = "0"
        assert veena.account.current_balance == "1800000"


class TestOtherRoles:
    def test_guarantor_leaves_primary_individual(self):
        source = make_source(co_applicants=[
            CoApplicant(name=NameSegment(name_field1="SUNIL PATEL"), role="3")
        ])
        primary, guarantor = explode([source], needs_explosion=True)
        assert primary.account.ownership_indicator == "1"
        assert guarantor.account.ownership_indicator == "3"

    def test_authorised_user_role_is_set_verbatim(self):
        source = make_source(co_applicants=[
            CoApplicant(name=NameSegment(name_field1="RINA PATEL"), role="2")
        ])
        source.record.account.account_type = "10"
        primary, authorised = explode([source], needs_explosion=True)
        assert primary.account.ownership_indicator == "1"
        assert authorised.account.ownership_indicator == "2"

    def test_row_without_co_applicants_explodes_to_itself(self):
        result = explode([make_source()], needs_explosion=True)
        assert len(result) == 1
        assert result[0].account.ownership_indicator == "1"

    def test_multiple_facilities_stay_separate_records(self):
        sources = [make_source(), make_source()]
        sources[1].record.account.account_number = "LOAN999999"
        result = explode(sources, needs_explosion=True)
        assert len(result) == 2
        assert {r.account.account_number for r in result} == {"LOAN123456", "LOAN999999"}
