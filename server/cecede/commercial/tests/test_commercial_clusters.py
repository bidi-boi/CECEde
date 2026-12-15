"""Sprints 2-3: coordinated cluster validators + the annexure rule tables."""

from pathlib import Path

import pytest

from cecede.commercial import clusters as cl
from cecede.commercial import reference_data as rd
from cecede.commercial import segments as seg
from cecede.core import delimited_codec as codec
from cecede.core.severity import Severity

FIXTURE = Path(__file__).resolve().parents[4] / "fixtures" / "commercial_sample.txt"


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


class TestRSTypeBranch:
    ENTITY_OK = {
        "related_type": "1",
        "business_entity_name": "New Hotel",
        "business_category": "07",
        "business_industry_type": "11",
        "pan": "AAFFN1234Q",
        "state_ut": "17",
        "pin_code": "680101",
    }
    INDIVIDUAL_OK = {
        "related_type": "2",
        "full_name": "RAJU",
        "gender": "01",
        "date_of_birth": "01011980",
        "state_ut": "17",
        "pin_code": "680101",
    }

    def test_complete_entity_in_india_passes(self):
        assert cl.validate_rs_type_branch(self.ENTITY_OK) == []

    def test_complete_resident_individual_passes(self):
        assert cl.validate_rs_type_branch(self.INDIVIDUAL_OK) == []

    def test_bare_entity_in_india_reports_every_type_requirement(self):
        issues = cl.validate_rs_type_branch({"related_type": "1"})
        assert [i.code for i in issues] == [
            "RS05_REQUIRED_FOR_TYPE",   # Business Entity Name
            "RS06_REQUIRED_FOR_TYPE",   # Business Category
            "RS07_REQUIRED_FOR_TYPE",   # Business/Industry Type
            "RS14_REQUIRED_FOR_TYPE",   # PAN — field 14's Type=1 arm
            "RS31_REQUIRED_FOR_TYPE",   # State/UT
            "RS32_REQUIRED_FOR_TYPE",   # Pin Code
        ]

    def test_bare_resident_individual_reports_every_type_requirement(self):
        issues = cl.validate_rs_type_branch({"related_type": "2"})
        assert [i.code for i in issues] == [
            "RS09_REQUIRED_FOR_TYPE",   # Full Name
            "RS10_REQUIRED_FOR_TYPE",   # Gender
            "RS13_REQUIRED_FOR_TYPE",   # Date of Birth
            "RS31_REQUIRED_FOR_TYPE",   # State/UT
            "RS32_REQUIRED_FOR_TYPE",   # Pin Code
        ]

    def test_entity_outside_india_needs_no_pan_state_or_pin(self):
        rs = {
            "related_type": "3",
            "business_entity_name": "X GmbH",
            "business_category": "07",
            "business_industry_type": "11",
        }
        assert cl.validate_rs_type_branch(rs) == []

    def test_nri_individual_needs_no_state_or_pin(self):
        rs = {
            "related_type": "4",
            "full_name": "RAJU",
            "gender": "01",
            "date_of_birth": "01011980",
        }
        assert cl.validate_rs_type_branch(rs) == []

    def test_missing_type_is_not_the_branchs_finding(self):
        # A blank Required field belongs to general requirement enforcement;
        # without a type there is nothing to branch on.
        assert cl.validate_rs_type_branch({"related_type": None}) == []

    def test_out_of_domain_type_flagged_without_branching(self):
        issues = cl.validate_rs_type_branch({"related_type": "5"})
        assert [i.code for i in issues] == ["RS03_INVALID_CODE"]

    def test_severity_and_message(self):
        (issue,) = cl.validate_rs_type_branch(
            dict(self.INDIVIDUAL_OK, gender=None)
        )
        assert issue.code == "RS10_REQUIRED_FOR_TYPE"
        assert issue.severity is Severity.FIELD
        assert "Gender is required when Related Type is '2'" in issue.message


