"""Step 10: CLI validate/emit end-to-end over real workbooks and configs.
Emit session step 3 adds the commercial subcommands over real UCRF files."""

import re
from pathlib import Path

import pytest
import yaml

from cecede.cli import main
from cecede.commercial import emit as commercial
from cecede.commercial.tests import test_commercial_emit as grouped_fixtures
from cecede.core import delimited_codec as codec
from cecede.tests.test_consumer_ingest import FULL_COLUMNS, FULL_ROW, write_workbook

COMMERCIAL_FIXTURE = (
    Path(__file__).resolve().parent.parent
    / "commercial" / "tests" / "fixtures" / "sample_submission.txt"
)

HEADER_SECTION = {
    "reporting_member_id": "NBFC00001",
    "member_short_name": "TESTBANK",
    "reporting_password": "secret",
    "date_reported": "30062026",
}


def write_config(tmp_path, header=HEADER_SECTION, **overrides):
    raw = {"columns": dict(FULL_COLUMNS)}
    if header is not None:
        raw["header"] = dict(header)
    raw.update(overrides)
    path = tmp_path / "lender.yaml"
    path.write_text(yaml.safe_dump(raw), encoding="utf-8")
    return path


def rejected_row():
    row = list(FULL_ROW)
    row[0] = "A. B."  # initials-only name -> record rejected
    return row


