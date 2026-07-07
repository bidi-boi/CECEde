"""Sprint 2: coordinated cluster validators + the annexure rule tables."""

from pathlib import Path

import pytest

from cecede.commercial import clusters as cl
from cecede.commercial import reference_data as rd
from cecede.commercial import segments as seg
from cecede.core import delimited_codec as codec
from cecede.core.severity import Severity

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample_submission.txt"


class TestAnnexureDTable:
    def test_thirty_nine_pairs_across_all_eleven_constitutions(self):
        matrix = rd.annexure_d_matrix()
        assert set(matrix) == set(rd.legal_constitutions())
        assert sum(len(v) for v in matrix.values()) == 39

    def test_spot_rows_against_the_source_matrix(self):
        matrix = rd.annexure_d_matrix()
        assert matrix["11"] == {"10", "11", "12", "51", "52", "53", "54", "56"}
        assert matrix["20"] == {"10", "11", "12", "52", "53", "54", "56", "60"}
        assert matrix["30"] == {"20"}   # Proprietorship -> Proprietor only
        assert matrix["40"] == {"30"}   # Partnership -> Partner only
        assert matrix["85"] == {"55"}   # SHG -> Individual Member of SHG
        assert "40" in matrix["60"] and "11" not in matrix["60"]


class TestAnnexureD:
    def test_valid_pairing_passes(self):
        assert cl.validate_annexure_d("40", "30") == []
        assert cl.validate_annexure_d("11", "53") == []

    def test_invalid_pairing_flagged_on_the_relationship_field(self):
        issues = cl.validate_annexure_d("40", "10")
        assert len(issues) == 1
        assert issues[0].code == "RS04_INVALID_FOR_LEGAL_CONSTITUTION"
        assert issues[0].severity is Severity.FIELD
        assert "Partnership" in issues[0].message

    def test_missing_either_side_passes(self):
        assert cl.validate_annexure_d(None, "30") == []
        assert cl.validate_annexure_d("40", None) == []

    def test_unknown_codes_are_not_a_matrix_finding(self):
        # Invalid catalogue codes belong to the field validators; the
        # matrix only judges known-valid pairs.
        assert cl.validate_annexure_d("99", "30") == []
        assert cl.validate_annexure_d("40", "99") == []


class TestWilfulDefaultCluster:
    def test_flag_one_with_date_passes(self):
        cr = {"wilful_default_status": "1", "wilful_default_date": "01012026"}
        assert cl.validate_wilful_default_cluster(cr) == []

    def test_flag_one_without_date_flagged(self):
        cr = {"wilful_default_status": "1", "wilful_default_date": None}
        issues = cl.validate_wilful_default_cluster(cr)
        assert [i.code for i in issues] == ["CR36_REQUIRED_WITH_WILFUL_DEFAULT"]

    def test_flag_zero_or_missing_passes(self):
        assert cl.validate_wilful_default_cluster(
            {"wilful_default_status": "0", "wilful_default_date": None}
        ) == []
        assert cl.validate_wilful_default_cluster(
            {"wilful_default_status": None, "wilful_default_date": None}
        ) == []

    def test_out_of_domain_flag_flagged(self):
        issues = cl.validate_wilful_default_cluster(
            {"wilful_default_status": "2", "wilful_default_date": None}
        )
        assert [i.code for i in issues] == ["CR35_INVALID_CODE"]


class TestSuitFiledCluster:
    COMPLETE = {
        "suit_filed_status": "01",
        "suit_reference_number": "REF-1",
        "suit_amount": "500000",
        "date_of_suit": "01012026",
    }

    def test_not_a_suit_case_passes(self):
        assert cl.validate_suit_filed_cluster({"suit_filed_status": "00"}) == []
        assert cl.validate_suit_filed_cluster({"suit_filed_status": None}) == []

    def test_suit_with_all_three_gated_fields_passes(self):
        assert cl.validate_suit_filed_cluster(self.COMPLETE) == []

    def test_suit_missing_all_three_reports_each(self):
        issues = cl.validate_suit_filed_cluster({"suit_filed_status": "02"})
        assert [i.code for i in issues] == [
            "CR38_REQUIRED_WITH_SUIT",
            "CR39_REQUIRED_WITH_SUIT",
            "CR40_REQUIRED_WITH_SUIT",
        ]

    def test_suit_missing_one_reports_only_it(self):
        cr = dict(self.COMPLETE, suit_amount=None)
        issues = cl.validate_suit_filed_cluster(cr)
        assert [i.code for i in issues] == ["CR39_REQUIRED_WITH_SUIT"]


