"""Step 2: segment schema tables faithfully transcribe spec Section 3."""

from dataclasses import fields as dc_fields

import pytest

from cecede.consumer import segments as seg
from cecede.core.tlv_codec import CharType, Framing, Requirement

MODEL_FOR_SPEC = {
    "PN": seg.NameSegment,
    "ID": seg.IdentificationSegment,
    "PT": seg.TelephoneSegment,
    "EC": seg.EmailSegment,
    "PA": seg.AddressSegment,
    "TL": seg.AccountSegment,
    "TH": seg.AccountHistorySegment,
}


class TestSegmentByteSums:
    """Golden fixture 2 (Section 8): max output length vs the spec's stated max."""

    @pytest.mark.parametrize(
        "name",
        ["HEADER", "PN", "ID", "EC", "PA", "TH", "ES", "TRLR"],
    )
    def test_computed_max_matches_declared(self, name):
        spec = seg.SEGMENT_SPECS[name]
        assert spec.max_bytes_computed() == spec.max_bytes_declared

    def test_pt_discrepancy_is_pinned(self):
        # SPEC INCONSISTENCY (see segments.py): overview says 28, the field
        # table's own lengths (F3+V20+V10+F2, TLV framed) sum to 51. If either
        # side of this assertion changes, the source data changed — re-check
        # with the bureau before touching it.
        spec = seg.SEGMENT_SPECS["PT"]
        assert spec.max_bytes_declared == 28
        assert spec.max_bytes_computed() == 51

    def test_tl_discrepancy_is_pinned(self):
        # SPEC INCONSISTENCY: overview says 433, listed field lengths sum 430.
        spec = seg.SEGMENT_SPECS["TL"]
        assert spec.max_bytes_declared == 433
        assert spec.max_bytes_computed() == 430

    def test_fixed_segment_sizes(self):
        assert seg.HEADER_SPEC.max_bytes_computed() == 146
        assert seg.ES_SPEC.max_bytes_computed() == 6
        assert seg.TRAILER_SPEC.max_bytes_computed() == 4


class TestSpecShape:
    def test_record_segment_order(self):
        assert seg.RECORD_SEGMENT_ORDER == ("PN", "ID", "PT", "EC", "PA", "TL", "TH", "ES")

    def test_reserved_tags_absent(self):
        tl_tags = {f.tag for f in seg.TL_SPEC.fields}
        assert not tl_tags & seg.TL_RESERVED_TAGS
        pn_tags = {f.tag for f in seg.PN_SPEC.fields}
        assert not pn_tags & seg.PN_RESERVED_TAGS

    def test_repeat_caps(self):
        assert seg.ID_SPEC.max_per_record == 8
        assert seg.PT_SPEC.max_per_record == 10
        assert seg.EC_SPEC.max_per_record == 10
        assert seg.PA_SPEC.max_per_record == 5
        assert seg.PN_SPEC.max_per_record == 1
        assert seg.TL_SPEC.max_per_record == 1
        assert seg.TH_SPEC.max_per_record == seg.TH_MAX_ENTRIES_PER_RECORD == 35

    def test_es_value_is_isolated_constant(self):
        assert seg.ES_END_CHARACTERS == "00"
        assert seg.ES_SPEC.tag_value_literal == "ES02" + seg.ES_END_CHARACTERS

    def test_segment_tag_values(self):
        assert seg.PN_SPEC.tag_value_literal == "N01"
        assert seg.TL_SPEC.tag_value_literal == "T001"
        assert seg.ID_SPEC.tag_value_prefix == "I"
        assert seg.PT_SPEC.tag_value_prefix == "T"
        assert seg.EC_SPEC.tag_value_prefix == "C"
        assert seg.PA_SPEC.tag_value_prefix == "A"
        assert seg.TH_SPEC.tag_value_prefix == "H"

    def test_signed_fields_are_the_two_current_balances(self):
        signed = {
            (spec.name, f.tag)
            for spec in seg.SEGMENT_SPECS.values()
            for f in spec.fields
            if f.signed
        }
        assert signed == {("TL", "13"), ("TH", "07")}

    def test_framing(self):
        for name, spec in seg.SEGMENT_SPECS.items():
            expected = Framing.FIXED if name in ("HEADER", "ES", "TRLR") else Framing.TLV
            assert spec.framing is expected


class TestModelsMatchSpecs:
    @pytest.mark.parametrize("name", sorted(MODEL_FOR_SPEC))
    def test_every_spec_field_has_a_model_attribute(self, name):
        model_attrs = {f.name for f in dc_fields(MODEL_FOR_SPEC[name])}
        spec_names = {
            f.name for f in seg.SEGMENT_SPECS[name].fields if f.name != "segment_tag"
        }
        assert spec_names == model_attrs

    def test_key_field_metadata_spot_checks(self):
        tl = {f.tag: f for f in seg.TL_SPEC.fields}
        assert tl["13"].char_type is CharType.NUMERIC and tl["13"].length == 10
        assert tl["38"].char_type is CharType.DECIMAL and tl["38"].length == 8
        assert tl["02"].char_type is CharType.ALPHANUMERIC_SPACE
        assert tl["08"].requirement is Requirement.REQUIRED
        assert tl["12"].requirement is Requirement.REQUIRED
        pn = {f.tag: f for f in seg.PN_SPEC.fields}
        assert pn["01"].length == 26 and not pn["01"].fixed_length
        assert pn["07"].length == 8 and pn["07"].fixed_length

    def test_consumer_record_defaults(self):
        record = seg.ConsumerRecord()
        assert record.ids == [] and record.addresses == [] and record.history == []
        assert record.name.name_field1 is None
        assert record.account.account_type is None
