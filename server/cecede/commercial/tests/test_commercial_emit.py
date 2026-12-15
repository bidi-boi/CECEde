"""Emit session step 2: grouped records -> canonical, sequenced TUDF bytes.

The round-trip story, measured against the golden sample rather than assumed
(the emit brief's snippet hoped for a byte-for-byte round trip of the raw
sample; the sample itself rules that out, and the tests here pin why):

* the sample truncates trailing blanks inconsistently line by line (its HD
  carries 6 of 7 fields while its SS lines carry all 7), and decoding does
  not preserve carried-field counts — so no deterministic encoder can
  reproduce the raw bytes;
* the sample's file-wide 9-char dates are values the codec refuses to
  encode by design, so re-emitting the raw sample is *rejected*, not
  reproduced — the ordinary generic treatment of known-bad data.

What is pinned instead is the strongest true set of properties: on a
length-fixed variant of the sample, re-emission changes trailing-blank
formatting only (each line gains an exact, pinned number of empty trailing
fields), content round-trips identically, and the canonical output is a
byte-for-byte fixed point of decode -> group -> emit.
"""

from datetime import datetime
from pathlib import Path

import pytest

from cecede.commercial import emit
from cecede.commercial import pipeline
from cecede.commercial import segments as seg
from cecede.commercial import sequencing as sq
from cecede.core import delimited_codec as codec

FIXTURE = Path(__file__).resolve().parents[4] / "fixtures" / "commercial_sample.txt"

def decoded_raw():
    return codec.decode_file(FIXTURE.read_bytes(), seg.SEGMENT_SPECS)


def emittable_sample() -> bytes:
    """The golden sample's encodable projection: every token clamped to its
    positional slot's max length.

    One generic, schema-driven rule — no line- or value-specific knowledge.
    It reaches the sample's 16 over-length date values AND the over-length
    fallout of the GS extra-delimiter shift (8-char district text sitting in
    the 2-char state slot, etc.), which a dates-only correction would miss;
    the clamped set is pinned exactly below. Line formatting (the
    inconsistent trailing truncation) is preserved untouched.
    """
    lines = []
    for line in codec.split_segment_lines(FIXTURE.read_bytes()):
        tokens = line.split("|")
        if tokens[-1] == "":
            tokens.pop()
        spec = seg.SEGMENT_SPECS[tokens[0]]
        clamped = (t[: spec.fields[i].length] for i, t in enumerate(tokens))
        lines.append("|".join(clamped) + "|")
    return codec.encode_file(lines)


class TestEmittableDerivation:
    def test_the_clamped_token_set_is_pinned_exactly(self):
        # 16 are the file-wide 9-char dates in Date slots; the other three
        # are GS line 7's extra-delimiter fallout, where shifted address
        # text overflows the slots it lands in. Line 6's date-shaped bucket
        # value '010145731' is correctly NOT touched — its Numeric slot
        # allows 20 characters.
        touched = []
        for n, line in enumerate(codec.split_segment_lines(FIXTURE.read_bytes()), 1):
            tokens = line.split("|")
            if tokens[-1] == "":
                tokens.pop()
            spec = seg.SEGMENT_SPECS[tokens[0]]
            for i, t in enumerate(tokens):
                if len(t) > spec.fields[i].length:
                    touched.append((n, spec.identifier, spec.fields[i].name, t))
        assert touched == [
            (4, "RS", "date_of_birth", "010123446"),
            (5, "RS", "date_of_birth", "010117944"),
            (6, "CR", "sanction_date", "010145443"),
            (6, "CR", "loan_expiry_date", "010146170"),
            (7, "GS", "date_of_birth", "010123446"),
            (7, "GS", "state_ut", "THRISSUR"),
            (7, "GS", "country", "680101"),
            (7, "GS", "telephone_area_code", "9847065387"),
            (8, "GS", "date_of_birth", "010120500"),
            (9, "SS", "date_of_valuation", "010145422"),
            (12, "RS", "date_of_birth", "010127539"),
            (13, "RS", "date_of_birth", "010129736"),
            (14, "CR", "sanction_date", "010145378"),
            (14, "CR", "loan_expiry_date", "010146839"),
            (14, "CR", "account_status_date", "010145731"),
            (15, "GS", "date_of_birth", "010127539"),
            (16, "GS", "date_of_birth", "010131197"),
            (17, "GS", "date_of_birth", "010118552"),
            (18, "SS", "date_of_valuation", "010145361"),
        ]

    def test_no_date_length_findings_survive_except_the_misalignment(self):
        # Clamping leaves exactly one DATE_LENGTH finding: line 6's 2-char
        # account status sitting in the status-date slot — an alignment
        # defect, not a length one, and not this derivation's to fix.
        issues = pipeline.validate_file(emittable_sample())
        assert [
            (i.segment, i.field_tag) for i in issues if "DATE_LENGTH" in i.code
        ] == [("CR", "27")]


