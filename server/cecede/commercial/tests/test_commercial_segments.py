"""Phase 2 step 2: commercial segment schemas vs the brief and the real sample.

Two kinds of tests:

* schema-shape tests pinning the Section 4 field tables (counts, types,
  requirements, the flagged verbatim oddities), and
* golden decodes of the sample fixture. Only the sample's schema-conformant
  lines are asserted semantically; the sample's own dirt (mid-line field
  drops, extra delimiters, malformed dates, placeholder PANs) is pinned as
  observed reality in TestSampleDirt, NOT resolved.
"""

from pathlib import Path

import pytest

from cecede.commercial import segments as seg
from cecede.commercial import validators as v
from cecede.core import delimited_codec as codec
from cecede.core.delimited_codec import FieldType, Requirement
from cecede.core.severity import Severity

FIXTURE = Path(__file__).resolve().parents[4] / "fixtures" / "commercial_sample.txt"


def decoded_fixture():
    return codec.decode_file(FIXTURE.read_bytes(), seg.SEGMENT_SPECS)


class TestSchemaShape:
    @pytest.mark.parametrize("identifier,count", sorted(seg.DECLARED_FIELD_COUNTS.items()))
    def test_field_counts_match_the_brief(self, identifier, count):
        assert len(seg.SEGMENT_SPECS[identifier].fields) == count

    def test_exactly_the_nine_table_1_segments(self):
        assert set(seg.SEGMENT_SPECS) == {
            "HD", "BS", "AS", "RS", "CR", "GS", "SS", "CD", "TS",
        }

    @pytest.mark.parametrize("identifier", sorted(seg.DECLARED_FIELD_COUNTS))
    def test_field_one_is_the_identifier(self, identifier):
        spec = seg.SEGMENT_SPECS[identifier]
        first = spec.fields[0]
        assert first.name == "segment_identifier"
        assert first.length == 2
        assert first.requirement is Requirement.REQUIRED
        assert spec.identifier == identifier

    @pytest.mark.parametrize("identifier", sorted(seg.DECLARED_FIELD_COUNTS))
    def test_field_names_unique_within_segment(self, identifier):
        names = [f.name for f in seg.SEGMENT_SPECS[identifier].fields]
        assert len(names) == len(set(names))

    def test_all_date_fields_are_eight_long(self):
        for spec in seg.SEGMENT_SPECS.values():
            for f in spec.fields:
                if f.field_type is FieldType.DATE:
                    assert f.length == 8, f"{spec.identifier}.{f.name}"

    def test_pinned_gs_guarantee_invocation_date_is_text_58(self):
        # SOURCE VERBATIM: the source types GS.37 Text/58 despite the "Date"
        # name. Transcribed as printed; this test pins the discrepancy so a
        # silent "correction" to Date/8 fails loudly.
        f = seg.GS_SPEC.fields[36]
        assert f.name == "guarantee_invocation_date"
        assert f.field_type is FieldType.TEXT
        assert f.length == 58

    def test_cd_field_table(self):
        # §7.8 verbatim: five Required fields, one conditional date (single
        # cheque dishonoured only), a Required reason code, and a filler.
        spec = seg.CD_SPEC
        assert [f.name for f in spec.fields] == [
            "segment_identifier", "date_of_dishonour", "amount",
            "instrument_cheque_number", "number_of_times_dishonoured",
            "cheque_issue_date", "reason_for_dishonour", "filler",
        ]
        assert spec.fields[1].field_type is FieldType.DATE
        assert spec.fields[2].field_type is FieldType.NUMERIC
        assert spec.fields[2].length == 20
        assert spec.fields[5].requirement is Requirement.CONDITIONAL
        assert spec.fields[6].requirement is Requirement.REQUIRED
        assert spec.fields[7].length == 18

    def test_cd_line_decodes(self):
        # No CD in the sample fixture (unexercised path built from spec
        # text alone) — decode a spec-conformant hand-written line instead.
        values = codec.decode_segment(
            seg.CD_SPEC, "CD|15012025|500000|123456|1|10012025|01|"
        )
        assert values == {
            "segment_identifier": "CD",
            "date_of_dishonour": "15012025",
            "amount": "500000",
            "instrument_cheque_number": "123456",
            "number_of_times_dishonoured": "1",
            "cheque_issue_date": "10012025",
            "reason_for_dishonour": "01",
            "filler": None,
        }

    def test_pinned_gs_38_is_udyam_not_ckyc(self):
        # SOURCE FLAG: the source's name column says "CKYC", its description
        # says "Udyam Registration Number"; transcribed under the
        # description's name (GS already has a ckyc at field 23).
        assert seg.GS_SPEC.field_number("udyam_registration_number") == 38
        assert seg.GS_SPEC.field_number("ckyc") == 23

    def test_cd_pinned_verbatim_against_source_7_8(self):
        # Built from spec text alone — the sample has zero CD coverage, and
        # that absence must not read as "optional to implement" (emit brief,
        # open item 4). Every column of the Section 7.8 table is pinned.
        assert [
            (f.name, f.field_type, f.length, f.requirement)
            for f in seg.CD_SPEC.fields
        ] == [
            ("segment_identifier", FieldType.TEXT, 2, Requirement.REQUIRED),
            ("date_of_dishonour", FieldType.DATE, 8, Requirement.REQUIRED),
            ("amount", FieldType.NUMERIC, 20, Requirement.REQUIRED),
            ("instrument_cheque_number", FieldType.TEXT, 30, Requirement.REQUIRED),
            ("number_of_times_dishonoured", FieldType.NUMERIC, 10, Requirement.REQUIRED),
            # "To be provided only in case of single cheque dishonoured"
            ("cheque_issue_date", FieldType.DATE, 8, Requirement.CONDITIONAL),
            ("reason_for_dishonour", FieldType.TEXT, 2, Requirement.REQUIRED),
            ("filler", FieldType.TEXT, 18, Requirement.WHEN_AVAILABLE),
        ]
        assert seg.CD_SPEC.field_number("reason_for_dishonour") == 7

    def test_key_field_numbers_match_the_brief_tables(self):
        # Spot-pin the positions the validators and clusters will address.
        assert seg.BS_SPEC.field_number("legal_constitution") == 13
        assert seg.BS_SPEC.field_number("business_category") == 14
        assert seg.BS_SPEC.field_number("business_industry_type") == 15
        assert seg.AS_SPEC.field_number("location_type") == 2
        assert seg.AS_SPEC.field_number("email_id") == 16
        assert seg.RS_SPEC.field_number("related_type") == 3
        assert seg.RS_SPEC.field_number("relationship") == 4
        assert seg.RS_SPEC.field_number("pan") == 14
        assert seg.RS_SPEC.field_number("ration_card_no") == 19
        assert seg.CR_SPEC.field_number("credit_type") == 7
        assert seg.CR_SPEC.field_number("asset_classification_dpd") == 15
        assert seg.CR_SPEC.field_number("account_status") == 26
        assert seg.CR_SPEC.field_number("wilful_default_status") == 35
        assert seg.CR_SPEC.field_number("suit_filed_status") == 37