class TestAnnexureBTable:
    def test_seven_verbatim_rules(self):
        rules = rd.annexure_b_rules()
        assert len(rules) == 7
        assert {r.account_status for r in rules} == {"10", "11"}

    def test_pinned_date_closed_mapping(self):
        # SOURCE FLAG: rule (d) names "Date Closed", a field CR does not
        # define. The table maps it to account_status_date (CR.27); this pin
        # keeps the unconfirmed mapping visible until a bureau settles it.
        (rule,) = [r for r in rd.annexure_b_rules() if r.source_label == "Date Closed"]
        assert rule.account_status == "10"
        assert rule.field == "account_status_date"
        assert rule.check == "not_blank"


class TestAnnexureB:
    SOLD_TO_ARC_OK = {
        "account_status": "10",
        "current_balance": "0",
        "amount_overdue": "0",
        "asset_classification_dpd": "1000",
        "account_status_date": "01012026",
    }
    PURCHASED_OK = {
        "account_status": "11",
        "current_balance": "100000",
        "amount_overdue": "5000",
        "sanction_date": "01012020",
    }

    def test_compliant_status_10_passes(self):
        assert cl.validate_annexure_b(self.SOLD_TO_ARC_OK) == []

    def test_compliant_status_11_passes(self):
        assert cl.validate_annexure_b(self.PURCHASED_OK) == []

    def test_non_arc_statuses_are_untouched(self):
        assert cl.validate_annexure_b({"account_status": "01"}) == []
        assert cl.validate_annexure_b({"account_status": None}) == []

    @pytest.mark.parametrize(
        "override,expected_code",
        [
            ({"current_balance": "500"}, "CR11_ANNEXURE_B"),
            ({"amount_overdue": "5"}, "CR17_ANNEXURE_B"),
            ({"asset_classification_dpd": "0001"}, "CR15_ANNEXURE_B"),
            ({"account_status_date": None}, "CR27_ANNEXURE_B"),
        ],
    )
    def test_status_10_violations(self, override, expected_code):
        cr = dict(self.SOLD_TO_ARC_OK, **override)
        issues = cl.validate_annexure_b(cr)
        assert [i.code for i in issues] == [expected_code]
        assert "Annexure B" in issues[0].message

    @pytest.mark.parametrize(
        "override,expected_code",
        [
            ({"current_balance": "0"}, "CR11_ANNEXURE_B"),
            ({"amount_overdue": "0"}, "CR17_ANNEXURE_B"),
            ({"sanction_date": None}, "CR04_ANNEXURE_B"),
        ],
    )
    def test_status_11_violations(self, override, expected_code):
        cr = dict(self.PURCHASED_OK, **override)
        issues = cl.validate_annexure_b(cr)
        assert [i.code for i in issues] == [expected_code]

    def test_blank_amounts_are_not_an_annexure_b_finding(self):
        # Missing Required amounts are a missingness problem owned by other
        # rules; Annexure B numeric checks only judge values that parse.
        cr = dict(self.SOLD_TO_ARC_OK, current_balance=None)
        assert cl.validate_annexure_b(cr) == []


class TestClustersOverTheFixture:
    def test_sample_produces_no_cluster_issues(self):
        # Both facilities are status '01'/blank, wilful default '0'/blank,
        # suit '00'/blank; borrower 1 (Partnership 40) has Partner (30)
        # relationships, borrower 2 (Private Ltd 11) Independent Directors
        # (53) — all annexure-clean. The fixture's defects live in field
        # values and line structure, pinned in TestSampleDirt.
        legal_constitution = None
        issues = []
        for identifier, values in codec.decode_file(
            FIXTURE.read_bytes(), seg.SEGMENT_SPECS
        ):
            if identifier == "BS":
                legal_constitution = values["legal_constitution"]
            elif identifier == "RS":
                issues += cl.validate_annexure_d(
                    legal_constitution, values["relationship"]
                )
            elif identifier == "CR":
                issues += cl.validate_wilful_default_cluster(values)
                issues += cl.validate_suit_filed_cluster(values)
                issues += cl.validate_annexure_b(values)
        assert issues == []