class TestGrouping:
    def test_sample_grouping_shape_is_pinned(self):
        # Pure positional grouping of the golden sample: no internal keys
        # exist or are needed — sub-segments attach to the preceding parent.
        file = emit.group_decoded(decoded_raw())
        assert file.hd["member_id"] == "MemberID"
        assert len(file.borrowers) == 2
        b1, b2 = file.borrowers
        assert b1.bs["borrower_name"] == "New Hotel"
        assert (len(b1.addresses), len(b1.relationships), len(b1.facilities)) == (1, 2, 1)
        (f1,) = b1.facilities
        assert f1.cr["account_number"] == "001358"
        assert (len(f1.guarantors), len(f1.securities), len(f1.dishonours)) == (2, 1, 0)
        assert b2.bs["borrower_name"] == "Noble Company"
        assert (len(b2.addresses), len(b2.relationships), len(b2.facilities)) == (1, 2, 1)
        (f2,) = b2.facilities
        assert f2.cr["account_number"] == "001117"
        assert (len(f2.guarantors), len(f2.securities), len(f2.dishonours)) == (3, 1, 0)

    def test_illegal_sequence_has_no_grouping(self):
        with pytest.raises(emit.EmitError) as excinfo:
            emit.group_decoded([("HD", {}), ("BS", {}), ("TS", {})])
        assert "SEQ_INVALID_TRANSITION" in [i.code for i in excinfo.value.issues]


class TestRawSampleIsRefused:
    def test_the_generic_encoder_rejects_the_nine_char_dates(self):
        # AGENTS.md posture, pinned: the real sample's defects meet the
        # ordinary encode-time length gate — no leniency path exists.
        file = emit.group_decoded(decoded_raw())
        with pytest.raises(codec.DelimitedCodecError, match="RS.date_of_birth"):
            emit.emit_file(file)


class TestRoundTrip:
    # Per-line count of empty trailing fields the canonical form restores,
    # measured against the schemas: the sample's HD carries 6/7 fields, RS
    # line 5 carries 32/39 (its mid-line field drop), CR line 6 40/45 (the
    # dropped bucket block), GS line 15 37/38, TS 3/4 — all others are full.
    TRAILING_BLANKS_RESTORED = [1, 0, 0, 0, 7, 5, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1]

    @staticmethod
    def reemit(data: bytes) -> bytes:
        return emit.emit_file(
            emit.group_decoded(codec.decode_file(data, seg.SEGMENT_SPECS))
        )

    def test_content_identity(self):
        data = emittable_sample()
        assert codec.decode_file(self.reemit(data), seg.SEGMENT_SPECS) == codec.decode_file(
            data, seg.SEGMENT_SPECS
        )

    def test_only_trailing_blank_formatting_changes(self):
        original = codec.split_segment_lines(emittable_sample())
        emitted = codec.split_segment_lines(self.reemit(emittable_sample()))
        assert len(emitted) == len(original) == 19
        assert [
            len(e) - len(o) for e, o in zip(emitted, original)
        ] == self.TRAILING_BLANKS_RESTORED
        for e, o, k in zip(emitted, original, self.TRAILING_BLANKS_RESTORED):
            assert e == o + "|" * k

    def test_canonical_output_is_a_byte_for_byte_fixed_point(self):
        # The brief's byte-for-byte round trip, made true where it can be:
        # canonical in, canonical out, identical.
        canonical = self.reemit(emittable_sample())
        assert self.reemit(canonical) == canonical


