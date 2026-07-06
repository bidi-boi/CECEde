"""Step 3: field-level validators (spec Section 3 Rule/Failure columns)."""

from datetime import date

from cecede.consumer import validators as v
from cecede.core.severity import Severity

FIELD = Severity.FIELD
SEGMENT = Severity.SEGMENT
RECORD = Severity.RECORD


def codes(issues):
    return [i.code for i in issues]


class TestDateFormat:
    def test_valid_date_passes(self):
        assert v.validate_date_format("15082020", "TL", "08") == []

    def test_not_8_digits_rejects_record(self):
        (issue,) = v.validate_date_format("1512024", "TL", "08")
        assert issue.severity is RECORD and issue.code == "TL08_NOT_A_DATE"

    def test_impossible_calendar_date_rejects_record(self):
        (issue,) = v.validate_date_format("31022024", "PN", "07")
        assert issue.severity is RECORD

    def test_1900_boundary_is_exclusive(self):
        (issue,) = v.validate_date_format("01011900", "TL", "08")
        assert issue.code == "TL08_DATE_TOO_OLD"
        assert v.validate_date_format("02011900", "TL", "08") == []

    def test_missing_is_not_a_format_error(self):
        assert v.validate_date_format(None, "TL", "09") == []


class TestConsumerName:
    def test_plain_two_word_name_passes(self):
        assert v.validate_consumer_name(["HAREN PATEL"]) == []

    def test_missing_name_rejects_record(self):
        (issue,) = v.validate_consumer_name([None, None, None, None, None])
        assert issue.severity is RECORD and issue.code == "PN01_NAME_MISSING"

    def test_initials_only_rejects_record(self):
        (issue,) = v.validate_consumer_name(["A. B."])
        assert issue.severity is RECORD and issue.code == "PN01_INITIALS_ONLY"

    def test_single_word_without_relationship_marker_rejects_record(self):
        (issue,) = v.validate_consumer_name(["AMIT"])
        assert issue.severity is RECORD and issue.code == "PN01_SINGLE_WORD"

    def test_single_word_with_relationship_marker_passes(self):
        assert v.validate_consumer_name(["AMIT S/O SUNIL"]) == []
        assert v.validate_consumer_name(["SITA W\\O RAM"]) == []

    def test_disallowed_character_rejects_record(self):
        (issue,) = v.validate_consumer_name(["AMIT @ PATEL"])
        assert issue.severity is RECORD and issue.code == "PN01_INVALID_CHARS"

    def test_numerals_reject_record(self):
        issues = v.validate_consumer_name(["RAM4N KUMAR"])
        assert "PN01_INVALID_CHARS" in codes(issues)

    def test_slash_outside_relationship_marker_rejects_record(self):
        issues = v.validate_consumer_name(["RAM/SHYAM KUMAR"])
        assert "PN01_INVALID_CHARS" in codes(issues)

    def test_allowed_punctuation_passes(self):
        assert v.validate_consumer_name(["O'BRIEN SMITH"]) == []

    def test_name_spread_across_fields(self):
        assert v.validate_consumer_name(["HAREN", "KUMAR", "PATEL", None, None]) == []


class TestDobAndGender:
    def test_dob_required_for_accounts_opened_after_may_2005(self):
        (issue,) = v.validate_dob_presence(None, "01062010")
        assert issue.severity is FIELD and issue.configurable_to_record

    def test_dob_not_required_for_older_accounts(self):
        assert v.validate_dob_presence(None, "01011990") == []

    def test_dob_present_passes(self):
        assert v.validate_dob_presence("15081985", "01062010") == []

    def test_gender_codes(self):
        assert v.validate_gender("2") == []
        assert v.validate_gender(None) == []
        (issue,) = v.validate_gender("5")
        assert issue.severity is FIELD


