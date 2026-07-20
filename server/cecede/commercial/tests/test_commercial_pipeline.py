"""Sprints 2-3: the assembled pipeline, end-to-end over the real sample.

The fixture's complete issue inventory is pinned exactly. Of the three
structural defects pinned at decode level in TestSampleDirt, two are now
visible to the pipeline: CR line 6's field shift (its account status lands
in the status-date slot and fails the date rule) and, since Sprint 3's RS
type branch, the RS dropped-fields defect (the GOPI line stops after its
mobile number, so its decoded State/UT and Pin Code are blank — required
for a resident individual). The third — the GS extra-delimiter defect —
surfaced exactly as predicted when the state catalogue (8.6) was built:
the mis-aligned address block puts 'THRISSUR' in the state slot.
"""

from collections import Counter
from pathlib import Path

from cecede.commercial import pipeline
from cecede.commercial import segments as seg
from cecede.core import delimited_codec as codec
from cecede.core.severity import Severity

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "sample_submission.txt"


class TestFixtureEndToEnd:
    def test_complete_issue_inventory_is_pinned(self):
        issues = pipeline.validate_file(FIXTURE.read_bytes())
        assert Counter(i.code for i in issues) == {
            # the file-wide 9-char dates, per field position
            "RS13_DATE_LENGTH": 4,   # every RS date of birth
            "GS12_DATE_LENGTH": 5,   # every GS date of birth
            "CR04_DATE_LENGTH": 2,   # both sanction dates
            "CR13_DATE_LENGTH": 2,   # both expiry dates
            "SS06_DATE_LENGTH": 2,   # both valuation dates
            # CR.27: line 14's 9-char status date, plus line 6's field
            # shift landing the 2-char status '01' in the date slot
            "CR27_DATE_LENGTH": 2,
            # the two BS placeholder PANs
            "BS08_PAN_MALFORMED": 2,
            # Sprint 3's type branch catching the RS dropped-fields defect:
            # the GOPI line's decoded State/UT and Pin Code are blank while
            # Related Type is 2 (resident individual)
            "RS31_REQUIRED_FOR_TYPE": 1,
            "RS32_REQUIRED_FOR_TYPE": 1,
            # the GS extra-delimiter defect, caught by the 8.6 catalogue:
            # the shifted address block leaves 'THRISSUR' in the state slot
            "GS29_INVALID_CODE": 1,
        }

    def test_envelope_is_clean(self):
        # Sequencing legal, TS counts match: no FILE- or TS-level findings.
        issues = pipeline.validate_file(FIXTURE.read_bytes())
        assert [i for i in issues if i.segment in ("FILE", "TS")] == []

    def test_no_catalogue_or_gate_cluster_findings(self):
        # Except for the shifted GS state slot, every confirmed catalogue
        # value in the sample is valid, both facilities are annexure/gate-
        # clean, and every individual RS/GS party carries a PAN, so neither
        # six-way ID cluster fires — the type branch's two findings are the
        # only cluster output.
        issues = pipeline.validate_file(FIXTURE.read_bytes())
        assert [i.code for i in issues if i.code.endswith("_INVALID_CODE")] == [
            "GS29_INVALID_CODE"
        ]
        assert [i for i in issues if "ANNEXURE" in i.code or "_WITH_" in i.code] == []
        assert [i for i in issues if i.code.endswith("_ID_REQUIRED")] == []

    def test_severities(self):
        issues = pipeline.validate_file(FIXTURE.read_bytes())
        for issue in issues:
            expected = (
                Severity.FIELD
                if "PAN" in issue.code
                or "REQUIRED_FOR_TYPE" in issue.code
                or "INVALID_CODE" in issue.code
                else Severity.RECORD
            )
            assert issue.severity is expected


class TestSyntheticFiles:
    @staticmethod
    def clean_file() -> bytes:
        lines = [
            codec.encode_segment(seg.HD_SPEC, {
                "member_id": "MEMBER01",
                "date_of_creation_and_certification": "28032026",
                "reporting_cycle_date": "28022026",
                "information_type": "01",
            }),
            codec.encode_segment(seg.BS_SPEC, {
                "member_branch_code": "BRANCH01",
                "borrower_name": "New Hotel",
                "pan": "AAFFN1234Q",
                "legal_constitution": "40",
                "business_category": "07",
                "business_industry_type": "11",
            }),
            codec.encode_segment(seg.AS_SPEC, {
                "location_type": "01",
                "office_duns_number": "999999999",
                "address_line1": "EAST NADA",
                "state_ut": "17",
                "pin_code": "680101",
            }),
            codec.encode_segment(seg.RS_SPEC, {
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
            }),
            codec.encode_segment(seg.CR_SPEC, {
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
            }),
            codec.encode_segment(seg.TS_SPEC, {
                "number_of_borrower_segments": "1",
                "number_of_credit_facility_segments": "1",
            }),
        ]
        return codec.encode_file(lines)

    def test_clean_file_yields_no_issues(self):
        assert pipeline.validate_file(self.clean_file()) == []

    def test_framing_error_short_circuits_as_file_unparseable(self):
        data = self.clean_file().replace(b"\r\n", b"\n")
        issues = pipeline.validate_file(data)
        assert [i.code for i in issues] == ["FILE_UNPARSEABLE"]
        assert issues[0].severity is Severity.RECORD

    def test_ts_miscount_is_reported(self):
        data = self.clean_file().replace(b"TS|1|1||", b"TS|1|2||")
        issues = pipeline.validate_file(data)
        assert [i.code for i in issues] == ["TS03_COUNT_MISMATCH"]

    def test_bad_sequence_is_reported(self):
        # Drop the RS line: AS -> CR is not a legal Table 2 transition.
        lines = codec.split_segment_lines(self.clean_file())
        data = codec.encode_file(line for line in lines if not line.startswith("RS"))
        issues = pipeline.validate_file(data)
        assert "SEQ_INVALID_TRANSITION" in [i.code for i in issues]

    def test_annexure_violations_travel_through_the_pipeline(self):
        # Turn the facility into a non-compliant status-10 (Sold to ARC):
        # balance nonzero, DPD not 1000, no status date; the relationship
        # also breaks Annexure D (Shareholder of a Partnership borrower).
        lines = []
        for line in codec.split_segment_lines(self.clean_file()):
            if line.startswith("RS"):
                rs = dict(codec.decode_segment(seg.RS_SPEC, line), relationship="10")
                line = codec.encode_segment(seg.RS_SPEC, rs)
            elif line.startswith("CR"):
                cr = dict(codec.decode_segment(seg.CR_SPEC, line), account_status="10")
                line = codec.encode_segment(seg.CR_SPEC, cr)
            lines.append(line)
        issues = pipeline.validate_file(codec.encode_file(lines))
        codes = {i.code for i in issues}
        assert "RS04_INVALID_FOR_LEGAL_CONSTITUTION" in codes
        assert "CR11_ANNEXURE_B" in codes   # balance must be 0
        assert "CR15_ANNEXURE_B" in codes   # DPD must be 1000
        assert "CR27_ANNEXURE_B" in codes   # status date cannot be blank