# ---------------------------------------------------------------------------
# Hand-built grouped structures (values from the spec tables; the CD block
# exists nowhere in the sample and is built from Section 7.8 text alone).
# ---------------------------------------------------------------------------

HD = {
    "member_id": "MEMBER01",
    "date_of_creation_and_certification": "28032026",
    "reporting_cycle_date": "28022026",
    "information_type": "01",
}
BS = {
    "member_branch_code": "BRANCH01",
    "borrower_name": "New Hotel",
    "legal_constitution": "40",
    "business_category": "07",
    "business_industry_type": "11",
}
AS = {"location_type": "01", "address_line1": "EAST NADA", "state_ut": "17"}
RS = {
    "relationship_duns_number": "999999999",
    "related_type": "2",
    "relationship": "30",
    "full_name": "RAJU",
    "gender": "01",
    "date_of_birth": "01011980",
    "pan": "AADPH8049Q",
    "address_line1": "EAST NADA",
    "state_ut": "17",
    "pin_code": "680101",
}
CR = {
    "account_number": "001358",
    "sanction_date": "01012024",
    "sanctioned_amount": "5000000",
    "currency_code": "INR",
    "credit_type": "9002",
    "repayment_frequency": "01",
    "drawing_power": "5000000",
    "current_balance": "586690",
    "asset_classification_dpd": "0001",
    "amount_overdue": "0",
    "account_status": "01",
    "wilful_default_status": "0",
    "suit_filed_status": "00",
}
GS = {
    "guarantor_duns_number": "999999999",
    "guarantor_type": "2",
    "full_name": "RAJU",
    "pan": "AADPH8049Q",   # the six-way ID cluster fires for individuals
    "address_line1": "EAST NADA",
}
SS = {
    "value_of_security": "15000000",
    "currency_type": "INR",
    "security_type": "007",
    "security_classification": "01",
}
CD = {
    "date_of_dishonour": "15012026",
    "amount": "50000",
    "instrument_cheque_number": "123456",
    "number_of_times_dishonoured": "2",
    # cheque_issue_date deliberately blank: conditional on a single
    # dishonoured cheque, and this one bounced twice.
    "reason_for_dishonour": "01",
}


def borrower(**overrides) -> emit.Borrower:
    fields = dict(
        bs=BS,
        addresses=(AS,),
        relationships=(RS,),
        facilities=(emit.CreditFacility(cr=CR),),
    )
    fields.update(overrides)
    return emit.Borrower(**fields)


def full_facility() -> emit.CreditFacility:
    return emit.CreditFacility(
        cr=CR, guarantors=(GS,), securities=(SS,), dishonours=(CD,)
    )


