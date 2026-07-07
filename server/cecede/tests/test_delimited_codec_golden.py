"""Phase 2 step 1 golden fixtures for the generic pipe-delimited codec.

Written before the codec implementation, per the Phase 2 brief (Section 9,
build order item 1). The first test case is the real commercial sample
fixture's pipe-delimited structure; everything here exercises
core/delimited_codec.py directly and is format-agnostic — the three segment
schemas defined inline below are transcriptions of the commercial HD/SS/TS
tables used only as convenient real schemas (commercial/segments.py, which
will own the full set, is build order item 2 and does not exist yet).
"""

from pathlib import Path

import pytest

from cecede.core import delimited_codec as codec
from cecede.core.delimited_codec import (
    FieldSpec,
    FieldType,
    Requirement,
    SegmentSpec,
)

FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "commercial" / "tests" / "fixtures" / "sample_submission.txt"
)

T = FieldType.TEXT
N = FieldType.NUMERIC
D = FieldType.DATE
REQ = Requirement.REQUIRED
COND = Requirement.CONDITIONAL
WA = Requirement.WHEN_AVAILABLE

HD_SPEC = SegmentSpec(
    identifier="HD",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("member_id", T, 10, REQ),
        FieldSpec("previous_member_id", T, 10, COND),
        FieldSpec("date_of_creation_and_certification", D, 8, REQ),
        FieldSpec("reporting_cycle_date", D, 8, REQ),
        FieldSpec("information_type", T, 2, REQ),
        FieldSpec("filler", T, 225, WA),
    ),
)

SS_SPEC = SegmentSpec(
    identifier="SS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("value_of_security", N, 20, REQ),
        FieldSpec("currency_type", T, 3, REQ),
        FieldSpec("security_type", T, 3, REQ),
        FieldSpec("security_classification", T, 2, REQ),
        FieldSpec("date_of_valuation", D, 8, WA),
        FieldSpec("filler", T, 38, WA),
    ),
)

TS_SPEC = SegmentSpec(
    identifier="TS",
    fields=(
        FieldSpec("segment_identifier", T, 2, REQ),
        FieldSpec("number_of_borrower_segments", N, 10, REQ),
        FieldSpec("number_of_credit_facility_segments", N, 15, REQ),
        FieldSpec("filler", T, 65, WA),
    ),
)

# The fixture's segment sequence, line by line (two borrower blocks).
FIXTURE_IDENTIFIER_SEQUENCE = [
    "HD",
    "BS", "AS", "RS", "RS", "CR", "GS", "GS", "SS",
    "BS", "AS", "RS", "RS", "CR", "GS", "GS", "GS", "SS",
    "TS",
]


class TestGoldenSampleStructure:
    """The real sample: 19 CRLF-terminated segments, '|' fields throughout."""

    def test_splits_into_nineteen_segment_lines(self):
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        assert len(lines) == 19

    def test_identifier_sequence(self):
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        assert [line.split("|")[0] for line in lines] == FIXTURE_IDENTIFIER_SEQUENCE

    def test_header_golden_decode(self):
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        assert codec.decode_segment(HD_SPEC, lines[0]) == {
            "segment_identifier": "HD",
            "member_id": "MemberID",
            "previous_member_id": None,
            "date_of_creation_and_certification": "28032026",
            "reporting_cycle_date": "28022026",
            "information_type": "01",
            "filler": None,
        }

    def test_trailer_golden_decode_with_omitted_trailing_field(self):
        # 'TS|2|2|' carries only 3 of TS's 4 fields; the omitted filler
        # decodes as None exactly like an explicitly blank field would.
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        assert codec.decode_segment(TS_SPEC, lines[-1]) == {
            "segment_identifier": "TS",
            "number_of_borrower_segments": "2",
            "number_of_credit_facility_segments": "2",
            "filler": None,
        }

    def test_security_decode_preserves_overlength_date_verbatim(self):
        # The fixture's date-length anomaly (brief Section 8): SS valuation
        # dates are 9 characters against the spec's 8. The codec must hand
        # them to the validators untouched — no truncation, no rejection.
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        values = codec.decode_segment(SS_SPEC, lines[8])
        assert values["date_of_valuation"] == "010145422"
        assert len(values["date_of_valuation"]) == 9

    def test_anomalous_date_decodes_but_refuses_to_reencode(self):
        # Decode-lenient, encode-strict: the 9-char valuation date passes
        # through decoding untouched for the validators to reject, but the
        # codec will not *emit* a value over the schema length.
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        values = codec.decode_segment(SS_SPEC, lines[8])
        with pytest.raises(codec.DelimitedCodecError, match="exceeds 8"):
            codec.encode_segment(SS_SPEC, values)

    def test_conformant_security_line_round_trips_byte_identical(self):
        # A schema-conformant line carrying all 7 SS fields (filler blank):
        # the canonical encoding — every field emitted, one trailing
        # delimiter — reproduces the original bytes exactly.
        line = "SS|15000000|INR|007|01|01012026||"
        values = codec.decode_segment(SS_SPEC, line)
        assert codec.encode_segment(SS_SPEC, values) == line

    def test_sample_lines_round_trip_at_value_level(self):
        # Lines that omit trailing blank fields don't round-trip byte-for-
        # byte (the canonical encoding emits every field), but the decoded
        # values must survive encode -> decode unchanged. HD and TS are the
        # sample's schema-conformant lines for these three inline specs.
        lines = codec.split_segment_lines(FIXTURE.read_bytes())
        for spec, index in ((HD_SPEC, 0), (TS_SPEC, 18)):
            values = codec.decode_segment(spec, lines[index])
            encoded = codec.encode_segment(spec, values)
            assert codec.decode_segment(spec, encoded) == values