class TestIdType:
    def test_supported_types_pass(self):
        for t in ("01", "02", "03", "04", "05", "06", "09", "10"):
            assert v.validate_id_type(t) == []

    def test_reserved_types_07_08_reject_segment(self):
        for t in ("07", "08"):
            (issue,) = v.validate_id_type(t)
            assert issue.severity is SEGMENT and issue.code == "ID01_TYPE_UNSUPPORTED"

    def test_unknown_type_rejects_segment(self):
        (issue,) = v.validate_id_type("11")
        assert issue.severity is SEGMENT


class TestIdNumber:
    def test_valid_pan(self):
        assert v.validate_id_number("01", "ABCPX1234F") == []

    def test_pan_wrong_shape(self):
        assert codes(v.validate_id_number("01", "AB1234567F")) == ["ID02_PAN_MALFORMED"]

    def test_pan_fourth_letter_not_p_or_h_is_ignored(self):
        assert codes(v.validate_id_number("01", "ABCDE1234F")) == ["ID02_PAN_IGNORED"]

    def test_pan_h_fourth_letter_ok(self):
        assert v.validate_id_number("01", "ABCHX1234F") == []

    def test_passport(self):
        assert v.validate_id_number("02", "A1234567") == []
        assert codes(v.validate_id_number("02", "AB123456")) == ["ID02_PASSPORT_MALFORMED"]
        assert codes(v.validate_id_number("02", "A12345")) == ["ID02_PASSPORT_MALFORMED"]

    def test_voter_id_old_and_new_formats(self):
        assert v.validate_id_number("03", "MT/08/039/0060725") == []
        assert v.validate_id_number("03", "ABC/123456/7") == []
        assert codes(v.validate_id_number("03", "123456")) == ["ID02_VOTER_MALFORMED"]

    def test_uid_needs_12_digits(self):
        assert codes(v.validate_id_number("06", "12345")) == ["ID02_UID_MALFORMED"]

    def test_uid_check_digit_is_verhoeff(self):
        # For any 11-digit stem exactly one final digit satisfies Verhoeff.
        stem = "23456789012"
        valid = [d for d in "0123456789" if v.verhoeff_valid(stem + d)]
        assert len(valid) == 1
        uid = stem + valid[0]
        assert v.validate_id_number("06", uid) == []
        wrong = stem + valid[0].translate(str.maketrans("0123456789", "1234567890"))
        assert codes(v.validate_id_number("06", wrong)) == ["ID02_UID_CHECK_DIGIT"]

    def test_verhoeff_known_vector(self):
        assert v.verhoeff_valid("2363")
        assert not v.verhoeff_valid("2364")

    def test_ckyc_and_nrega(self):
        assert v.validate_id_number("09", "12345678901234") == []
        assert codes(v.validate_id_number("09", "1234")) == ["ID02_CKYC_MALFORMED"]
        assert v.validate_id_number("10", "MH-01-001-002-003/123KUMAR") == []
        assert codes(v.validate_id_number("10", "MH01001002003")) == ["ID02_NREGA_MALFORMED"]

    def test_unvalidated_types_pass_anything(self):
        assert v.validate_id_number("04", "DL-0420110149646") == []
        assert v.validate_id_number("05", "whatever") == []


