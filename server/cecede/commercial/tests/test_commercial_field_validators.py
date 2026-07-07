"""Phase 2 step 3: confirmed-catalogue validators + the date-format rule.

Includes the brief's REQUIRED regression test (Section 8): every date-shaped
CR/SS field in the real sample is 9 characters against the spec's 8, and the
validator must reject each with a specific length-mismatch message — no
silent truncation, no crash, and no editing the fixture to make it pass.
"""

from pathlib import Path

import pytest

from cecede.commercial import reference_data as rd
from cecede.commercial import segments as seg
from cecede.commercial import validators as v
from cecede.core import delimited_codec as codec
from cecede.core.severity import Severity

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample_submission.txt"


class TestReferenceData:
    @pytest.mark.parametrize(
        "loader,count",
        [
            (rd.legal_constitutions, 11),
            (rd.business_categories, 7),
            (rd.industry_types, 11),
            (rd.location_types, 6),
            (rd.relationship_types, 14),
        ],
    )
    def test_catalogue_sizes_match_the_brief(self, loader, count):
        assert len(loader()) == count

    def test_spot_values(self):
        assert rd.legal_constitutions()["40"] == "Partnership"
        assert rd.legal_constitutions()["85"] == "Self Help Group"
        assert rd.business_categories()["07"] == "Others"
        assert rd.industry_types()["06"] == "Service Provider"
        assert rd.location_types()["01"] == "Registered Office"
        assert rd.relationship_types()["30"] == "Partner"
        assert rd.relationship_types()["70"] == "Karta (HUF)"


class TestConfirmedCatalogueValidators:
    @pytest.mark.parametrize(
        "validate,valid,invalid,expected_code",
        [
            (v.validate_legal_constitution, "40", "13", "BS13_INVALID_CODE"),
            (v.validate_business_category, "01", "08", "BS14_INVALID_CODE"),
            (v.validate_industry_type, "11", "12", "BS15_INVALID_CODE"),
            (v.validate_location_type, "06", "07", "AS02_INVALID_CODE"),
            (v.validate_relationship_type, "53", "13", "RS04_INVALID_CODE"),
        ],
    )
    def test_valid_invalid_and_missing(self, validate, valid, invalid, expected_code):
        assert validate(valid) == []
        assert validate(None) == []
        issues = validate(invalid)
        assert len(issues) == 1
        assert issues[0].code == expected_code
        assert issues[0].severity is Severity.FIELD
        assert issues[0].field_tag == expected_code[2:4]

    def test_position_overrides_for_shared_catalogues(self):
        # Business Category/Industry Type also appear in RS and GS.
        issues = v.validate_business_category("99", segment="RS", field_number=6)
        assert issues[0].code == "RS06_INVALID_CODE"
        issues = v.validate_industry_type("99", segment="GS", field_number=5)
        assert issues[0].code == "GS05_INVALID_CODE"


class TestDateFormat:
    def test_valid_date_passes(self):
        assert v.validate_date_format("28032026", "HD", 4) == []

    def test_none_passes(self):
        assert v.validate_date_format(None, "CR", 4) == []

    def test_nine_characters_rejected_with_length_message(self):
        issues = v.validate_date_format("010145443", "CR", 4)
        assert len(issues) == 1
        assert issues[0].severity is Severity.RECORD
        assert issues[0].code == "CR04_DATE_LENGTH"
        assert "9 characters" in issues[0].message
        assert "8 digits" in issues[0].message

    def test_seven_characters_rejected_with_length_message(self):
        issues = v.validate_date_format("1012026", "HD", 5)
        assert issues[0].code == "HD05_DATE_LENGTH"

    def test_non_digits_rejected(self):
        issues = v.validate_date_format("3102ABCD", "BS", 7)
        assert issues[0].code == "BS07_NOT_A_DATE"
        assert issues[0].severity is Severity.RECORD

    def test_impossible_calendar_date_rejected(self):
        issues = v.validate_date_format("31022026", "CR", 13)
        assert issues[0].code == "CR13_NOT_A_DATE"


class TestSampleDateAnomalyRegression:
    """The brief Section 8 required test, built over the untouched fixture."""

    @staticmethod
    def all_date_issues():
        issues = []
        for identifier, values in codec.decode_file(
            FIXTURE.read_bytes(), seg.SEGMENT_SPECS
        ):
            spec = seg.SEGMENT_SPECS[identifier]
            for issue in v.validate_segment_dates(spec, values):
                issues.append((issue, values))
        return issues

    def test_every_brief_named_anomaly_is_rejected_for_length(self):
        # Both facility dates on both CRs, the status date on the aligned
        # CR, and both SS valuation dates — all 9 characters, all rejected
        # with the length-specific code, never truncated or crashed on.
        rejected = {
            (i.segment, i.field_tag, vals[_field_name(i)])
            for i, vals in self.all_date_issues()
            if i.code.endswith("_DATE_LENGTH")
        }
        assert ("CR", "04", "010145443") in rejected
        assert ("CR", "04", "010145378") in rejected
        assert ("CR", "13", "010146170") in rejected
        assert ("CR", "13", "010146839") in rejected
        assert ("CR", "27", "010145731") in rejected
        assert ("SS", "06", "010145422") in rejected
        assert ("SS", "06", "010145361") in rejected

    def test_rejections_are_record_severity_with_the_length_message(self):
        for issue, values in self.all_date_issues():
            assert issue.severity is Severity.RECORD
            if issue.code.endswith("_DATE_LENGTH"):
                value = values[_field_name(issue)]
                assert f"{len(value)} characters" in issue.message

    def test_the_complete_length_failure_set_is_pinned(self):
        # Every date-length failure in the file, exactly. Besides the
        # 9-char leading-'01' anomaly (which also affects the RS/GS dates
        # of birth, not just the CR/SS fields the brief enumerates), CR
        # line 6's pinned mid-line field drop lands the 2-char account
        # status '01' in the status-DATE slot — misalignment fallout the
        # validator is supposed to surface, not a new rule.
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

    def test_header_dates_are_clean(self):
        # HD's own dates in the same file are correctly 8 digits.
        _, hd = codec.decode_file(FIXTURE.read_bytes(), seg.SEGMENT_SPECS)[0]
        assert v.validate_segment_dates(seg.HD_SPEC, hd) == []


def _field_name(issue):
    spec = seg.SEGMENT_SPECS[issue.segment]
    return spec.fields[int(issue.field_tag) - 1].name


class TestUnreadCatalogueStubs:
    """Explicit TODOs: unread catalogues raise, they never silently pass."""

    @pytest.mark.parametrize(
        "stub",
        [
            v.validate_state_ut,
            v.validate_currency_code,
            v.validate_credit_type,
            v.validate_asset_classification_dpd,
            v.validate_account_status,
            v.validate_suit_filed_status,
            v.validate_transaction_type_code,
            v.validate_security_type,
            v.validate_security_classification,
            v.validate_country_code,
            v.validate_security_coverage,
            v.validate_guarantee_coverage,
            v.validate_repayment_frequency,
            v.validate_assessment_agency,
            v.validate_reason_for_dishonour,
        ],
    )
    def test_stub_raises_not_implemented(self, stub):
        with pytest.raises(NotImplementedError, match="do not guess"):
            stub("01")
