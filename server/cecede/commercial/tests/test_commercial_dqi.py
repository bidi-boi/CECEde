"""Commercial DQI scorer (Annex VI) — weights, predicates, both conditionals.

Perfect-data helpers build one clean borrower block; each test then breaks
exactly one thing and asserts the point movement it should cost. The real
sample fixture is scored end-to-end at the bottom and its DQI pinned.
"""

from pathlib import Path

import pytest

from cecede.commercial import dqi, pipeline
from cecede.commercial.dqi import (
    BASE_WEIGHTS,
    CREDIT_FACILITY_WEIGHTS,
    REALLOCATED_WEIGHTS,
    RELATIONSHIP_WEIGHTS,
    BorrowerBlock,
    CommercialDQIScorer,
    CreditFacility,
    group_borrower_blocks,
)
from cecede.commercial.segments import SEGMENT_SPECS
from cecede.core import delimited_codec as codec

FIXTURE = Path(__file__).resolve().parents[4] / "fixtures" / "commercial_sample.txt"


def clean_bs(**overrides):
    return {
        "borrower_name": "New Hotel",
        "pan": "AAFFN1234Q",
        "cin": None, "tin": None, "service_tax_number": None,
        "legal_constitution": "40",       # Partnership
        "business_category": "01",
        "business_industry_type": "06",
        "class_of_activity_1": "12345",
        **overrides,
    }


def clean_address_block(**overrides):
    return {
        "address_line1": "EAST NADA ROAD", "address_line2": None,
        "address_line3": None,
        "city_town": "THRISSUR", "pin_code": "680101", "state_ut": "17",
        "mobile_numbers": "9876543210",
        "telephone_numbers": None, "telephone_area_code": None,
        **overrides,
    }


def clean_rs(**overrides):
    return clean_address_block() | {
        "relationship": "30",             # Partner — Annexure D-valid for 40
        "pan": "AADPH8049Q", "cin": None, "passport_number": None, "din": None,
        **overrides,
    }


def clean_gs(**overrides):
    return clean_address_block() | {
        "pan": "AADPH8049Q", "cin": None, "passport_number": None, "din": None,
        **overrides,
    }


def clean_cr(**overrides):
    return {
        "credit_type": "9002",
        "asset_classification_dpd": "0001",
        "sanction_date": "01012024",
        "suit_filed_status": "00",
        "wilful_default_status": "0",
        "account_status": "01",
        **overrides,
    }


def block(bs=None, addresses=None, relationships=None, facilities=None):
    # Empty tuples are meaningful (a borrower with no AS/RS/GS), so only
    # None falls back to the clean defaults.
    if addresses is None:
        addresses = [clean_address_block()]
    if relationships is None:
        relationships = [clean_rs()]
    if facilities is None:
        facilities = [CreditFacility(clean_cr(), (clean_gs(),))]
    return BorrowerBlock(
        borrower=bs or clean_bs(),
        addresses=tuple(addresses),
        relationships=tuple(relationships),
        facilities=tuple(facilities),
        reporting_cycle_date="28022026",
    )


MIDDLE = CommercialDQIScorer(member_layer="Middle")
BASE = CommercialDQIScorer(member_layer="Base")


class TestWeightTables:
    def test_both_branches_total_100(self):
        assert sum(BASE_WEIGHTS.values()) == 100
        assert sum(REALLOCATED_WEIGHTS.values()) == 100

    def test_reallocation_touches_exactly_relationship_and_guarantor(self):
        changed = {k for k in BASE_WEIGHTS if BASE_WEIGHTS[k] != REALLOCATED_WEIGHTS[k]}
        assert changed == {"Relationship", "Guarantor"}

    def test_relationship_distribution_is_not_a_uniform_scaling(self):
        reported = RELATIONSHIP_WEIGHTS["guarantor_reported"]
        not_reported = RELATIONSHIP_WEIGHTS["guarantor_not_reported"]
        deltas = {k: not_reported[k] - reported[k] for k in reported}
        assert deltas.pop("relationship_related_type") == 5
        assert deltas.pop("pan_cin_passport_din") == 0   # untouched at 5
        assert set(deltas.values()) == {1}               # five attributes +1

    def test_wilful_exemption_self_cancels(self):
        applicable = CREDIT_FACILITY_WEIGHTS["wilful_defaulter_applicable"]
        exempt = CREDIT_FACILITY_WEIGHTS["wilful_defaulter_exempt"]
        assert sum(applicable.values()) == sum(exempt.values()) == 35
        assert exempt["asset_classification_dpd"] - applicable["asset_classification_dpd"] == 3
        assert applicable["wilful_default"] - exempt["wilful_default"] == 3

    def test_member_layer_is_validated(self):
        with pytest.raises(AssertionError):
            CommercialDQIScorer(member_layer="NBFC-ML")