class TestTelephone:
    def test_valid_mobile(self):
        result = v.validate_telephone_number("9822098220", "01")
        assert result.ok and result.value == "9822098220"

    def test_missing_number_rejects_segment(self):
        result = v.validate_telephone_number(None, "01")
        assert codes(result.issues) == ["PT01_MISSING"]

    def test_cannot_start_with_1(self):
        result = v.validate_telephone_number("15550", "02")
        assert codes(result.issues) == ["PT01_STARTS_WITH_1"]

    def test_mobile_prefix_needs_10_digits(self):
        result = v.validate_telephone_number("98720", "01")
        assert codes(result.issues) == ["PT01_MOBILE_TOO_SHORT"]

    def test_repeated_and_straight_sequences_are_stripped(self):
        # includes 9876543210: a full descending straight — classic junk entry
        for junk in ("222222", "876543", "123456789", "9876543210"):
            result = v.validate_telephone_number(junk, "02")
            assert codes(result.issues) == ["PT01_NO_VALID_NUMBER"], junk

    def test_multiple_numbers_only_with_type_00(self):
        ok = v.validate_telephone_number("9822098220,04422334455", "00")
        assert ok.ok and ok.value == "9822098220,04422334455"
        bad = v.validate_telephone_number("9822098220,04422334455", "01")
        assert "PT01_MULTIPLE_NOT_ALLOWED" in codes(bad.issues)

    def test_truncated_trailing_number_is_stripped_silently(self):
        result = v.validate_telephone_number("9822098220,012", "00")
        assert result.ok and result.value == "9822098220"

    def test_isd_number_needs_9_digits(self):
        result = v.validate_telephone_number("+4471234", "00")
        assert codes(result.issues) == ["PT01_ISD_TOO_SHORT"]

    def test_isd_indian_mobile_accepted(self):
        result = v.validate_telephone_number("+919876543210", "01")
        assert result.ok

    def test_type_defaults_to_00_when_missing_or_invalid(self):
        assert v.validate_telephone_type(None).value == "00"
        assert v.validate_telephone_type("07").value == "00"
        assert v.validate_telephone_type("03").value == "03"

    def test_extension_charset(self):
        assert v.validate_telephone_extension("123A") == []
        (issue,) = v.validate_telephone_extension("12-3")
        assert issue.severity is FIELD


class TestEmail:
    def test_valid_addresses(self):
        assert v.validate_email("USER@EXAMPLE.COM") == []
        assert v.validate_email("first.last+tag@sub.example.co.in") == []
        assert v.validate_email(None) == []

    def test_failures_reject_segment(self):
        cases = {
            "a@@b.com": "EC01_AT_SIGN",
            "nodomain.com": "EC01_AT_SIGN",
            "a b@c.com": "EC01_LOCAL_INVALID",
            "a@b_c.com": "EC01_DOMAIN_INVALID",
            "a@bcom": "EC01_NO_DOT_AFTER_AT",
            "a..b@c.com": "EC01_CONSECUTIVE_DOTS",
            "a@-b.com": "EC01_DOMAIN_EDGE",
            "a@b.com.": "EC01_DOMAIN_EDGE",
        }
        for value, code in cases.items():
            (issue,) = v.validate_email(value)
            assert issue.severity is SEGMENT and issue.code == code, value


class TestAddress:
    def test_line1_min_length(self):
        assert v.validate_address_line1("221B BAKER STREET") == []
        (issue,) = v.validate_address_line1("AB")
        assert issue.severity is SEGMENT

    def test_state_code_validity(self):
        assert v.validate_state_code("27", required_context=True) == []
        (issue,) = v.validate_state_code("77", required_context=True)
        assert issue.severity is SEGMENT
        (issue,) = v.validate_state_code("77", required_context=False)
        assert issue.severity is FIELD

    def test_state_required_only_in_required_context(self):
        (issue,) = v.validate_state_code(None, required_context=True)
        assert issue.code == "PA06_STATE_REQUIRED"
        assert v.validate_state_code(None, required_context=False) == []

    def test_pin_normalization_strips_non_digits(self):
        result = v.validate_pin_code("400 001", "27", required_context=True)
        assert result.ok and result.value == "400001"

    def test_pin_must_be_6_digits(self):
        result = v.validate_pin_code("4001", "27", required_context=True)
        assert codes(result.issues) == ["PA07_PIN_NOT_6_DIGITS"]

    def test_pin_cannot_end_000(self):
        result = v.validate_pin_code("400000", "27", required_context=True)
        assert codes(result.issues) == ["PA07_PIN_ENDS_000"]

    def test_pin_state_cross_check(self):
        result = v.validate_pin_code("110001", "27", required_context=True)
        assert codes(result.issues) == ["PA07_PIN_STATE_MISMATCH"]

    def test_apo_pin_range(self):
        assert v.validate_pin_code("950001", "99", required_context=True).ok
        result = v.validate_pin_code("400001", "99", required_context=True)
        assert codes(result.issues) == ["PA07_APO_PIN_RANGE"]

    def test_apo_pin_field_rule_overrides_appendix_c_prefix(self):
        # Appendix C's state-99 row allows only the prefix 90, but the PIN
        # field's own APO rule allows any value in 900000-999999; the field
        # rule wins, so PINs with prefixes 91-99 (which would fail the
        # Appendix C check) must pass for state 99.
        lo, hi = v.rd.pincode_ranges()["99"]
        for pin in ("910001", "950001", "999999"):
            assert not (lo <= int(pin[:2]) <= hi)  # would fail Appendix C
            result = v.validate_pin_code(pin, "99", required_context=True)
            assert result.ok and result.value == pin

    def test_category_defaults_to_04(self):
        assert v.validate_address_category(None).value == "04"
        assert v.validate_address_category("77").value == "04"
        assert v.validate_address_category("02").value == "02"

    def test_residence_code(self):
        assert v.validate_residence_code("01") == []
        (issue,) = v.validate_residence_code("03")
        assert issue.severity is FIELD


