"""Step 4: every edge of the Section 6 date constraint graph, one at a time.

Each test supplies only the dates the rule under test needs (rules whose
dates are absent are skipped), so a firing code isolates exactly one edge.
"""

from datetime import date

from cecede.consumer import cross_field as cf
from cecede.core.severity import Severity


def fired(dates: dict[str, date | None]) -> set[str]:
    return {i.code for i in cf.validate_dates(dates)}


HEADER = date(2026, 6, 30)


class TestFullyConsistentRecord:
    def test_no_rules_fire(self):
        dates = {
            "HEADER.DATE": HEADER,
            "PN.07": date(1990, 5, 15),
            "ID.03": date(2015, 3, 1),
            "ID.04": date(2025, 3, 1),
            "TL.08": date(2020, 1, 10),
            "TL.09": date(2026, 5, 1),
            "TL.10": date(2026, 5, 1),
            "TL.11": date(2026, 6, 29),
            "TH.01": date(2026, 5, 1),
            "TH.08": date(2026, 4, 15),
        }
        assert fired(dates) == set()


class TestDobRules:
    def test_under_16_at_report(self):
        assert fired({"PN.07": date(2015, 5, 1), "HEADER.DATE": HEADER}) == {"PN07_UNDER_16_AT_REPORT"}

    def test_under_16_at_open(self):
        assert fired({"PN.07": date(2006, 1, 1), "TL.08": date(2020, 1, 10)}) == {"PN07_UNDER_16_AT_OPEN"}

    def test_under_16_at_last_payment(self):
        assert fired({"PN.07": date(2011, 1, 1), "TL.09": date(2026, 5, 1)}) == {"PN07_UNDER_16_AT_PAYMENT"}

    def test_under_16_at_close(self):
        assert fired({"PN.07": date(2011, 1, 1), "TL.10": date(2026, 5, 1)}) == {"PN07_UNDER_16_AT_CLOSE"}

    def test_under_16_at_certify(self):
        assert fired({"PN.07": date(2011, 1, 1), "TL.11": date(2026, 6, 29)}) == {"PN07_UNDER_16_AT_CERTIFY"}

    def test_exactly_16_passes(self):
        assert fired({"PN.07": date(2010, 6, 30), "HEADER.DATE": HEADER}) == set()

    def test_dob_rules_are_field_level_and_configurable(self):
        issues = cf.validate_dates({"PN.07": date(2015, 5, 1), "HEADER.DATE": HEADER})
        (issue,) = issues
        assert issue.severity is Severity.FIELD and issue.configurable_to_record


class TestIdDateRules:
    def test_issue_after_header(self):
        assert fired({"ID.03": date(2026, 7, 5), "HEADER.DATE": HEADER}) == {"ID03_AFTER_HEADER"}

    def test_issue_not_after_dob(self):
        assert fired({"ID.03": date(1985, 1, 1), "PN.07": date(1990, 5, 15)}) == {"ID03_NOT_AFTER_DOB"}
        assert fired({"ID.03": date(1990, 5, 15), "PN.07": date(1990, 5, 15)}) == {"ID03_NOT_AFTER_DOB"}

    def test_issue_not_before_expiry(self):
        assert fired({"ID.03": date(2025, 3, 1), "ID.04": date(2025, 3, 1)}) == {"ID03_NOT_BEFORE_EXPIRY"}

    def test_expiry_not_after_dob(self):
        assert fired({"ID.04": date(1989, 1, 1), "PN.07": date(1990, 5, 15)}) == {"ID04_NOT_AFTER_DOB"}

    def test_future_expiration_date_passes(self):
        # ID.04 is exempt from the global "<= header date" ceiling: a live
        # document expiring after the reporting date must NOT be rejected.
        assert fired({"ID.04": date(2032, 1, 1), "HEADER.DATE": HEADER}) == set()

    def test_future_expiration_date_passes_with_full_context(self):
        assert fired({
            "HEADER.DATE": HEADER,
            "PN.07": date(1990, 5, 15),
            "ID.03": date(2015, 3, 1),
            "ID.04": date(2032, 1, 1),  # well after the header date
        }) == set()


