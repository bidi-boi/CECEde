"""Consumer DQI v2: RBI Annex V scoring.

Each Annex V attribute is worth 20 points in its half (Demographics or Trade
Data); a record's DQI is the average of the two halves. Every interpretation
call listed in consumer/dqi.py's docstring is pinned by a test here.

Two kinds of test live here:

* Attribute tests call one attribute check directly on a raw record. Many
  values Annex V scores as 0 never reach the scorer, because hard validation
  drops them first (a 5-digit phone, a PIN that doesn't match the state), so
  the check itself has to be tested in isolation.
* Scoring tests go through hard validation first (``validated``), the way
  the CLI runs, to pin how the two layers interact.
"""

import pytest

from cecede.consumer import dqi
from cecede.consumer.assemble import assemble_record
from cecede.consumer.dqi import (
    ATTRIBUTE_LABELS,
    DEMOGRAPHIC_ATTRIBUTES,
    TIER_CLEAN,
    TIER_FIELD,
    TIER_REJECTED,
    TIER_SEGMENT,
    TRADE_ATTRIBUTES,
    ConsumerDQIScorer,
)
from cecede.consumer.segments import (
    AddressSegment,
    IdentificationSegment,
    TelephoneSegment,
)
from cecede.tests.test_consumer_record_assembly import (
    make_address,
    make_header,
    make_record,
)

scorer = ConsumerDQIScorer()
VALID_UID = "123456789010"   # passes the Verhoeff check digit hard validation runs


def validated(record):
    return assemble_record(record, make_header())


def with_ids(*ids):
    record = make_record()
    record.ids = [IdentificationSegment(id_type=t, id_number=n) for t, n in ids]
    return record


# --------------------------------------------------------------------------
# Structure and arithmetic
# --------------------------------------------------------------------------


class TestStructure:
    def test_ten_attributes_twenty_points_each(self):
        assert dqi.ATTRIBUTE_WEIGHT == 20
        assert len(DEMOGRAPHIC_ATTRIBUTES) == 5 and len(TRADE_ATTRIBUTES) == 5
        assert set(ATTRIBUTE_LABELS) == set(DEMOGRAPHIC_ATTRIBUTES) | set(TRADE_ATTRIBUTES)

    def test_complete_record_scores_100_in_both_halves(self):
        q = scorer.record_quality(validated(make_record()))
        assert all(q.attributes.values())
        assert (q.demographics, q.trade, q.score) == (100, 100, 100)

    def test_one_failed_attribute_costs_20_in_its_half_and_10_overall(self):
        record = make_record()
        record.telephones = []
        q = scorer.record_quality(validated(record))
        assert (q.demographics, q.trade, q.score) == (80, 100, 90)

    def test_halves_are_independent(self):
        q = dqi.RecordQuality({
            **{k: True for k in DEMOGRAPHIC_ATTRIBUTES},
            **{k: False for k in TRADE_ATTRIBUTES},
        })
        assert (q.demographics, q.trade, q.score) == (100, 0, 50)


# --------------------------------------------------------------------------
# Demographics attributes (checked directly on raw records)
# --------------------------------------------------------------------------


class TestName:
    @pytest.mark.parametrize("fields,ok", [
        (("AMIT KUMAR",), True),
        (("A KUMAR",), True),               # one token with 2+ letters is enough
        (("AMIT", "KUMAR"), True),          # tokens count across name fields
        (("AMIT",), False),                 # minimum 2 tokens
        (("A K",), False),                  # no token with 2 letters
        (("AMIT KUMAR2",), False),          # no numerals
    ])
    def test_conditions(self, fields, ok):
        record = make_record()
        names = list(fields) + [None] * (5 - len(fields))
        (record.name.name_field1, record.name.name_field2, record.name.name_field3,
         record.name.name_field4, record.name.name_field5) = names
        assert dqi.name_ok(record) is ok


class TestDob:
    @pytest.mark.parametrize("dob,ok", [
        ("15051990", True),
        ("31121997", True),
        ("01011998", False),   # "earlier than Jan 1, 1998" is strict
        ("15051999", False),
        ("02011928", True),
        ("01011928", False),   # "later than Jan 1, 1928" is strict
        ("31121927", False),
        ("1990-05-15", False), # not ddmmyyyy
        (None, False),
    ])
    def test_bounds_are_fixed_and_strict(self, dob, ok):
        record = make_record()
        record.name.date_of_birth = dob
        assert dqi.dob_ok(record) is ok

    def test_born_after_1997_is_valid_data_but_scores_zero(self):
        # Hard validation accepts the record; only the DQI attribute fails.
        record = make_record()
        record.name.date_of_birth = "15051999"
        result = validated(record)
        assert not result.rejected
        assert not scorer.record_quality(result).attributes["dob"]


