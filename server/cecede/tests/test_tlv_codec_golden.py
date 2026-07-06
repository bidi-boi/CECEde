"""Step 7 golden fixtures for the generic TLV codec (spec Sections 4 + 8).

Written before the codec implementation, per the build brief. Everything here
exercises core/tlv_codec.py directly and is format-agnostic: consumer segment
specs are used only as convenient real schemas.
"""

import pytest

from cecede.consumer import segments as seg
from cecede.core import tlv_codec as codec
from cecede.core.tlv_codec import CharType, FieldSpec, Framing, Requirement, SegmentSpec


def make_field(char_type, length, fixed=True, tag="01", signed=False):
    return FieldSpec(tag, "test_field", char_type, length, fixed,
                     Requirement.REQUIRED, signed=signed)


class TestGoldenNameField:
    """The spec's own worked example: HAREN PATEL -> 0111HAREN PATEL."""

    def test_haren_patel(self):
        name_field1 = seg.PN_SPEC.fields[1]  # tag 01, P, V26
        assert codec.encode_field(name_field1, "HAREN PATEL") == b"0111HAREN PATEL"


class TestPaddingFixtures:
    def test_fixed_alphanumeric_left_justified_space_padded(self):
        f = make_field(CharType.ALPHANUMERIC, 6)
        assert codec.encode_field(f, "AB") == b"0106AB    "

    def test_fixed_numeric_right_justified_zero_padded(self):
        f = make_field(CharType.NUMERIC, 6)
        assert codec.encode_field(f, "123") == b"0106000123"

    def test_signed_numeric_sign_at_rightmost_position(self):
        f = make_field(CharType.NUMERIC, 6, signed=True)
        assert codec.encode_field(f, "123+") == b"010600123+"
        assert codec.encode_field(f, "123-") == b"010600123-"

    def test_signed_numeric_defaults_to_positive(self):
        f = make_field(CharType.NUMERIC, 6, signed=True)
        assert codec.encode_field(f, "123") == b"010600123+"

    def test_variable_field_not_padded(self):
        f = make_field(CharType.PRINTABLE, 26, fixed=False)
        assert codec.encode_field(f, "XY") == b"0102XY"

    def test_over_length_value_raises(self):
        f = make_field(CharType.NUMERIC, 3)
        with pytest.raises(codec.TlvCodecError):
            codec.encode_field(f, "1234")


class TestSegmentMaxSums:
    """Golden fixture 2: serializer max output vs the spec's stated maxima.

    PT and TL are asserted against the field-table sums (51/430) because the
    spec's own overview numbers (28/433) contradict its field tables — see
    the pinned-discrepancy tests in test_consumer_segments.py.
    """

    @pytest.mark.parametrize(
        "name,expected",
        [("PN", 174), ("ID", 71), ("PT", 51), ("EC", 81),
         ("PA", 259), ("TL", 430), ("TH", 117)],
    )
    def test_tlv_segment_at_full_length(self, name, expected):
        spec = seg.SEGMENT_SPECS[name]
        values = {}
        for f in spec.fields[1:]:
            if f.signed:
                values[f.name] = "9" * (f.length - 1) + "+"
            elif f.char_type in (CharType.NUMERIC, CharType.DECIMAL):
                values[f.name] = "9" * f.length
            else:
                values[f.name] = "X" * f.length
        data = codec.encode_tlv_segment(spec, values)
        assert len(data) == expected == spec.max_bytes_computed()

    def test_fixed_segments_are_exact_size(self):
        header_values = {
            "segment_tag": "TUDF", "version": "12",
            "reporting_member_id": "MEMBER01", "member_short_name": "TESTBANK",
            "cycle_id": None, "date_reported": "30062026",
            "reporting_password": "secret", "authentication_method": "L",
            "future_use": "00000", "member_data": None,
        }
        assert len(codec.encode_fixed_segment(seg.HEADER_SPEC, header_values)) == 146
        assert len(codec.encode_fixed_segment(seg.ES_SPEC, {"end_segment": seg.ES_SPEC.tag_value_literal})) == 6
        assert len(codec.encode_fixed_segment(seg.TRAILER_SPEC, {"trailer_segment": "TRLR"})) == 4


class TestTlvSegmentFraming:
    def test_segment_tag_is_first_framed_field(self):
        data = codec.encode_tlv_segment(seg.PN_SPEC, {"name_field1": "HAREN PATEL"})
        assert data == b"PN03N010111HAREN PATEL"

    def test_repeatable_segment_tag_uses_instance_ordinal(self):
        data = codec.encode_tlv_segment(seg.ID_SPEC, {"id_type": "01"}, instance_index=3)
        assert data.startswith(b"ID03I03")

    def test_none_fields_are_omitted(self):
        data = codec.encode_tlv_segment(
            seg.PN_SPEC, {"name_field1": "HAREN PATEL", "gender": None}
        )
        assert b"08" not in data.replace(b"HAREN PATEL", b"")

    def test_fixed_field_inside_tlv_is_padded_and_tagged(self):
        # gender: N F1 -> tag 08, length 01
        data = codec.encode_tlv_segment(
            seg.PN_SPEC, {"name_field1": "HAREN PATEL", "gender": "2"}
        )
        assert data.endswith(b"08012")


class TestRoundTrip:
    def test_decode_recovers_values(self):
        values = {"name_field1": "HAREN PATEL", "date_of_birth": "15051990", "gender": "2"}
        data = codec.encode_tlv_segment(seg.PN_SPEC, values)
        decoded = codec.decode_tlv_segment(seg.PN_SPEC, data)
        assert decoded["segment_tag"] == "N01"
        assert decoded["name_field1"] == "HAREN PATEL"
        assert decoded["date_of_birth"] == "15051990"
        assert decoded["gender"] == "2"

    def test_decode_rejects_trailing_garbage(self):
        data = codec.encode_tlv_segment(seg.PN_SPEC, {"name_field1": "HAREN PATEL"})
        with pytest.raises(codec.TlvCodecError):
            codec.decode_tlv_segment(seg.PN_SPEC, data + b"XX")