class TestAccountBasics:
    def test_required_presence(self):
        issues = v.validate_tl_required_presence({})
        assert len(issues) == 8 and all(i.severity is RECORD for i in issues)
        assert v.validate_tl_required_presence(
            {"01": "M001", "02": "BANK", "03": "AC123", "04": "05",
             "05": "1", "08": "01012020", "12": "100000", "13": "50000"}
        ) == []

    def test_account_type_from_appendix_d(self):
        assert v.validate_account_type("05").ok
        result = v.validate_account_type("22")
        assert codes(result.issues) == ["TL04_TYPE_INVALID"]
        assert result.issues[0].severity is RECORD

    def test_future_use_type_flagged_not_failed(self):
        result = v.validate_account_type("18")
        assert result.ok and result.warnings

    def test_account_number_min_length_by_type(self):
        assert codes(v.validate_account_number("123456", "10")) == ["TL03_ACCOUNT_NUMBER_TOO_SHORT"]
        assert v.validate_account_number("1234567", "10") == []
        assert codes(v.validate_account_number("123", "02")) == ["TL03_ACCOUNT_NUMBER_TOO_SHORT"]
        assert v.validate_account_number("1", "05") != []
        assert v.validate_account_number("1", "01") == []  # permissive default

    def test_ownership_indicator(self):
        assert v.validate_ownership_indicator("1", "05") == []
        assert codes(v.validate_ownership_indicator("6", "05")) == ["TL05_OWNERSHIP_INVALID"]
        assert codes(v.validate_ownership_indicator("2", "05")) == ["TL05_AUTH_USER_NEEDS_CREDIT_CARD"]
        assert v.validate_ownership_indicator("2", "10") == []


class TestBalancesAndArrears:
    def test_balance_sign_defaults_positive(self):
        assert v.validate_current_balance("51693").value == "51693+"
        assert v.validate_current_balance("500-").value == "500-"

    def test_balance_rejects_decimals(self):
        result = v.validate_current_balance("51693.00")
        assert result.issues[0].severity is RECORD

    def test_th_balance_failure_is_segment_level(self):
        result = v.validate_current_balance("bad", segment="TH", field_tag="07")
        assert result.issues[0].severity is SEGMENT

    def test_dpd_capped_at_900(self):
        assert v.validate_days_past_due("950").value == "900"
        assert v.validate_days_past_due("45").value == "45"

    def test_overdue_dpd_consistency_non_credit_card(self):
        assert codes(v.validate_overdue_dpd_consistency(None, "30", "05")) == ["TL14_OVERDUE_REQUIRED_WITH_DPD"]
        assert codes(v.validate_overdue_dpd_consistency("100", "0", "05")) == ["TL15_DPD_REQUIRED_WITH_OVERDUE"]
        assert v.validate_overdue_dpd_consistency("100", "30", "05") == []
        assert v.validate_overdue_dpd_consistency("100", None, "10") == []

    def test_dpd_or_asset_classification_required(self):
        result = v.validate_dpd_asset_classification(None, None)
        assert result.issues[0].severity is RECORD

    def test_ndpd_wins_when_both_present(self):
        result = v.validate_dpd_asset_classification("30", "01")
        assert result.value is None
        (issue,) = result.issues
        assert issue.severity is FIELD and issue.code == "TL26_NDPD_TAKES_PRECEDENCE"

    def test_asset_classification_alone_survives(self):
        result = v.validate_dpd_asset_classification(None, "02")
        assert result.ok and result.value == "02"