class TestIdentifier:
    @pytest.mark.parametrize("ids,ok", [
        ((("01", "ABCPX1234F"),), True),    # PAN, 4th character P
        ((("01", "ABCHX1234F"),), True),    # PAN, 4th character H
        ((("01", "ABCCX1234F"),), False),   # PAN, 4th character C (company)
        ((("01", "ABCPX123F"),), False),    # PAN, 9 characters
        ((("03", "ABC/123456/7"),), True),  # Voter ID, 12 characters
        ((("03", "ABC1234567"),), True),    # Voter ID, 10 characters
        ((("03", "MT/08/039/0060725"),), False),  # 17 characters: over 14
        ((("03", "1BC1234567"),), False),   # first 2 not letters
        ((("06", VALID_UID),), True),
        ((("06", "12345678901"),), False),  # 11 digits
        ((("02", "J1234567"),), False),     # passport does not count
        ((("02", "J1234567"), ("06", VALID_UID)), True),  # any one is enough
    ])
    def test_conditions(self, ids, ok):
        assert dqi.identifier_ok(with_ids(*ids)) is ok

    def test_voter_id_only_record_scores_full_identifier(self):
        # v1 got this backwards: it penalized a Voter-ID-only record.
        result = validated(with_ids(("03", "ABC/123456/7")))
        assert not result.rejected
        assert scorer.record_quality(result).attributes["identifier"]

    def test_passport_only_record_scores_zero_identifier(self):
        # v1 got this backwards too: it gave a passport-only record full marks.
        result = validated(with_ids(("02", "J1234567")))
        assert not result.rejected
        assert not scorer.record_quality(result).attributes["identifier"]


class TestPincode:
    @pytest.mark.parametrize("pin,ok", [
        ("411001", True),
        ("111111", False),     # all digits the same
        ("000000", False),
        ("123456", False),
        ("411000", False),     # last 3 zeros: printed on the Phone row in the annex
        ("41100", False),
        ("41100A", False),
        (None, False),
    ])
    def test_conditions(self, pin, ok):
        record = make_record()
        record.addresses = [make_address(pin_code=pin)]
        assert dqi.pincode_ok(record) is ok

    def test_any_one_address_is_enough(self):
        record = make_record()
        record.addresses = [make_address(pin_code="411000"), make_address(pin_code="411001")]
        assert dqi.pincode_ok(record)


class TestPhone:
    @pytest.mark.parametrize("number,ok", [
        ("12345", True),       # minimum 5 numerals
        ("1234", False),
        ("98220-98220", False),
        (None, False),
    ])
    def test_conditions(self, number, ok):
        record = make_record()
        record.telephones = [TelephoneSegment(telephone_number=number, telephone_type="00")]
        assert dqi.phone_ok(record) is ok

    def test_no_phone_fails(self):
        record = make_record()
        record.telephones = []
        assert not dqi.phone_ok(record)


# --------------------------------------------------------------------------
# Trade data attributes
# --------------------------------------------------------------------------


class TestDpdOrAssetClassification:
    @pytest.mark.parametrize("dpd,asset,ok", [
        ("000", None, True),
        (None, "05", True),
        ("030", "01", True),
        (None, None, False),
        ("", "  ", False),
        ("XXX", None, False),   # DPD must be numeric
        (None, "06", False),    # asset classification must be 01-05
    ])
    def test_conditions(self, dpd, asset, ok):
        record = make_record()
        record.account.days_past_due = dpd
        record.account.asset_classification = asset
        assert dqi.dpd_or_asset_classification_ok(record) is ok