class TestAccountDateRules:
    def test_opened_after_header_rejects_record(self):
        issues = cf.validate_dates({"TL.08": date(2026, 7, 2), "HEADER.DATE": HEADER})
        (issue,) = issues
        assert issue.code == "TL08_AFTER_HEADER" and issue.severity is Severity.RECORD

    def test_last_payment_edges(self):
        assert fired({"TL.09": date(2026, 7, 2), "HEADER.DATE": HEADER}) == {"TL09_AFTER_HEADER"}
        assert fired({"TL.09": date(2019, 12, 31), "TL.08": date(2020, 1, 10)}) == {"TL09_BEFORE_OPEN"}
        assert fired({"TL.09": date(2026, 6, 30), "TL.11": date(2026, 6, 29)}) == {"TL09_AFTER_CERTIFIED"}

    def test_closed_edges(self):
        assert fired({"TL.10": date(2026, 7, 2), "HEADER.DATE": HEADER}) == {"TL10_AFTER_HEADER"}
        assert fired({"TL.10": date(2019, 12, 31), "TL.08": date(2020, 1, 10)}) == {"TL10_BEFORE_OPEN"}
        assert fired({"TL.10": date(2026, 4, 30), "TL.09": date(2026, 5, 1)}) == {"TL10_BEFORE_LAST_PAYMENT"}
        assert fired({"TL.10": date(2026, 6, 30), "TL.11": date(2026, 6, 29)}) == {"TL10_AFTER_CERTIFIED"}

    def test_certified_edges_reject_record(self):
        for dates, code in (
            ({"TL.11": date(2026, 7, 2), "HEADER.DATE": HEADER}, "TL11_AFTER_HEADER"),
            ({"TL.11": date(2020, 1, 9), "TL.08": date(2020, 1, 10)}, "TL11_BEFORE_OPEN"),
            ({"TL.11": date(2025, 6, 29), "HEADER.DATE": HEADER}, "TL11_TOO_OLD"),
        ):
            issues = cf.validate_dates(dates)
            (issue,) = issues
            assert issue.code == code and issue.severity is Severity.RECORD

    def test_certified_exactly_one_year_old_passes(self):
        assert fired({"TL.11": date(2025, 6, 30), "HEADER.DATE": HEADER}) == set()


class TestHistoryDateRules:
    def test_history_month_must_precede_certified_month(self):
        assert fired({"TH.01": date(2026, 6, 1), "TL.11": date(2026, 6, 29)}) == {"TH01_NOT_BEFORE_CERTIFIED_MONTH"}
        assert fired({"TH.01": date(2026, 5, 1), "TL.11": date(2026, 6, 29)}) == set()

    def test_history_at_most_36_months_old(self):
        tl11 = date(2026, 6, 29)
        assert fired({"TH.01": date(2023, 5, 1), "TL.11": tl11}) == {"TH01_TOO_OLD"}
        assert fired({"TH.01": date(2023, 6, 1), "TL.11": tl11}) == set()  # exactly 36 months

    def test_history_payment_edges(self):
        assert fired({"TH.08": date(2026, 7, 2), "HEADER.DATE": HEADER}) == {"TH08_AFTER_HEADER"}
        assert fired({"TH.08": date(2026, 5, 2), "TH.01": date(2026, 5, 1)}) == {"TH08_AFTER_HISTORY_DATE"}


class TestRuleTableShape:
    def test_rules_are_data_not_code(self):
        assert len(cf.DATE_RULES) == 24
        assert all(rule.op in cf._OPS for rule in cf.DATE_RULES)

    def test_missing_dates_skip_rules(self):
        assert cf.validate_dates({}) == []
        assert cf.validate_dates({"TL.08": date(2020, 1, 1)}) == []


class TestHelpers:
    def test_add_years_leap_day(self):
        assert cf.add_years(date(2004, 2, 29), 16) == date(2020, 2, 29)
        assert cf.add_years(date(2004, 2, 29), 17) == date(2021, 2, 28)

    def test_date_closed_requires_zero_balance(self):
        (issue,) = cf.validate_date_closed_balance("01052026", "500+")
        assert issue.code == "TL10_BALANCE_NOT_ZERO" and issue.severity is Severity.FIELD
        assert cf.validate_date_closed_balance("01052026", "0+") == []
        assert cf.validate_date_closed_balance("01052026", "0") == []
        assert cf.validate_date_closed_balance(None, "500+") == []

    def test_date_reported_defaults_to_header(self):
        assert cf.default_date_reported(None, "30062026") == "30062026"
        assert cf.default_date_reported("29062026", "30062026") == "29062026"