class TestGoldenSampleDecodes:
    """Semantic decodes of the sample's schema-conformant lines."""

    def test_whole_sample_decodes_against_the_schemas(self):
        identifiers = [identifier for identifier, _ in decoded_fixture()]
        assert identifiers == [
            "HD",
            "BS", "AS", "RS", "RS", "CR", "GS", "GS", "SS",
            "BS", "AS", "RS", "RS", "CR", "GS", "GS", "GS", "SS",
            "TS",
        ]

    def test_header(self):
        _, hd = decoded_fixture()[0]
        assert hd["member_id"] == "MemberID"
        assert hd["date_of_creation_and_certification"] == "28032026"
        assert hd["reporting_cycle_date"] == "28022026"
        assert hd["information_type"] == "01"

    def test_borrower_one_new_hotel(self):
        _, bs = decoded_fixture()[1]
        assert bs["member_branch_code"] == "Guruvayur"
        assert bs["borrower_name"] == "New Hotel"
        assert bs["pan"] == "AABBCCDDEE"           # the brief's placeholder-PAN anomaly
        assert bs["legal_constitution"] == "40"    # Partnership
        assert bs["business_category"] == "07"     # Others
        assert bs["business_industry_type"] == "11"  # Others
        assert bs["class_of_activity_1"] == "1"

    def test_borrower_two_noble_company(self):
        _, bs = decoded_fixture()[9]
        assert bs["borrower_name"] == "Noble Company"
        # The brief flags this pair for bureau confirmation: Legal
        # Constitution '11' (Private Limited) alongside a CIN-shaped value.
        assert bs["legal_constitution"] == "11"
        assert bs["cin"] == "U85110KL2013PTC035786"

    def test_address_segment(self):
        _, as_ = decoded_fixture()[2]
        assert as_["location_type"] == "01"        # Registered Office
        assert as_["office_duns_number"] == "999999999"
        assert as_["address_line1"] == "EAST NADA, GURUVAYUR"
        assert as_["city_town"] == "GURUVAYUR"
        assert as_["district"] == "THRISSUR"
        assert as_["state_ut"] == "17"
        assert as_["pin_code"] == "680101"
        assert as_["country"] == "079"
        assert as_["mobile_numbers"] == "9847036687"

    def test_relationship_raju(self):
        _, rs = decoded_fixture()[3]
        assert rs["related_type"] == "2"           # Resident Individual
        assert rs["relationship"] == "30"          # Partner — consistent with BS's LC 40
        assert rs["individual_name_prefix"] == "Mr"
        assert rs["full_name"] == "RAJU"
        assert rs["gender"] == "01"
        assert rs["date_of_birth"] == "010123446"  # 9 chars, preserved verbatim
        assert rs["pan"] == "AADPH8049Q"
        assert rs["voter_id"] == "KL/09/065/0128"
        assert rs["uid"] == "863961514350"
        assert rs["address_line1"] == "GURUVAYUR"
        assert rs["state_ut"] == "17"
        assert rs["pin_code"] == "680101"
        assert rs["mobile_numbers"] == "99999999"

    def test_credit_facility_two_is_fully_aligned(self):
        # Line 14 carries all 45 CR fields and is the schema-conformant CR.
        _, cr = decoded_fixture()[13]
        assert cr["account_number"] == "001117"
        assert cr["sanction_date"] == "010145378"   # 9 chars — the flagged anomaly
        assert cr["sanctioned_amount"] == "2000000"
        assert cr["currency_code"] == "INR"
        assert cr["credit_type"] == "9002"          # Property Loan
        assert cr["repayment_frequency"] == "01"    # Monthly
        assert cr["drawing_power"] == "2500000"
        assert cr["current_balance"] == "83761"
        assert cr["loan_expiry_date"] == "010146839"  # 9 chars
        assert cr["asset_classification_dpd"] == "0001"  # Standard
        assert cr["amount_overdue"] == "0"
        assert cr["high_credit"] == "900000"
        assert cr["installment_amount"] == "85500"
        assert cr["last_repaid_amount"] == "85500"
        assert cr["account_status"] == "01"         # Open
        assert cr["account_status_date"] == "010145731"  # 9 chars
        assert cr["security_coverage"] == "01"
        assert cr["guarantee_coverage"] == "01"
        assert cr["wilful_default_status"] == "0"
        assert cr["suit_filed_status"] == "00"

    def test_guarantor_line_15_is_fully_aligned(self):
        # Of the five GS lines, only line 15 matches the 38-field table —
        # see TestSampleDirt for the other four.
        _, gs = decoded_fixture()[14]
        assert gs["guarantor_type"] == "2"
        assert gs["full_name"] == "SATHI"
        assert gs["date_of_birth"] == "010127539"   # 9 chars
        assert gs["pan"] == "BEDPS2732F"
        assert gs["uid"] == "494301674757"
        assert gs["address_line1"] == "CHAVAKKAD"
        assert gs["city_town"] == "GURUVAYUR"
        assert gs["district"] == "THRISSUR"
        assert gs["state_ut"] == "17"
        assert gs["pin_code"] == "679561"
        assert gs["country"] == "079"
        assert gs["mobile_numbers"] == "9567078825"

    def test_security_segments(self):
        _, ss1 = decoded_fixture()[8]
        _, ss2 = decoded_fixture()[17]
        assert ss1["value_of_security"] == "15000000"
        assert ss1["security_type"] == "007"        # Land & Buildings
        assert ss1["security_classification"] == "01"  # Primary - First Charge
        assert ss1["date_of_valuation"] == "010145422"  # 9 chars
        assert ss2["value_of_security"] == "10000000"
        assert ss2["date_of_valuation"] == "010145361"  # 9 chars

    def test_trailer_counts_match_the_file(self):
        identifiers, ts = [i for i, _ in decoded_fixture()], decoded_fixture()[18][1]
        assert ts["number_of_borrower_segments"] == "2" == str(identifiers.count("BS"))
        assert ts["number_of_credit_facility_segments"] == "2" == str(identifiers.count("CR"))