class TestGSTypeBranch:
    def test_complete_entity_passes(self):
        gs = {
            "guarantor_type": "1",
            "business_category": "07",
            "business_industry_type": "11",
            "guarantor_entity_name": "New Hotel",
        }
        assert cl.validate_gs_type_branch(gs) == []

    def test_bare_entity_reports_the_three_entity_fields(self):
        issues = cl.validate_gs_type_branch({"guarantor_type": "3"})
        assert [i.code for i in issues] == [
            "GS04_REQUIRED_FOR_TYPE",   # Business Category
            "GS05_REQUIRED_FOR_TYPE",   # Business/Industry Type
            "GS06_REQUIRED_FOR_TYPE",   # Guarantor Entity Name
        ]

    def test_individual_requires_only_full_name(self):
        # GS's Gender/DOB/State/Pin rows are When-Available in the source,
        # unlike RS's Conditional equivalents — no GS rows for them.
        assert cl.validate_gs_type_branch(
            {"guarantor_type": "2", "full_name": "RAJU"}
        ) == []
        issues = cl.validate_gs_type_branch({"guarantor_type": "4"})
        assert [i.code for i in issues] == ["GS08_REQUIRED_FOR_TYPE"]

    def test_out_of_domain_type_flagged_without_branching(self):
        issues = cl.validate_gs_type_branch({"guarantor_type": "0"})
        assert [i.code for i in issues] == ["GS03_INVALID_CODE"]
        assert "Guarantor Type" in issues[0].message


class TestRSIdCluster:
    ID_FIELDS = (
        "pan", "voter_id", "passport_number",
        "driving_licence_id", "uid", "ration_card_no",
    )

    @pytest.mark.parametrize("id_field", ID_FIELDS)
    @pytest.mark.parametrize("related_type", ["2", "4"])
    def test_any_single_id_satisfies_the_cluster(self, related_type, id_field):
        # Also the exact Type=4 reduction: a non-Passport, non-Licence ID
        # excuses both fields the source names for NRIs.
        rs = {"related_type": related_type, id_field: "SOME-ID-VALUE"}
        assert cl.validate_rs_id_cluster(rs) == []

    @pytest.mark.parametrize("related_type", ["2", "4"])
    def test_all_six_blank_yields_one_segment_scoped_finding(self, related_type):
        issues = cl.validate_rs_id_cluster({"related_type": related_type})
        assert len(issues) == 1
        assert issues[0].code == "RS_ID_REQUIRED"
        assert issues[0].severity is Severity.FIELD
        assert issues[0].field_tag is None
        assert "At least one of" in issues[0].message

    def test_nri_message_names_passport_and_licence(self):
        (issue,) = cl.validate_rs_id_cluster({"related_type": "4"})
        assert "Passport Number or Driving Licence ID" in issue.message

    @pytest.mark.parametrize("related_type", ["1", "3", None, "9"])
    def test_entity_missing_and_invalid_types_are_not_the_clusters_finding(
        self, related_type
    ):
        # Type=1's PAN duty and the type-domain check belong to the branch.
        assert cl.validate_rs_id_cluster({"related_type": related_type}) == []


class TestGSIdCluster:
    # Same shape as RS's cluster by design (brief 4.6, provisional): same
    # severity, same code family, no special-casing.

    @pytest.mark.parametrize("id_field", TestRSIdCluster.ID_FIELDS)
    @pytest.mark.parametrize("guarantor_type", ["2", "4"])
    def test_any_single_id_satisfies_the_cluster(self, guarantor_type, id_field):
        gs = {"guarantor_type": guarantor_type, id_field: "SOME-ID-VALUE"}
        assert cl.validate_gs_id_cluster(gs) == []

    @pytest.mark.parametrize("guarantor_type", ["2", "4"])
    def test_all_six_blank_yields_one_segment_scoped_finding(self, guarantor_type):
        issues = cl.validate_gs_id_cluster({"guarantor_type": guarantor_type})
        assert len(issues) == 1
        assert issues[0].code == "GS_ID_REQUIRED"
        assert issues[0].severity is Severity.FIELD
        assert issues[0].field_tag is None

    def test_mirrors_rs_cluster_exactly_except_the_segment(self):
        (gs_issue,) = cl.validate_gs_id_cluster({"guarantor_type": "2"})
        (rs_issue,) = cl.validate_rs_id_cluster({"related_type": "2"})
        assert gs_issue.severity is rs_issue.severity
        assert gs_issue.code.replace("GS", "RS", 1) == rs_issue.code
        assert gs_issue.message.replace("Guarantor Type", "Related Type") == rs_issue.message

    @pytest.mark.parametrize("guarantor_type", ["1", "3", None, "9"])
    def test_entity_missing_and_invalid_types_are_not_the_clusters_finding(
        self, guarantor_type
    ):
        assert cl.validate_gs_id_cluster({"guarantor_type": guarantor_type}) == []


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