class TestValidate:
    def test_clean_workbook(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        config = write_config(tmp_path)
        report = tmp_path / "report.html"
        assert main(["consumer", "validate", str(book), "--mapping", str(config), "--report", str(report)]) == 0
        out = capsys.readouterr().out
        assert "Batch DQI" in out and "Records processed: 1" in out
        html = report.read_text(encoding="utf-8")
        assert "CECEde validation report" in html
        assert "every record is clean" in html

    def test_annex_v_breakdown_in_summary_and_report(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        config = write_config(tmp_path)
        report = tmp_path / "report.html"
        assert main(["consumer", "validate", str(book), "--mapping", str(config), "--report", str(report)]) == 0
        out = capsys.readouterr().out
        assert "Demographics:" in out and "Trade data:" in out and "Annex V" in out
        html = report.read_text(encoding="utf-8")
        assert "Data quality score (RBI Annex V)" in html
        assert "Identifier (PAN / Voter ID / UID)" in html

    def test_rejected_record_appears_in_plain_language(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW, rejected_row()])
        config = write_config(tmp_path)
        report = tmp_path / "report.html"
        assert main(["consumer", "validate", str(book), "--mapping", str(config), "--report", str(report)]) == 0
        html = report.read_text(encoding="utf-8")
        assert "Record rejected" in html
        assert "at least one full word" in html  # plain language, not just PN.01 jargon
        assert "Rejected: 1" in capsys.readouterr().out

    def test_invalid_header_rejects_file(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        config = write_config(tmp_path, header={"reporting_member_id": "NBFC00001"})
        assert main(["consumer", "validate", str(book), "--mapping", str(config)]) == 1
        assert "FILE REJECTED" in capsys.readouterr().out

    def test_missing_mapping_file(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        assert main(["consumer", "validate", str(book), "--mapping", str(tmp_path / "nope.yaml")]) == 1
        assert "Error:" in capsys.readouterr().err


class TestEmit:
    def test_emit_to_directory_uses_naming_convention(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        config = write_config(tmp_path)
        outdir = tmp_path / "submissions"
        outdir.mkdir()
        assert main(["consumer", "emit", str(book), "--mapping", str(config), "--out", str(outdir)]) == 0
        (written,) = list(outdir.iterdir())
        assert re.fullmatch(r"NBFC00001-\d{8}-\d{6}\.txt", written.name)
        data = written.read_bytes()
        assert data.startswith(b"TUDF12")
        assert data.endswith(b"TRLR")
        assert b"0111HAREN PATEL" not in data  # sanity: content comes from the workbook
        assert b"AMIT KUMAR" in data

    def test_rejected_records_are_excluded_from_the_file(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW, rejected_row()])
        config = write_config(tmp_path)
        out = tmp_path / "submission.txt"
        assert main(["consumer", "emit", str(book), "--mapping", str(config), "--out", str(out)]) == 0
        assert "1 rejected record(s) excluded" in capsys.readouterr().out
        data = out.read_bytes()
        assert b"AMIT KUMAR" in data and b"A. B." not in data

    def test_emit_refuses_when_header_invalid(self, tmp_path, capsys):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        config = write_config(tmp_path, header={"reporting_member_id": "NBFC00001"})
        out = tmp_path / "submission.txt"
        assert main(["consumer", "emit", str(book), "--mapping", str(config), "--out", str(out)]) == 1
        assert not out.exists()


def clean_commercial_file(**borrower_overrides) -> bytes:
    """A canonical, pipeline-clean UCRF submission built from the emit
    tests' spec-derived grouped values (one borrower, one full facility
    with GS/SS/CD — the CD path rides through the CLI too)."""
    return commercial.emit_file(
        commercial.CommercialFile(
            hd=grouped_fixtures.HD,
            borrowers=(
                grouped_fixtures.borrower(
                    facilities=(grouped_fixtures.full_facility(),),
                    **borrower_overrides,
                ),
            ),
        )
    )


class TestCommercialValidate:
    def test_golden_sample_processes_with_its_pinned_issues(self, capsys):
        # The real sample's envelope is clean, so the file processes (exit
        # 0) while all 22 pinned findings are reported with tag references.
        # The 22nd is GS.29: the sample's guarantor address is shifted one
        # column, so 'THRISSUR' sits in State. The state catalogue
        # validator (commercial-dqi) catches it; emit's branch predates it.
        assert main(["commercial", "validate", str(COMMERCIAL_FIXTURE)]) == 0
        out = capsys.readouterr().out
        assert "Issues found: 22" in out
        assert "GS29_INVALID_CODE" in out
        assert "RS.13" in out and "_DATE_LENGTH" in out
        assert "FILE REJECTED" not in out

    def test_clean_file_reports_no_issues(self, tmp_path, capsys):
        sub = tmp_path / "sub.txt"
        sub.write_bytes(clean_commercial_file())
        assert main(["commercial", "validate", str(sub)]) == 0
        assert "No issues found." in capsys.readouterr().out

    def test_unparseable_file_is_rejected(self, tmp_path, capsys):
        bad = tmp_path / "bad.txt"
        bad.write_bytes(clean_commercial_file().replace(b"\r\n", b"\n"))
        assert main(["commercial", "validate", str(bad)]) == 1
        out = capsys.readouterr().out
        assert "FILE REJECTED" in out and "FILE_UNPARSEABLE" in out

    def test_illegal_sequence_is_rejected(self, tmp_path, capsys):
        lines = codec.split_segment_lines(clean_commercial_file())
        bad = tmp_path / "bad.txt"
        bad.write_bytes(codec.encode_file(l for l in lines if not l.startswith("RS")))
        assert main(["commercial", "validate", str(bad)]) == 1
        out = capsys.readouterr().out
        assert "FILE REJECTED" in out and "SEQ_INVALID_TRANSITION" in out

    def test_missing_input_file(self, tmp_path, capsys):
        assert main(["commercial", "validate", str(tmp_path / "nope.txt")]) == 1
        assert "Error:" in capsys.readouterr().err


class TestCommercialEmit:
    def test_raw_sample_is_refused_and_nothing_written(self, tmp_path, capsys):
        out = tmp_path / "out.txt"
        assert main(["commercial", "emit", str(COMMERCIAL_FIXTURE), "--out", str(out)]) == 1
        assert not out.exists()
        assert "EMIT REFUSED" in capsys.readouterr().out

    def test_clean_file_emits_to_directory_with_naming_convention(self, tmp_path, capsys):
        data = clean_commercial_file()
        sub = tmp_path / "sub.txt"
        sub.write_bytes(data)
        outdir = tmp_path / "submissions"
        outdir.mkdir()
        assert main(["commercial", "emit", str(sub), "--out", str(outdir)]) == 0
        (written,) = list(outdir.iterdir())
        # member id and creation date from HD itself; only the time is fresh
        assert re.fullmatch(r"MEMBER01-28032026-\d{6}-01\.txt", written.name)
        # canonical in -> byte-identical out, through the whole CLI
        assert written.read_bytes() == data
        assert "Wrote 1 borrower(s) / 1 credit facility(ies)" in capsys.readouterr().out

    def test_field_only_issues_report_but_do_not_block(self, tmp_path, capsys):
        sub = tmp_path / "sub.txt"
        sub.write_bytes(
            clean_commercial_file(bs=dict(grouped_fixtures.BS, pan="AABBCCDDEE"))
        )
        out = tmp_path / "out.txt"
        assert main(["commercial", "emit", str(sub), "--out", str(out)]) == 0
        assert out.exists()
        console = capsys.readouterr().out
        assert "Issues found: 1" in console and "Field dropped" in console

    def test_unencodable_value_fails_plainly(self, tmp_path, capsys):
        # 'THRISSUR' in AS's 2-char state slot: no wired validator length-
        # checks it (state catalogue is a stub), so validation passes and
        # the ordinary encode gate refuses — reported, exit 1, no output.
        lines = [
            "AS|01||EAST NADA|||||THRISSUR|" if line.startswith("AS") else line
            for line in codec.split_segment_lines(clean_commercial_file())
        ]
        sub = tmp_path / "sub.txt"
        sub.write_bytes(codec.encode_file(lines))
        out = tmp_path / "out.txt"
        assert main(["commercial", "emit", str(sub), "--out", str(out)]) == 1
        assert not out.exists()
        err = capsys.readouterr().err
        assert "cannot emit" in err and "state_ut" in err


class TestUsage:
    @pytest.mark.parametrize("fmt", ["consumer", "commercial"])
    def test_unknown_command_exits_2(self, fmt):
        with pytest.raises(SystemExit) as excinfo:
            main([fmt, "frobnicate"])
        assert excinfo.value.code == 2


# ---------------------------------------------------------------------------
# Commercial workbook input and the Annex VI score (MVP glue)
# ---------------------------------------------------------------------------

from cecede.commercial import ingest as commercial_ingest  # noqa: E402
from cecede.commercial.segments import SEGMENT_SPECS  # noqa: E402
from cecede.commercial.tests import test_commercial_ingest as ingest_fixtures  # noqa: E402


def commercial_workbook(tmp_path, mapping, sheets):
    book = ingest_fixtures.write_workbook(tmp_path / "book.xlsx", sheets)
    config = tmp_path / "lender.yaml"
    config.write_text(yaml.safe_dump(mapping), encoding="utf-8")
    return book, config


def issue_lines(out: str) -> list[str]:
    return [line for line in out.splitlines() if line.startswith("  - ")]


class TestCommercialWorkbookInput:
    def test_sample_workbook_reports_exactly_the_sample_files_findings(self, tmp_path, capsys):
        # The ingest tests prove the workbook flattens to the decoded sample;
        # this proves the CLI then judges both inputs identically, including
        # the 9-character dates an encode step would have refused outright.
        book, config = commercial_workbook(
            tmp_path, ingest_fixtures.SAMPLE_MAPPING, ingest_fixtures.SAMPLE_SHEETS
        )
        assert main(["commercial", "validate", str(ingest_fixtures.SAMPLE)]) == 0
        from_file = capsys.readouterr().out
        assert main(["commercial", "validate", str(book), "--mapping", str(config)]) == 0
        from_book = capsys.readouterr().out
        assert len(issue_lines(from_book)) == 22
        assert issue_lines(from_book) == issue_lines(from_file)

    def test_clean_workbook_emits_its_flattened_stream(self, tmp_path, capsys):
        book, config = commercial_workbook(
            tmp_path, ingest_fixtures.FULL_MAPPING, ingest_fixtures.FULL_SHEETS
        )
        out = tmp_path / "out.txt"
        assert main([
            "commercial", "emit", str(book), "--mapping", str(config), "--out", str(out)
        ]) == 0
        assert "Wrote 2 borrower(s) / 3 credit facility(ies)" in capsys.readouterr().out
        submission = commercial_ingest.ingest_workbook(
            book, commercial_ingest.load_mapping_config(config)
        )
        assert codec.decode_file(out.read_bytes(), SEGMENT_SPECS) == commercial_ingest.flatten(submission)
        # and the emitted file passes the delimited-file path as well
        assert main(["commercial", "validate", str(out)]) == 0
        assert "No issues found." in capsys.readouterr().out

    def test_grouping_findings_come_first_and_block_emit(self, tmp_path, capsys):
        sheets = dict(ingest_fixtures.FULL_SHEETS)
        headers, rows = sheets["Borrower"]
        sheets["Borrower"] = (headers, rows + [{"Borrower Ref": "B1", "Legal Name": "GAMMA"}])
        book, config = commercial_workbook(tmp_path, ingest_fixtures.FULL_MAPPING, sheets)
        assert main([
            "commercial", "emit", str(book), "--mapping", str(config), "--out", str(tmp_path)
        ]) == 1
        out = capsys.readouterr().out
        assert "BS_DUPLICATE_REF" in issue_lines(out)[0]
        assert "EMIT REFUSED" in out

    def test_workbook_without_mapping_is_a_clear_error(self, tmp_path, capsys):
        book, _ = commercial_workbook(
            tmp_path, ingest_fixtures.FULL_MAPPING, ingest_fixtures.FULL_SHEETS
        )
        assert main(["commercial", "validate", str(book)]) == 1
        assert "pass --mapping" in capsys.readouterr().err

    def test_mapping_with_a_delimited_file_is_a_clear_error(self, tmp_path, capsys):
        _, config = commercial_workbook(
            tmp_path, ingest_fixtures.FULL_MAPPING, ingest_fixtures.FULL_SHEETS
        )
        assert main([
            "commercial", "validate", str(COMMERCIAL_FIXTURE), "--mapping", str(config)
        ]) == 1
        assert "only to a workbook" in capsys.readouterr().err


class TestCommercialScore:
    def test_no_layer_means_no_score_rather_than_a_guess(self, capsys):
        assert main(["commercial", "validate", str(COMMERCIAL_FIXTURE)]) == 0
        out = capsys.readouterr().out
        assert "Data quality score: not computed" in out
        assert "Batch DQI" not in out

    def test_layer_prints_the_annex_vi_batch_score(self, capsys):
        assert main(["commercial", "validate", str(COMMERCIAL_FIXTURE), "--layer", "Middle"]) == 0
        out = capsys.readouterr().out
        assert "Batch DQI: 82.5  (2 borrower(s), RBI Annex VI, Middle layer)" in out

    def test_layer_must_be_one_of_the_four_rbi_layers(self):
        with pytest.raises(SystemExit) as exc:
            main(["commercial", "validate", str(COMMERCIAL_FIXTURE), "--layer", "Small"])
        assert exc.value.code == 2

    def test_clean_but_sparse_data_scores_low(self, tmp_path, capsys):
        # "No issues found" is not "good data": the grouping fixture maps
        # almost no fields, and missing-Required enforcement is still
        # deferred, so validation passes while Annex VI scores it 14.
        book, config = commercial_workbook(
            tmp_path, ingest_fixtures.FULL_MAPPING, ingest_fixtures.FULL_SHEETS
        )
        assert main([
            "commercial", "validate", str(book), "--mapping", str(config), "--layer", "Base"
        ]) == 0
        out = capsys.readouterr().out
        assert "No issues found." in out and "Batch DQI: 14.0" in out