class TestSampleDirt:
    """Everything wrong with the real sample, pinned as observed — not resolved.

    Decoding is strictly positional; when a member drops fields mid-line or
    inserts an extra delimiter, downstream values land in the wrong slots and
    it is the VALIDATORS' job to flag the fallout. Likewise the sample's
    malformed dates and placeholder PANs fail the same generic field rules
    any other bad value would — nothing here is special-cased. These pins
    exist so that nobody "fixes" the parser or the rules to paper over
    dirty data, and so a change in what gets flagged fails loudly.
    """

    def test_credit_facility_one_dropped_the_bucket_block(self):
        # Line 6 (41 tokens vs 45 fields + trailing) omits five fields
        # somewhere before the status cluster: positionally, high-credit-
        # looking amounts land in the overdue buckets and the Required
        # account_status decodes as None.
        _, cr = decoded_fixture()[5]
        assert cr["account_number"] == "001358"
        assert cr["sanction_date"] == "010145443"   # 9 chars — the flagged anomaly
        assert cr["loan_expiry_date"] == "010146170"  # 9 chars
        assert cr["amount_overdue"] == "0"
        assert cr["overdue_bucket_1_30"] == "2558400"
        assert cr["overdue_bucket_180_plus"] == "010145731"  # date-shaped value in a bucket
        assert cr["account_status"] is None
        assert cr["wilful_default_status"] is None

    def test_first_borrower_guarantors_carry_an_extra_delimiter(self):
        # GS lines 7/8/16/17 have one extra blank field before the embedded
        # address block (line 15 does not), shifting the address one slot
        # right: the state field positionally receives the district text.
        _, gs = decoded_fixture()[6]
        assert gs["full_name"] == "RAJU"
        assert gs["pan"] == "AADPH8049Q"            # fields up to UID align fine
        assert gs["address_line1"] is None
        assert gs["address_line2"] == "GURUVAYUR"
        assert gs["state_ut"] == "THRISSUR"         # the shift, made visible
        assert gs["telephone_area_code"] == "9847065387"

    def test_relationship_gopi_dropped_seven_mid_line_fields(self):
        # RS line 5 (33 tokens) jumps straight from UID to the address text:
        # fields 19-25 are missing, so address lines land in the ID block.
        _, rs = decoded_fixture()[4]
        assert rs["full_name"] == "GOPI"
        assert rs["uid"] == "434056968690"
        assert rs["ration_card_no"] == "IIIG NIVAS"  # address text in an ID slot
        assert rs["address_line1"] == "079"
        assert rs["address_line2"] == "9947783278"

    # -- malformed field values, all caught by the generic field rules --

    @staticmethod
    def all_date_issues():
        issues = []
        for identifier, values in decoded_fixture():
            spec = seg.SEGMENT_SPECS[identifier]
            for issue in v.validate_segment_dates(spec, values):
                issues.append((issue, values))
        return issues

    def test_the_complete_date_failure_set_is_pinned(self):
        # Every date failure in the file, exactly. Most are the file-wide
        # 9-char date values (both CR facility dates, the aligned CR's
        # status date, both SS valuation dates, and every RS/GS date of
        # birth); the odd one out is CR line 6's field shift landing the
        # 2-char account status '01' in the status-DATE slot.
        failures = {
            (i.segment, i.field_tag, vals[_field_name(i)])
            for i, vals in self.all_date_issues()
            if i.code.endswith("_DATE_LENGTH")
        }
        assert failures == {
            ("RS", "13", "010123446"),
            ("RS", "13", "010117944"),
            ("RS", "13", "010127539"),
            ("RS", "13", "010129736"),
            ("CR", "04", "010145443"),
            ("CR", "13", "010146170"),
            ("CR", "27", "01"),          # CR line 6 misalignment fallout
            ("CR", "04", "010145378"),
            ("CR", "13", "010146839"),
            ("CR", "27", "010145731"),
            ("GS", "12", "010123446"),
            ("GS", "12", "010120500"),
            ("GS", "12", "010127539"),
            ("GS", "12", "010131197"),
            ("GS", "12", "010118552"),
            ("SS", "06", "010145422"),
            ("SS", "06", "010145361"),
        }

    def test_date_rejections_are_record_severity_with_length_messages(self):
        for issue, values in self.all_date_issues():
            assert issue.severity is Severity.RECORD
            if issue.code.endswith("_DATE_LENGTH"):
                value = values[_field_name(issue)]
                assert f"{len(value)} characters" in issue.message

    def test_header_dates_are_clean(self):
        _, hd = decoded_fixture()[0]
        assert v.validate_segment_dates(seg.HD_SPEC, hd) == []

    def test_placeholder_pans_fail_and_real_pans_pass(self):
        # Sweep every PAN-designated field (BS.8, RS.14, GS.13): exactly the
        # two BS placeholder values fail the format; the individual RS/GS
        # PANs are structurally fine.
        failing, passing = set(), set()
        for identifier, values in decoded_fixture():
            if identifier not in ("BS", "RS", "GS"):
                continue
            pan = values["pan"]
            if pan is None:
                continue
            spec = seg.SEGMENT_SPECS[identifier]
            issues = v.validate_pan(pan, identifier, spec.field_number("pan"))
            (failing if issues else passing).add((identifier, pan))
        assert failing == {("BS", "AABBCCDDEE"), ("BS", "AAB8CCDDEE")}
        assert ("RS", "AADPH8049Q") in passing
        assert ("GS", "BEDPS2732F") in passing


def _field_name(issue):
    spec = seg.SEGMENT_SPECS[issue.segment]
    return spec.fields[int(issue.field_tag) - 1].name