class TestPerfectBorrower:
    def test_scores_100(self):
        assert MIDDLE.score_record(block()) == 100

    def test_scores_100_under_both_conditionals_at_once(self):
        # No GS anywhere AND a Base-layer member: weights reallocate twice
        # but perfect data must still reach exactly 100.
        b = block(facilities=[CreditFacility(clean_cr(), ())])
        assert BASE.score_record(b) == 100


class TestAddressCategory:
    @pytest.mark.parametrize(
        "overrides,lost",
        [
            ({"address_line1": "abc"}, 3),                    # < 5 chars
            ({"address_line1": "SAME AS ABOVE"}, 3),          # junk
            ({"address_line1": "EAST NADA", "address_line2": "!!! ---"}, 3),
            ({"city_town": None}, 3),
            ({"city_town": "AB"}, 3),                         # < 3 chars
            ({"city_town": "zZzZz".upper()}, 3),              # junk list
            ({"pin_code": "6801"}, 3),
            ({"pin_code": "68010A"}, 3),
            ({"state_ut": "37"}, 3),                          # not in 8.6
            ({"state_ut": None}, 3),
            ({"mobile_numbers": None}, 3),                    # no phone at all
        ],
    )
    def test_each_defect_costs_its_weight(self, overrides, lost):
        b = block(addresses=[clean_address_block(**overrides)])
        assert MIDDLE.score_record(b) == 100 - lost

    def test_landline_needs_its_std_code(self):
        with_std = clean_address_block(
            mobile_numbers=None, telephone_numbers="2427100", telephone_area_code="0487"
        )
        without_std = clean_address_block(
            mobile_numbers=None, telephone_numbers="2427100", telephone_area_code=None
        )
        assert MIDDLE.score_record(block(addresses=[with_std])) == 100
        assert MIDDLE.score_record(block(addresses=[without_std])) == 97

    def test_proportional_across_two_addresses(self):
        # One of two addresses junk: the 3-point attribute halves -> 98.5,
        # rounded to int at the record level.
        b = block(addresses=[clean_address_block(),
                             clean_address_block(address_line1="NONE")])
        assert MIDDLE.score_record(b) == 98  # 100 - 1.5 rounds to 98

    def test_no_addresses_earn_nothing(self):
        assert MIDDLE.score_record(block(addresses=[])) == 85


class TestBorrowerCategory:
    def test_others_codes_are_excluded(self):
        assert MIDDLE.score_record(block(bs=clean_bs(business_category="07"))) == 98
        assert MIDDLE.score_record(block(bs=clean_bs(business_industry_type="11"))) == 98

    def test_identifier_gate_is_binary_ten_points(self):
        no_ids = clean_bs(pan=None)
        assert MIDDLE.score_record(block(bs=no_ids)) == 90

    def test_malformed_pan_with_no_other_identifier_fails_the_gate(self):
        # Pinned reading: present-and-valid vs everything else.
        assert MIDDLE.score_record(block(bs=clean_bs(pan="XXXX"))) == 90

    def test_another_identifier_type_satisfies_the_gate(self):
        # TIN has no MCA/NSDL format source in docs/ — counts on presence.
        assert MIDDLE.score_record(block(bs=clean_bs(pan="XXXX", tin="T123"))) == 100

    def test_class_of_activity_and_legal_constitution(self):
        assert MIDDLE.score_record(block(bs=clean_bs(class_of_activity_1=None))) == 98
        assert MIDDLE.score_record(block(bs=clean_bs(legal_constitution="99"))) == 96