class TestOrderingWithCD:
    """Open item 4: the CD path, exercised end to end from spec text."""

    FILE = emit.CommercialFile(
        hd=HD, borrowers=(borrower(facilities=(full_facility(),)),)
    )

    def test_identifier_stream_is_pinned(self):
        assert [identifier for identifier, _ in emit.flatten(self.FILE)] == [
            "HD", "BS", "AS", "RS", "CR", "GS", "SS", "CD", "TS",
        ]

    def test_emitted_file_is_grammar_and_count_clean(self):
        decoded = codec.decode_file(emit.emit_file(self.FILE), seg.SEGMENT_SPECS)
        assert sq.validate_sequence([identifier for identifier, _ in decoded]) == []
        assert sq.validate_ts_counts(decoded) == []

    def test_emitted_file_passes_the_whole_pipeline(self):
        assert pipeline.validate_file(emit.emit_file(self.FILE)) == []

    def test_cd_line_carries_the_values_canonically(self):
        (cd_line,) = [
            line
            for line in emit.emit_lines(self.FILE)
            if line.startswith("CD")
        ]
        assert cd_line == "CD|15012026|50000|123456|2||01||"

    def test_cd_round_trips_through_grouping(self):
        data = emit.emit_file(self.FILE)
        file = emit.group_decoded(codec.decode_file(data, seg.SEGMENT_SPECS))
        (facility,) = file.borrowers[0].facilities
        (dishonour,) = facility.dishonours
        assert dishonour["reason_for_dishonour"] == "01"
        assert dishonour["cheque_issue_date"] is None


class TestTsIsComputed:
    def test_counts_come_from_the_structure(self):
        file = emit.CommercialFile(
            hd=HD,
            borrowers=(borrower(), borrower(facilities=(full_facility(),) * 2)),
        )
        identifier, ts = emit.flatten(file)[-1]
        assert identifier == "TS"
        assert ts == {
            "number_of_borrower_segments": "2",
            "number_of_credit_facility_segments": "3",
        }

    def test_a_wrong_ts_is_unrepresentable(self):
        # The model has no TS slot at all — pinned so nobody adds one and
        # reopens the count-mismatch class the spec's Section 6 rejects.
        assert "ts" not in {f.name for f in emit.CommercialFile.__dataclass_fields__.values()}

    def test_incoming_ts_values_are_recomputed_not_kept(self):
        # group_decoded drops TS; a decoded file whose TS miscounts still
        # re-emits with correct counts (the mismatch itself is the
        # pipeline's finding, before anyone chooses to re-emit).
        lines = [
            "HD|MEMBER01||28032026|28022026|01|",
            "BS|BRANCH01||New Hotel||||||||||40|07|11|",
            "AS|01||EAST NADA|",
            "RS||2|30|||||RAJU|01||||AADPH8049Q||||||||||||EAST NADA|||||17|680101|",
            "CR|001358||01012024|5000000|INR|9002||01|5000000|586690|||||0001||0|",
            "TS|9|9|",
        ]
        decoded = codec.decode_file(codec.encode_file(lines), seg.SEGMENT_SPECS)
        reemitted = codec.decode_file(
            emit.emit_file(emit.group_decoded(decoded)), seg.SEGMENT_SPECS
        )
        assert reemitted[-1][1]["number_of_borrower_segments"] == "1"
        assert reemitted[-1][1]["number_of_credit_facility_segments"] == "1"


class TestStructuralRefusals:
    @pytest.mark.parametrize(
        "overrides",
        [
            {"addresses": ()},       # BS -> RS is not a legal transition
            {"relationships": ()},   # AS -> CR is not a legal transition
            {"facilities": ()},      # RS -> TS is not a legal transition
        ],
    )
    def test_a_borrower_missing_a_required_block_cannot_emit(self, overrides):
        file = emit.CommercialFile(hd=HD, borrowers=(borrower(**overrides),))
        with pytest.raises(emit.EmitError) as excinfo:
            emit.emit_file(file)
        assert "SEQ_INVALID_TRANSITION" in [i.code for i in excinfo.value.issues]

    def test_zero_borrowers_cannot_emit(self):
        with pytest.raises(emit.EmitError) as excinfo:
            emit.emit_file(emit.CommercialFile(hd=HD))
        assert [i.code for i in excinfo.value.issues] == ["SEQ_INVALID_TRANSITION"]


class TestEmitFilename:
    def test_bureau_convention_with_commercial_iff_type(self):
        name = emit.emit_filename("MemberID", "28032026", datetime(2026, 7, 20, 17, 40, 52))
        assert name == "MemberID-28032026-174052-01.txt"