class TestMemberChangeAndStatus:
    def test_old_member_fields_require_each_other(self):
        assert codes(v.validate_old_member_fields("M001", None)) == ["TL17_REQUIRED_WITH_16"]
        assert codes(v.validate_old_member_fields(None, "OLDBANK")) == ["TL16_REQUIRED_WITH_17"]
        assert v.validate_old_member_fields("M001", "OLDBANK") == []

    def test_writeoff_status_requires_41_and_42(self):
        issues = v.validate_credit_facility_status("02", None, None, None, "1")
        assert codes(issues) == ["TL41_REQUIRED_FOR_STATUS", "TL42_REQUIRED_FOR_STATUS"]
        assert all(i.configurable_to_record for i in issues)

    def test_writeoff_amounts_forbidden_otherwise(self):
        issues = v.validate_credit_facility_status("05", "100", None, None, "1")
        assert codes(issues) == ["TL41_NOT_ALLOWED"]

    def test_settlement_amount_requirements(self):
        assert "TL43_REQUIRED_FOR_STATUS" in codes(v.validate_credit_facility_status("03", "100", "50", None, "1"))
        assert "TL43_NOT_ALLOWED" in codes(v.validate_credit_facility_status("00", None, None, "100", "1"))
        # write-off-only status (02) does not require a settlement amount
        assert v.validate_credit_facility_status("02", "100", "50", None, "1") == []

    def test_principal_writeoff_cannot_exceed_total(self):
        issues = v.validate_credit_facility_status("02", "100", "200", None, "1")
        assert "TL42_EXCEEDS_41" in codes(issues)

    def test_both_writeoff_amounts_zero_invalid(self):
        issues = v.validate_credit_facility_status("02", "0", "0", None, "1")
        assert "TL41_BOTH_ZERO" in codes(issues)

    def test_guarantee_invoked_requires_guarantor(self):
        issues = v.validate_credit_facility_status("17", None, None, None, "1")
        assert "TL22_GUARANTEE_NEEDS_GUARANTOR" in codes(issues)
        assert v.validate_credit_facility_status("17", None, None, None, "3") == []

    def test_invalid_status_code_is_field_level(self):
        issues = v.validate_credit_facility_status("77", None, None, None, "1")
        assert issues[0].severity is FIELD and issues[0].code == "TL22_INVALID_CODE"

    def test_suit_filed_codes(self):
        assert v.validate_code("01", v.SUIT_FILED_CODES, "TL", "21", FIELD, "suit filed code") == []
        (issue,) = v.validate_code("04", v.SUIT_FILED_CODES, "TL", "21", FIELD, "suit filed code")
        assert issue.severity is FIELD