class TestRelationshipCategory:
    def test_relationship_60_is_excluded(self):
        b = block(relationships=[clean_rs(relationship="60")])
        assert MIDDLE.score_record(b) == 95  # 5-point attribute, reported branch

    def test_annexure_d_inconsistency_fails_the_attribute(self):
        # Shareholder (10) of a Partnership (40) borrower.
        b = block(relationships=[clean_rs(relationship="10")])
        assert MIDDLE.score_record(b) == 95

    def test_id_row_accepts_din_on_presence(self):
        b = block(relationships=[clean_rs(pan=None, din="01234567")])
        assert MIDDLE.score_record(b) == 100


class TestGuarantorConditional:
    def test_one_facility_without_gs_zeroes_guarantor_and_reallocates(self):
        # Two facilities, one with a (perfect) GS, one without: Guarantor
        # is zeroed for the borrower, Relationship scores from its
        # 30-point column - perfect data still totals 100.
        b = block(facilities=[
            CreditFacility(clean_cr(), (clean_gs(),)),
            CreditFacility(clean_cr(), ()),
        ])
        assert MIDDLE.score_record(b) == 100

    def test_reallocated_relationship_defect_costs_more(self):
        # relationship_related_type is 10 points in the reallocated branch.
        b = block(
            relationships=[clean_rs(relationship="60")],
            facilities=[CreditFacility(clean_cr(), ())],
        )
        assert MIDDLE.score_record(b) == 90

    def test_guarantor_defects_cost_nothing_once_zeroed(self):
        junk = clean_gs(address_line1="NONE", pin_code="X")
        b = block(facilities=[
            CreditFacility(clean_cr(), (junk,)),
            CreditFacility(clean_cr(), ()),
        ])
        assert MIDDLE.score_record(b) == 100

    def test_guarantor_pin_state_is_one_conjunctive_attribute(self):
        # Valid pin, invalid state: the combined 2-point attribute fails
        # whole - no partial credit inside it (pinned).
        b = block(facilities=[CreditFacility(clean_cr(), (clean_gs(state_ut="99"),))])
        assert MIDDLE.score_record(b) == 98


class TestCreditFacilityCategory:
    @pytest.mark.parametrize(
        "overrides,lost",
        [
            ({"credit_type": "9999"}, 8),          # Others excluded
            ({"credit_type": "0101"}, 8),          # not in 8.9
            ({"asset_classification_dpd": "2000"}, 8),
            ({"sanction_date": "2024-01-01"}, 3),
            ({"sanction_date": "01032026"}, 3),    # after reporting date
            ({"suit_filed_status": None}, 3),      # unreported
            ({"suit_filed_status": "99"}, 3),
            ({"wilful_default_status": "9"}, 3),
            ({"account_status": "13"}, 10),
        ],
    )
    def test_each_defect_costs_its_weight(self, overrides, lost):
        b = block(facilities=[CreditFacility(clean_cr(**overrides), (clean_gs(),))])
        assert MIDDLE.score_record(b) == 100 - lost

    def test_dpd_arm_is_valid(self):
        b = block(facilities=[
            CreditFacility(clean_cr(asset_classification_dpd="1214"), (clean_gs(),))
        ])
        assert MIDDLE.score_record(b) == 100

    def test_base_layer_exemption_moves_the_wilful_points(self):
        bad_wilful = CreditFacility(clean_cr(wilful_default_status="9"), (clean_gs(),))
        bad_asset = CreditFacility(
            clean_cr(asset_classification_dpd="2000"), (clean_gs(),)
        )
        # Exempt: wilful defects cost nothing, asset defects cost 11 not 8.
        assert BASE.score_record(block(facilities=[bad_wilful])) == 100
        assert BASE.score_record(block(facilities=[bad_asset])) == 89
        assert MIDDLE.score_record(block(facilities=[bad_wilful])) == 97

    def test_proportional_across_facilities(self):
        # One of two facilities with an invalid credit type: -4 of 8.
        b = block(facilities=[
            CreditFacility(clean_cr(), (clean_gs(),)),
            CreditFacility(clean_cr(credit_type="9999"), (clean_gs(),)),
        ])
        assert MIDDLE.score_record(b) == 96


