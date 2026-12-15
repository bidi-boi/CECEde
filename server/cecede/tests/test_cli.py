"""Step 10: CLI validate/emit end-to-end over real workbooks and configs."""

import re

import pytest
import yaml

from cecede.cli import main
from cecede.tests.test_consumer_ingest import FULL_COLUMNS, FULL_ROW, write_workbook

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


class TestUsage:
    def test_unknown_command_exits_2(self, tmp_path):
        with pytest.raises(SystemExit) as excinfo:
            main(["consumer", "frobnicate"])
        assert excinfo.value.code == 2
