"""The examples/consumer demo kit runs end to end and keeps its pinned numbers.

The five made-up borrowers in examples/consumer/loans.xlsx each show one
outcome: two clean records scoring 100 (one with only a Voter ID), one born
in 1999 (Annex V DOB attribute scores 0), one with account type 00 "Other"
(Account Type attribute scores 0) and one initials-only name (rejected).
"""

from pathlib import Path

from cecede.cli import main

EXAMPLE = Path(__file__).resolve().parents[3] / "examples" / "consumer"


def test_validate_example(capsys):
    assert main([
        "consumer", "validate", str(EXAMPLE / "loans.xlsx"),
        "--mapping", str(EXAMPLE / "lender.yaml"),
    ]) == 0
    out = capsys.readouterr().out
    assert "Records processed: 5" in out
    assert "Batch DQI: 95.0" in out
    assert "Demographics: 95.0  Trade data: 95.0" in out
    assert "Rejected: 1" in out


def test_emit_example(tmp_path, capsys):
    assert main([
        "consumer", "emit", str(EXAMPLE / "loans.xlsx"),
        "--mapping", str(EXAMPLE / "lender.yaml"), "--out", str(tmp_path),
    ]) == 0
    (written,) = list(tmp_path.iterdir())
    data = written.read_bytes()
    assert data.startswith(b"TUDF12NBFC00001")
    assert data.endswith(b"TRLR")
    assert "Wrote 4 record(s)" in capsys.readouterr().out