class TestSplitSegmentLines:
    def test_requires_crlf_terminator_on_final_segment(self):
        with pytest.raises(codec.DelimitedCodecError, match="terminator"):
            codec.split_segment_lines(b"HD|X|\r\nTS|0|0|")

    def test_rejects_lf_only_terminators(self):
        with pytest.raises(codec.DelimitedCodecError):
            codec.split_segment_lines(b"HD|X|\nTS|0|0|\n")

    def test_rejects_stray_bare_cr(self):
        with pytest.raises(codec.DelimitedCodecError):
            codec.split_segment_lines(b"HD|X\r|\r\n")

    def test_rejects_empty_segment_line(self):
        with pytest.raises(codec.DelimitedCodecError, match="[Ee]mpty"):
            codec.split_segment_lines(b"HD|X|\r\n\r\nTS|0|0|\r\n")

    def test_accepts_str_input(self):
        assert codec.split_segment_lines("TS|0|0|\r\n") == ["TS|0|0|"]


class TestDecodeSegment:
    def test_blank_fields_decode_as_none(self):
        values = codec.decode_segment(HD_SPEC, "HD|M||28032026|28022026|01|")
        assert values["previous_member_id"] is None

    def test_final_field_present_without_trailing_delimiter(self):
        # Only a single trailing *empty* token is treated as the trailing-
        # delimiter artifact; a populated final token is a field value.
        values = codec.decode_segment(TS_SPEC, "TS|2|2|F")
        assert values["filler"] == "F"

    def test_wrong_identifier_raises(self):
        with pytest.raises(codec.DelimitedCodecError, match="TS"):
            codec.decode_segment(TS_SPEC, "HD|2|2|")

    def test_too_many_fields_raises(self):
        with pytest.raises(codec.DelimitedCodecError, match="4 field"):
            codec.decode_segment(TS_SPEC, "TS|2|2||extra|")

    def test_empty_line_raises(self):
        with pytest.raises(codec.DelimitedCodecError):
            codec.decode_segment(TS_SPEC, "")


class TestEncodeSegment:
    def test_emits_every_field_and_trailing_delimiter(self):
        line = codec.encode_segment(
            TS_SPEC,
            {"number_of_borrower_segments": "2",
             "number_of_credit_facility_segments": "2"},
        )
        assert line == "TS|2|2||"

    def test_identifier_is_supplied_by_the_spec(self):
        line = codec.encode_segment(TS_SPEC, {})
        assert line.startswith("TS|")

    def test_overlength_value_raises(self):
        with pytest.raises(codec.DelimitedCodecError, match="exceeds"):
            codec.encode_segment(
                TS_SPEC, {"number_of_borrower_segments": "1" * 11}
            )

    def test_delimiter_inside_value_raises(self):
        with pytest.raises(codec.DelimitedCodecError, match="delimiter"):
            codec.encode_segment(TS_SPEC, {"filler": "a|b"})

    def test_terminator_inside_value_raises(self):
        with pytest.raises(codec.DelimitedCodecError):
            codec.encode_segment(TS_SPEC, {"filler": "a\r\nb"})

    def test_unknown_field_name_raises(self):
        with pytest.raises(codec.DelimitedCodecError, match="no_such_field"):
            codec.encode_segment(TS_SPEC, {"no_such_field": "1"})


class TestFileLevel:
    SPECS = {"HD": HD_SPEC, "SS": SS_SPEC, "TS": TS_SPEC}

    def test_decode_file_dispatches_on_identifier(self):
        data = b"HD|M||28032026|28022026|01|\r\nTS|0|0|\r\n"
        decoded = codec.decode_file(data, self.SPECS)
        assert [identifier for identifier, _ in decoded] == ["HD", "TS"]
        assert decoded[1][1]["number_of_borrower_segments"] == "0"

    def test_decode_file_rejects_unknown_identifier(self):
        with pytest.raises(codec.DelimitedCodecError, match="XX"):
            codec.decode_file(b"XX|1|\r\n", self.SPECS)

    def test_encode_file_terminates_every_line(self):
        data = codec.encode_file(["TS|0|0||", "TS|1|1||"])
        assert data == b"TS|0|0||\r\nTS|1|1||\r\n"
        assert codec.split_segment_lines(data) == ["TS|0|0||", "TS|1|1||"]
