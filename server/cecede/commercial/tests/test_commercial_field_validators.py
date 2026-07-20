"""Unit tests for the commercial field-level validators.

Pure value-in/issues-out tests. Everything observed in the real sample
fixture — including its malformed dates and placeholder PANs — is pinned in
test_commercial_segments.py's TestSampleDirt, exercised through these same
generic rules.
"""

import pytest

from cecede.commercial import reference_data as rd
from cecede.commercial import validators as v
from cecede.core.severity import Severity


class TestReferenceData:
    @pytest.mark.parametrize(
        "loader,count",
        [
            (rd.legal_constitutions, 11),
            (rd.business_categories, 7),
            (rd.industry_types, 11),
            (rd.location_types, 6),
            (rd.states, 36),
            (rd.relationship_types, 14),
            (rd.credit_types, 59),
            (rd.asset_classifications, 11),
            (rd.account_statuses, 12),
            (rd.suit_filed_statuses, 6),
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
        assert rd.states()["01"] == "Andaman and Nicobar Islands"
        assert rd.states()["36"] == "Telangana"
        assert rd.relationship_types()["30"] == "Partner"
        assert rd.relationship_types()["70"] == "Karta (HUF)"
        assert rd.credit_types()["0100"] == "Cash credit"
        assert rd.credit_types()["9026"] == "Factoring without Recourse (Buyer)"
        assert rd.credit_types()["9999"] == "Others"
        assert rd.asset_classifications()["0001"] == "Standard"
        assert rd.asset_classifications()["0011"] == "Doubtful -3"
        assert rd.account_statuses()["10"] == "Sold to ARC (refer Annex. B for validations)"
        assert rd.account_statuses()["12"] == "Restructured & Closed"
        assert rd.suit_filed_statuses()["00"] == "Not a Suit Filed Case"
        assert rd.suit_filed_statuses()["05"] == "NCLT/NCLAT Suit Filed"

    def test_asset_classification_keeps_the_sources_gaps(self):
        # 8.10's table defines no 0003 or 0005 — transcribed as printed,
        # not filled in.
        assert "0003" not in rd.asset_classifications()
        assert "0005" not in rd.asset_classifications()


class TestConfirmedCatalogueValidators:
    @pytest.mark.parametrize(
        "validate,valid,invalid,expected_code",
        [
            (v.validate_legal_constitution, "40", "13", "BS13_INVALID_CODE"),
            (v.validate_business_category, "01", "08", "BS14_INVALID_CODE"),
            (v.validate_industry_type, "11", "12", "BS15_INVALID_CODE"),
            (v.validate_location_type, "06", "07", "AS02_INVALID_CODE"),
            (v.validate_state_ut, "36", "37", "AS09_INVALID_CODE"),
            (v.validate_relationship_type, "53", "13", "RS04_INVALID_CODE"),
            (v.validate_credit_type, "9026", "0101", "CR07_INVALID_CODE"),
            (v.validate_asset_classification_dpd, "1214", "2000", "CR15_INVALID_CODE"),
            (v.validate_account_status, "12", "13", "CR26_INVALID_CODE"),
            (v.validate_suit_filed_status, "00", "06", "CR37_INVALID_CODE"),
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
        # State appears in AS, RS and GS.
        issues = v.validate_state_ut("99", segment="RS", field_number=31)
        assert issues[0].code == "RS31_INVALID_CODE"
        issues = v.validate_state_ut("99", segment="GS", field_number=29)
        assert issues[0].code == "GS29_INVALID_CODE"


class TestPanFormat:
    def test_valid_pan_passes(self):
        assert v.validate_pan("AADPH8049Q") == []

    def test_company_holder_type_letters_pass(self):
        # No consumer-style 4th-letter P/H restriction: commercial parties
        # include companies (C), firms (F), trusts (T), ...
        assert v.validate_pan("AAACX1234B") == []
        assert v.validate_pan("AAFFX1234B") == []

    def test_none_passes(self):
        assert v.validate_pan(None) == []

    @pytest.mark.parametrize(
        "value",
        [
            "AABBCCDDEE",   # all letters, no digit block
            "AAB8CCDDEE",   # digit inside the leading letter block
            "AADPH8049",    # 9 chars
            "AADPH80490Q",  # 11 chars
            "aadph8049q",   # lowercase
            "AADPH8O49Q",   # letter inside the digit block
        ],
    )
    def test_malformed_pan_rejected(self, value):
        issues = v.validate_pan(value)
        assert len(issues) == 1
        assert issues[0].code == "BS08_PAN_MALFORMED"
        assert issues[0].severity is Severity.FIELD

    def test_position_overrides_for_rs_and_gs(self):
        assert v.validate_pan("BAD", segment="RS", field_number=14)[0].code == "RS14_PAN_MALFORMED"
        assert v.validate_pan("BAD", segment="GS", field_number=13)[0].code == "GS13_PAN_MALFORMED"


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


class TestUnreadCatalogueStubs:
    """Explicit TODOs: unread catalogues raise, they never silently pass."""

    @pytest.mark.parametrize(
        "stub",
        [
            v.validate_currency_code,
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