class TestOptionalTlFields:
    def test_collateral_value_needs_type(self):
        assert "TL34_NEEDS_COLLATERAL_TYPE" in codes(v.validate_collateral("5000", None))
        assert "TL34_NEEDS_COLLATERAL_TYPE" in codes(v.validate_collateral("5000", "00"))
        assert v.validate_collateral("5000", "02") == []
        assert codes(v.validate_collateral(None, "09")) == ["TL35_INVALID_CODE"]

    def test_credit_limit_only_for_credit_cards(self):
        assert codes(v.validate_credit_limit("5000", "05", "36")) == ["TL36_ONLY_CREDIT_CARD"]
        assert codes(v.validate_credit_limit("0", "10", "37")) == ["TL37_MUST_BE_POSITIVE"]
        assert v.validate_credit_limit("5000", "10", "36") == []
        assert v.validate_credit_limit(None, "05", "36") == []

    def test_rate_of_interest_truncates_not_rounds(self):
        assert v.validate_rate_of_interest("12.3456").value == "12.345"
        assert v.validate_rate_of_interest("12.3459").value == "12.345"
        assert v.validate_rate_of_interest("10").value == "10"

    def test_rate_of_interest_failures(self):
        assert codes(v.validate_rate_of_interest("12345.1").issues) == ["TL38_ROI_TOO_LARGE"]
        assert codes(v.validate_rate_of_interest("0.000").issues) == ["TL38_ROI_ZERO"]
        assert codes(v.validate_rate_of_interest("12,5").issues) == ["TL38_ROI_INVALID"]

    def test_repayment_tenure(self):
        assert v.validate_repayment_tenure("12") == []
        assert codes(v.validate_repayment_tenure("0")) == ["TL39_TENURE_ZERO"]

    def test_emi_required_except_credit_card_and_overdraft(self):
        assert codes(v.validate_emi(None, "05")) == ["TL40_EMI_REQUIRED"]
        assert v.validate_emi("5500", "05") == []
        assert codes(v.validate_emi("5500", "10")) == ["TL40_EMI_NOT_ALLOWED"]
        assert codes(v.validate_emi("5500", "12")) == ["TL40_EMI_NOT_ALLOWED"]
        assert v.validate_emi(None, "10") == []

    def test_income_indicator_requirements(self):
        issues = v.validate_income_fields("50000", None, None)
        assert set(codes(issues)) == {"TL48_REQUIRED_WITH_INCOME", "TL49_REQUIRED_WITH_INCOME"}
        assert v.validate_income_fields("50000", "G", "M") == []
        assert "TL47_ZERO" in codes(v.validate_income_fields("0", "G", "M"))
        assert "TL48_INVALID_CODE" in codes(v.validate_income_fields("50000", "X", "M"))


class TestAccountHistory:
    def test_history_date_day_resets_to_01(self):
        assert v.normalize_history_date("15062024") == "01062024"

    def test_classification_values(self):
        assert v.validate_history_classification("STD") == []
        assert v.validate_history_classification("045") == []
        (issue,) = v.validate_history_classification("XYZ")
        assert issue.severity is SEGMENT

    def test_history_limits_only_for_credit_cards(self):
        assert codes(v.validate_history_limits("100", None, "05")) == ["TH05_ONLY_CREDIT_CARD"]
        assert codes(v.validate_history_limits(None, "0", "10")) == ["TH06_MUST_BE_POSITIVE"]
        assert v.validate_history_limits("100", "50", "10") == []

    def test_duplicate_history_months_reject_segment(self):
        issues = v.validate_history_uniqueness(["15012024", "20012024"])
        assert codes(issues) == ["TH01_DUPLICATE_DATE"]
        assert v.validate_history_uniqueness(["01012024", "01022024"]) == []


class TestHeader:
    BASE = {
        "reporting_member_id": "MEMBER01",
        "member_short_name": "TESTBANK",
        "date_reported": "05072026",
        "reporting_password": "secret",
        "authentication_method": "A",
    }

    def test_valid_header(self):
        result = v.validate_header(self.BASE, today=date(2026, 7, 6))
        assert result.ok and result.value == "A"

    def test_missing_required_fields_reject_file(self):
        result = v.validate_header({}, today=date(2026, 7, 6))
        assert len(result.issues) == 4
        assert all(i.severity is RECORD for i in result.issues)

    def test_header_date_latest_is_yesterday(self):
        header = dict(self.BASE, date_reported="06072026")
        result = v.validate_header(header, today=date(2026, 7, 6))
        assert codes(result.issues) == ["HEADER_DATE_NOT_PAST"]

    def test_invalid_auth_method_silently_resets_to_l(self):
        header = dict(self.BASE, authentication_method="X")
        result = v.validate_header(header, today=date(2026, 7, 6))
        assert result.ok and result.value == "L"
