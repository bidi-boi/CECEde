"""Step 8: DQI v1 heuristic scoring (build brief Section 9)."""

from cecede.consumer.assemble import assemble_record
from cecede.consumer.dqi import (
    TIER_CLEAN,
    TIER_FIELD,
    TIER_REJECTED,
    TIER_SEGMENT,
    ConsumerDQIScorer,
)
from cecede.consumer.segments import AddressSegment, IdentificationSegment
from cecede.tests.test_consumer_record_assembly import (
    make_address,
    make_header,
    make_record,
)

scorer = ConsumerDQIScorer()


def validated(record):
    return assemble_record(record, make_header())


class TestRecordScore:
    def test_complete_record_scores_100(self):
        assert scorer.score_record(validated(make_record())) == 100

    def test_no_strong_id_costs_15(self):
        record = make_record()
        record.ids = [IdentificationSegment(id_type="03", id_number="ABC/123456/7")]
        assert scorer.score_record(validated(record)) == 85

    def test_junk_address_placeholder_costs_10_each(self):
        record = make_record()
        record.addresses[0].line2 = "SAME AS ABOVE"
        assert scorer.score_record(validated(record)) == 90

        record.addresses[0].line3 = "n/a"
        assert scorer.score_record(validated(record)) == 80

    def test_missing_core_richness_fields_cost_2_each(self):
        record = make_record()
        record.account.income = None
        record.account.net_gross_indicator = None
        record.account.monthly_annual_indicator = None
        assert scorer.score_record(validated(record)) == 98

        record.account.occupation_code = None
        record.account.rate_of_interest = None
        record.account.payment_frequency = None
        assert scorer.score_record(validated(record)) == 92

    def test_hard_failed_field_is_not_double_penalized(self):
        record = make_record()
        record.account.income = "0"  # hard FIELD failure TL47_ZERO drops income
        result = validated(record)
        assert result.record.account.income is None
        # 100, not 98: the zero income was already penalized by hard validation
        assert scorer.score_record(result) == 100

    def test_score_clamps_at_zero(self):
        record = make_record()
        record.ids = []
        record.addresses = [
            make_address(line2="SAME AS ABOVE", line3="N/A", line4="NIL", line5="-"),
            make_address(line1="SAME AS ABOVE", line2="NONE", line3="NA", line4=".", line5="N/A"),
        ]
        assert scorer.score_record(validated(record)) == 0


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
        assert result.batch_dqi == 100.0  # three surviving records, all rich
        assert result.tier_percentages()[TIER_REJECTED] == 25.0

    def test_rejected_records_do_not_drag_the_average(self):
        rejected = make_record()
        rejected.name.name_field1 = "A. B."
        result = scorer.score_batch([validated(rejected)])
        assert result.batch_dqi is None
        assert result.tier_counts[TIER_REJECTED] == 1
