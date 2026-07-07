"""Sprint 2: Table 2 sequencing state machine + TS count pre-flight."""

from pathlib import Path

import pytest

from cecede.commercial import segments as seg
from cecede.commercial import sequencing as sq
from cecede.core import delimited_codec as codec
from cecede.core.severity import Severity

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample_submission.txt"


def fixture_decoded():
    return codec.decode_file(FIXTURE.read_bytes(), seg.SEGMENT_SPECS)


class TestGrammarTable:
    def test_pinned_verbatim_against_the_brief(self):
        assert sq.ALLOWED_NEXT == {
            "HD": {"BS"},
            "BS": {"AS"},
            "AS": {"AS", "RS"},
            "RS": {"RS", "CR"},
            "CR": {"CR", "GS", "SS", "CD", "BS", "TS"},
            "GS": {"GS", "SS", "CD", "CR", "BS", "TS"},
            "SS": {"SS", "CD", "CR", "BS", "TS"},
            "CD": {"CD", "CR", "BS", "TS"},
            "TS": set(),
        }


class TestValidateSequence:
    def test_fixture_sequence_is_legal(self):
        identifiers = [identifier for identifier, _ in fixture_decoded()]
        assert sq.validate_sequence(identifiers) == []

    def test_minimal_legal_file(self):
        assert sq.validate_sequence(["HD", "BS", "AS", "RS", "CR", "TS"]) == []

    def test_cd_is_sequence_legal_despite_deferred_schema(self):
        # Sequencing judges identifiers only; a CD-bearing file passes here
        # and fails at decode time until the CD schema is built.
        assert sq.validate_sequence(
            ["HD", "BS", "AS", "RS", "CR", "CD", "CD", "TS"]
        ) == []

    @pytest.mark.parametrize(
        "identifiers,bad_line",
        [
            (["HD", "AS", "RS", "CR", "TS"], 2),        # HD -> AS
            (["HD", "BS", "RS", "CR", "TS"], 3),        # BS -> RS (AS required)
            (["HD", "BS", "AS", "CR", "TS"], 4),        # AS -> CR (RS required)
            (["HD", "BS", "AS", "RS", "GS", "TS"], 5),  # RS -> GS (CR required)
            (["HD", "BS", "AS", "RS", "CR", "AS", "RS", "CR", "TS"], 6),  # CR -> AS
        ],
    )
    def test_illegal_transitions_carry_their_line_number(self, identifiers, bad_line):
        issues = sq.validate_sequence(identifiers)
        assert [i.code for i in issues] == ["SEQ_INVALID_TRANSITION"]
        assert f"Line {bad_line}:" in issues[0].message
        assert issues[0].severity is Severity.RECORD
        assert issues[0].segment == "FILE"

    def test_must_start_with_hd(self):
        issues = sq.validate_sequence(["BS", "AS", "RS", "CR", "TS"])
        assert "SEQ_MUST_START_WITH_HD" in [i.code for i in issues]

    def test_must_end_with_ts(self):
        issues = sq.validate_sequence(["HD", "BS", "AS", "RS", "CR"])
        assert [i.code for i in issues] == ["SEQ_MUST_END_WITH_TS"]

    def test_ts_is_terminal(self):
        issues = sq.validate_sequence(["HD", "BS", "AS", "RS", "CR", "TS", "BS"])
        codes = [i.code for i in issues]
        assert "SEQ_INVALID_TRANSITION" in codes  # TS -> BS
        assert "SEQ_MUST_END_WITH_TS" in codes

    def test_unknown_identifier_reported_once_not_as_transitions(self):
        issues = sq.validate_sequence(["HD", "BS", "XX", "AS", "RS", "CR", "TS"])
        codes = [i.code for i in issues]
        assert codes.count("SEQ_UNKNOWN_SEGMENT") == 1
        # BS->XX and XX->AS are not additionally judged; but BS->AS was never
        # adjacent, so no transition issue either way.
        assert "SEQ_INVALID_TRANSITION" not in codes

    def test_empty_file(self):
        assert [i.code for i in sq.validate_sequence([])] == ["SEQ_EMPTY_FILE"]


class TestTsCounts:
    def test_fixture_counts_match(self):
        # The positive case from the brief: TS|2|2| against 2 BS and 2 CR.
        assert sq.validate_ts_counts(fixture_decoded()) == []

    @staticmethod
    def synthetic(borrowers="1", facilities="1"):
        return [
            ("HD", {}),
            ("BS", {}), ("AS", {}), ("RS", {}), ("CR", {}),
            ("TS", {
                "number_of_borrower_segments": borrowers,
                "number_of_credit_facility_segments": facilities,
            }),
        ]

    def test_matching_counts_pass(self):
        assert sq.validate_ts_counts(self.synthetic()) == []

    def test_borrower_mismatch(self):
        issues = sq.validate_ts_counts(self.synthetic(borrowers="3"))
        assert [i.code for i in issues] == ["TS02_COUNT_MISMATCH"]
        assert issues[0].severity is Severity.RECORD
        assert "declares 3" in issues[0].message and "contains 1" in issues[0].message

    def test_facility_mismatch(self):
        issues = sq.validate_ts_counts(self.synthetic(facilities="0"))
        assert [i.code for i in issues] == ["TS03_COUNT_MISMATCH"]

    def test_both_mismatch_reports_both(self):
        issues = sq.validate_ts_counts(self.synthetic(borrowers="9", facilities="9"))
        assert [i.code for i in issues] == ["TS02_COUNT_MISMATCH", "TS03_COUNT_MISMATCH"]

    @pytest.mark.parametrize("declared", [None, "two", "2.0", ""])
    def test_non_numeric_declared_count(self, declared):
        issues = sq.validate_ts_counts(self.synthetic(borrowers=declared))
        assert [i.code for i in issues] == ["TS02_NOT_A_COUNT"]

    def test_no_ts_is_a_sequencing_finding_not_a_count_finding(self):
        decoded = [("HD", {}), ("BS", {}), ("AS", {}), ("RS", {}), ("CR", {})]
        assert sq.validate_ts_counts(decoded) == []
