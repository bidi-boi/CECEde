"""The bundled commercial example in examples/commercial runs as the README says.

It is the CIBIL commercial sample laid out as a lender workbook, dirt
included, so validation reports the sample's 22 findings and emit refuses.
"""

from pathlib import Path

from cecede.cli import main

EXAMPLE = Path(__file__).resolve().parents[3] / "examples" / "commercial"


def test_example_validates_with_the_samples_findings_and_score(capsys):
    assert main([
        "commercial", "validate", str(EXAMPLE / "loans.xlsx"),
        "--mapping", str(EXAMPLE / "lender.yaml"), "--layer", "Base",
    ]) == 0
    out = capsys.readouterr().out
    assert "Issues found: 22" in out
    assert "Batch DQI:" in out and "Base layer" in out


def test_example_emit_is_refused_until_the_data_is_fixed(tmp_path, capsys):
    assert main([
        "commercial", "emit", str(EXAMPLE / "loans.xlsx"),
        "--mapping", str(EXAMPLE / "lender.yaml"), "--out", str(tmp_path),
    ]) == 1
    assert "EMIT REFUSED" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())