class TestFactoring9026:
    def test_all_9026_without_rs_renormalizes_without_relationship(self):
        # Perfect data, no RS: Relationship excluded, remainder scales
        # back to 100 (weight base 80: 15+20+10+35).
        b = block(
            relationships=[],
            facilities=[CreditFacility(clean_cr(credit_type="9026"), (clean_gs(),))],
        )
        assert MIDDLE.score_record(b) == 100

    def test_renormalized_defects_scale_up(self):
        # Same block, invalid account status: 10 of 80 -> 12.5 -> 88.
        b = block(
            relationships=[],
            facilities=[
                CreditFacility(
                    clean_cr(credit_type="9026", account_status="99"), (clean_gs(),)
                )
            ],
        )
        assert MIDDLE.score_record(b) == 88

    def test_mixed_credit_types_keep_relationship_mandatory(self):
        # One non-9026 facility: no exclusion, the missing RS costs the
        # whole 20-point category.
        b = block(
            relationships=[],
            facilities=[
                CreditFacility(clean_cr(credit_type="9026"), (clean_gs(),)),
                CreditFacility(clean_cr(), (clean_gs(),)),
            ],
        )
        assert MIDDLE.score_record(b) == 80

    def test_9026_with_rs_reported_scores_normally(self):
        b = block(
            facilities=[CreditFacility(clean_cr(credit_type="9026"), (clean_gs(),))]
        )
        assert MIDDLE.score_record(b) == 100


class TestGrouping:
    def test_sample_fixture_groups_into_two_borrowers(self):
        decoded = codec.decode_file(FIXTURE.read_bytes(), SEGMENT_SPECS)
        blocks = group_borrower_blocks(decoded)
        assert len(blocks) == 2
        for b in blocks:
            assert b.reporting_cycle_date is not None
            assert b.addresses and b.relationships and b.facilities
        assert [len(b.facilities) for b in blocks] == [1, 1]

    def test_gs_attaches_to_its_facility(self):
        decoded = codec.decode_file(FIXTURE.read_bytes(), SEGMENT_SPECS)
        blocks = group_borrower_blocks(decoded)
        assert all(
            gs.get("guarantor_type") is not None
            for b in blocks
            for f in b.facilities
            for gs in f.guarantors
        )


class TestBatch:
    def test_batch_averages_and_counts(self):
        blocks = [block(), block(bs=clean_bs(business_category="07"))]
        quality = MIDDLE.score_batch(blocks)
        assert quality.batch_dqi == 99.0
        assert quality.record_count == 2
        assert quality.tier_counts == {}

    def test_empty_batch_has_no_score(self):
        quality = MIDDLE.score_batch([])
        assert quality.batch_dqi is None
        assert quality.record_count == 0


class TestSampleFixtureEndToEnd:
    """The real sample, scored. Pinned so the numbers only move when a rule
    consciously changes — same discipline as the pipeline's inventory."""

    def blocks(self):
        decoded = codec.decode_file(FIXTURE.read_bytes(), SEGMENT_SPECS)
        return group_borrower_blocks(decoded)

    def test_sample_scores_are_pinned(self):
        # Verified attribute by attribute against the fixture's known dirt.
        # New Hotel, 72 = 100 - 4 (Others-coded category+industry) - 4 (the
        # GOPI RS line's dropped fields: city/pin/state/telephone at half,
        # 1 each) - 1 (one of two GS with the extra-delimiter shift leaving
        # THRISSUR in the state slot: half of Pin+State's 2) - 19 (the CR
        # field shift: 9-char sanction date, and suit/wilful/status all
        # displaced). Noble Company, 93 = 100 - 4 (same Others codes) - 3
        # (its 9-char sanction date). Both BS PANs are placeholders, but the
        # 10-point identifier gate still passes on the pinned presence-only
        # reading: each borrower reports another identifier (service tax /
        # CIN).
        scores = [MIDDLE.score_record(b) for b in self.blocks()]
        assert scores == [72, 93]

    def test_sample_dirt_lines_up(self):
        # The DQI hits above must trace to pipeline-pinned dirt, not to
        # scoring artifacts: the shifted GS state slot and the CR/RS shifts
        # are all in the pinned inventory.
        issues = pipeline.validate_file(FIXTURE.read_bytes())
        codes = {i.code for i in issues}
        assert "GS29_INVALID_CODE" in codes
        assert "CR04_DATE_LENGTH" in codes
        assert {"RS31_REQUIRED_FOR_TYPE", "RS32_REQUIRED_FOR_TYPE"} <= codes