class TestOtherTradeAttributes:
    def test_high_credit_availability(self):
        record = make_record()
        assert dqi.high_credit_ok(record)
        record.account.high_credit = None
        assert not dqi.high_credit_ok(record)

    def test_date_opened_must_be_ddmmyyyy(self):
        record = make_record()
        assert dqi.date_opened_ok(record)
        record.account.date_opened = "2020-01-10"
        assert not dqi.date_opened_ok(record)

    def test_zero_balance_counts_as_reported(self):
        record = make_record()
        record.account.current_balance = "0"
        result = validated(record)
        assert not result.rejected
        assert scorer.record_quality(result).attributes["balance"]

    def test_missing_balance_fails(self):
        record = make_record()
        record.account.current_balance = None
        assert not dqi.balance_ok(record)

    def test_account_type_other_fails(self):
        record = make_record()
        record.account.account_type = "00"
        result = validated(record)
        assert not result.rejected
        assert not scorer.record_quality(result).attributes["account_type"]

    def test_named_others_product_codes_pass(self):
        # 43 = "Microfinance - Others": a real product code, not the 00 "Other" bucket.
        record = make_record()
        record.account.account_type = "43"
        result = validated(record)
        assert not result.rejected
        assert scorer.record_quality(result).attributes["account_type"]


# --------------------------------------------------------------------------
# Interaction with hard validation
# --------------------------------------------------------------------------


class TestHardValidationInteraction:
    def test_a_value_hard_validation_dropped_counts_as_missing(self):
        # A company PAN is dropped from a consumer record (ID02_PAN_IGNORED),
        # so the identifier attribute sees no ID at all.
        result = validated(with_ids(("01", "ABCCX1234F")))
        assert not result.rejected
        assert not result.record.ids
        assert not scorer.record_quality(result).attributes["identifier"]

    def test_missing_dob_is_a_field_drop_and_scores_zero(self):
        record = make_record()
        record.name.date_of_birth = None
        result = validated(record)
        assert not result.rejected
        assert not scorer.record_quality(result).attributes["dob"]


class TestOldHeuristicSignalsNoLongerScore:
    def test_junk_address_lines_do_not_cost_points(self):
        record = make_record()
        record.addresses[0].line2 = "SAME AS ABOVE"
        record.addresses[0].line3 = "N/A"
        assert scorer.score_record(validated(record)) == 100

    def test_missing_richness_fields_do_not_cost_points(self):
        record = make_record()
        for attr in ("income", "net_gross_indicator", "monthly_annual_indicator",
                     "occupation_code", "rate_of_interest", "payment_frequency"):
            setattr(record.account, attr, None)
        assert scorer.score_record(validated(record)) == 100


# --------------------------------------------------------------------------
# Batch
# --------------------------------------------------------------------------


class TestBatchScore:
    def test_batch_average_and_tier_split(self):
        clean = make_record()

        field_tier = make_record()
        field_tier.telephones[0].telephone_extension = "12-3"

        segment_tier = make_record()
        segment_tier.addresses = [make_address(), AddressSegment(line1="X")]

        rejected = make_record()
        rejected.name.name_field1 = "A. B."

        result = scorer.score_batch([validated(r) for r in (clean, field_tier, segment_tier, rejected)])
        assert result.record_count == 4
        assert result.tier_counts == {
            TIER_CLEAN: 1, TIER_FIELD: 1, TIER_SEGMENT: 1, TIER_REJECTED: 1,
        }
        assert result.batch_dqi == 100.0
        assert result.tier_percentages()[TIER_REJECTED] == 25.0

    def test_halves_and_attribute_pass_rates(self):
        full = make_record()
        no_phone = make_record()
        no_phone.telephones = []
        result = scorer.score_batch([validated(full), validated(no_phone)])
        assert result.demographics_dqi == 90.0      # (100 + 80) / 2
        assert result.trade_dqi == 100.0
        assert result.batch_dqi == 95.0             # Section 20(2): average of the halves
        assert result.attribute_pass_rates["phone"] == 50.0
        assert result.attribute_pass_rates["name"] == 100.0

    def test_account_type_share_of_other_scales_the_attribute(self):
        # "1-% of others": 1 of 4 records reported as Other -> 75% pass rate.
        records = [make_record() for _ in range(4)]
        records[0].account.account_type = "00"
        result = scorer.score_batch([validated(r) for r in records])
        assert result.attribute_pass_rates["account_type"] == 75.0

    def test_rejected_records_do_not_drag_the_average(self):
        rejected = make_record()
        rejected.name.name_field1 = "A. B."
        result = scorer.score_batch([validated(rejected)])
        assert result.batch_dqi is None
        assert result.demographics_dqi is None and result.trade_dqi is None
        assert result.tier_counts[TIER_REJECTED] == 1
