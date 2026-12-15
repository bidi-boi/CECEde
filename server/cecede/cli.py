"""CLI harness (consumer: build step 10; commercial: emit session step 3).

    python -m cecede consumer   validate loans.xlsx --mapping lender.yaml --report report.html
    python -m cecede consumer   emit     loans.xlsx --mapping lender.yaml --out submissions/
    python -m cecede commercial validate submission.txt --layer Base
    python -m cecede commercial validate book.xlsx --mapping lender.yaml --layer Base
    python -m cecede commercial emit     book.xlsx --mapping lender.yaml --out submissions/

The rendered report favors plain-language descriptions over UCRF tag jargon —
the audience is NBFC ops staff, not bureau specialists. The underlying issue
objects stay tag-addressable; the report shows the tag only as a small
debugging reference.

Commercial input is either an already-delimited UCRF submission (.txt) or
a lender workbook (.xlsx) with its sheet-mapping YAML. A workbook is
ingested, flattened to the same segment stream a decoded file yields, and
encoded, so both inputs then share one validation and emit path; the
workbook's own grouping findings (duplicate refs, orphan rows, the RS date
gate) are reported ahead of the file findings. ``--layer`` names the
reporting member's RBI regulatory layer, which the Annex VI score needs
(Base-layer members are exempt from the wilful-defaulter attributes);
without it the score is not computed rather than guessed.
``commercial emit`` re-emits in canonical form and refuses outright when any
RECORD-severity issue is present: commercial issues are not yet attributable
to individual borrowers, so unlike consumer emit there is no way to drop
just the offending records.

Exit codes: 0 = processed; 1 = the file (envelope) is invalid and the bureau
would reject it whole, or emit refused/failed; 2 = usage error (argparse).
"""

from __future__ import annotations

import argparse
import html
import sys
from datetime import datetime
from pathlib import Path

from cecede.consumer.assemble import BatchResult, ValidationConfig, assemble_batch
from cecede.consumer.dqi import (
    ATTRIBUTE_LABELS,
    DEMOGRAPHIC_ATTRIBUTES,
    TIER_CLEAN,
    TIER_FIELD,
    TIER_REJECTED,
    TIER_SEGMENT,
    TRADE_ATTRIBUTES,
    ConsumerBatchQuality,
    ConsumerDQIScorer,
)
from cecede.consumer.ingest import (
    IngestError,
    header_from_config,
    ingest_excel,
    load_mapping_config,
)
from cecede.consumer.serialize import emit_filename, serialize_file
from cecede.commercial import emit as commercial
from cecede.commercial import ingest as commercial_ingest
from cecede.commercial.dqi import CommercialDQIScorer, group_borrower_blocks
from cecede.commercial.pipeline import validate_file, validate_stream
from cecede.commercial.segments import SEGMENT_SPECS
from cecede.core import delimited_codec as codec
from cecede.core.severity import Issue, Severity

_TIER_LABELS = {
    TIER_CLEAN: "Clean",
    TIER_FIELD: "Minor fixes applied (fields dropped)",
    TIER_SEGMENT: "Partial data dropped (segments)",
    TIER_REJECTED: "Rejected",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cecede", description="CECEde UCRF/TUDF engine")
    formats = parser.add_subparsers(dest="format", required=True)
    consumer = formats.add_parser("consumer", help="consumer (TUDF) format")
    commands = consumer.add_subparsers(dest="command", required=True)

    def common(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("input", help="source Excel workbook (.xlsx)")
        sub.add_argument("--mapping", "-m", required=True, help="lender column-mapping YAML")
        sub.add_argument("--date-reported", help="header 'date reported and certified' (DDMMYYYY); overrides the mapping config")
        sub.add_argument("--strict", action="store_true", help="upgrade 'configurable to reject record' rules to record-level")

    validate = commands.add_parser("validate", help="validate a workbook and produce a quality report")
    common(validate)
    validate.add_argument("--report", help="write an HTML report to this path")
    validate.set_defaults(func=run_validate)

    emit = commands.add_parser("emit", help="validate and serialize accepted records to a TUDF file")
    common(emit)
    emit.add_argument("--out", help="output file, or a directory to use the bureau naming convention (default: current directory)")
    emit.set_defaults(func=run_emit)

    commercial_parser = formats.add_parser("commercial", help="commercial (UCRF) format")
    commercial_commands = commercial_parser.add_subparsers(dest="command", required=True)

    def commercial_common(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("input", help="UCRF submission file (.txt) or lender workbook (.xlsx)")
        sub.add_argument("--mapping", "-m", help="sheet-mapping YAML; required for a workbook")
        sub.add_argument(
            "--layer",
            choices=sorted(_LAYERS),
            help="the reporting member's RBI regulatory layer; needed for the Annex VI score",
        )

    c_validate = commercial_commands.add_parser(
        "validate", help="validate a UCRF submission or workbook and score it"
    )
    commercial_common(c_validate)
    c_validate.set_defaults(func=run_commercial_validate)

    c_emit = commercial_commands.add_parser(
        "emit",
        help="validate a UCRF submission or workbook and emit it in canonical form",
        description="Refuses to emit while any record-rejecting issue is present: "
        "commercial issues cannot yet be attributed to individual borrowers, so "
        "there is no way to drop only the offending records.",
    )
    commercial_common(c_emit)
    c_emit.add_argument("--out", help="output file, or a directory to use the bureau naming convention (default: current directory)")
    c_emit.set_defaults(func=run_commercial_emit)
    return parser


def _run_batch(args) -> tuple[BatchResult, ConsumerBatchQuality]:
    config = load_mapping_config(args.mapping)
    records = ingest_excel(args.input, config)
    header = header_from_config(config, date_reported=args.date_reported)
    batch = assemble_batch(records, header, ValidationConfig(strict_mode=args.strict))
    quality = ConsumerDQIScorer().score_batch(batch.records)
    return batch, quality


def _print_summary(batch: BatchResult, quality: ConsumerBatchQuality) -> None:
    if batch.file_rejected:
        print("FILE REJECTED - the header is invalid:")
        for issue in batch.header_issues:
            print(f"  - {issue.message}")
        return
    percentages = quality.tier_percentages()
    print(f"Records processed: {quality.record_count}")
    dqi = f"{quality.batch_dqi}" if quality.batch_dqi is not None else "n/a (no records survived)"
    print(f"Batch DQI: {dqi}")
    if quality.batch_dqi is not None:
        print(f"  Demographics: {quality.demographics_dqi}  Trade data: {quality.trade_dqi}  (RBI Annex V)")
    for tier in (TIER_CLEAN, TIER_FIELD, TIER_SEGMENT, TIER_REJECTED):
        count = quality.tier_counts.get(tier, 0)
        print(f"  {_TIER_LABELS[tier]}: {count} ({percentages.get(tier, 0.0)}%)")


def run_validate(args) -> int:
    batch, quality = _run_batch(args)
    _print_summary(batch, quality)
    if args.report:
        Path(args.report).write_text(render_html_report(batch, quality), encoding="utf-8")
        print(f"Report written to {args.report}")
    return 1 if batch.file_rejected else 0


def run_emit(args) -> int:
    batch, quality = _run_batch(args)
    _print_summary(batch, quality)
    if batch.file_rejected:
        return 1

    accepted = batch.accepted_records()
    data = serialize_file(batch.header, [validated.record for validated in accepted])
    out = Path(args.out) if args.out else Path.cwd()
    if out.is_dir():
        out = out / emit_filename(batch.header.reporting_member_id or "MEMBER", datetime.now())
    out.write_bytes(data)
    rejected = len(batch.records) - len(accepted)
    print(f"Wrote {len(accepted)} record(s) to {out}" + (f" ({rejected} rejected record(s) excluded)" if rejected else ""))
    return 0


# ---------------------------------------------------------------------------
# Commercial (UCRF)
# ---------------------------------------------------------------------------


def _print_commercial_issues(issues: list[Issue]) -> None:
    if not issues:
        print("No issues found.")
        return
    print(f"Issues found: {len(issues)}")
    for issue in issues:
        label, _ = _SEVERITY_LABELS[issue.severity]
        tag = f"{issue.segment}.{issue.field_tag}" if issue.field_tag else issue.segment
        # ASCII-only console output: the fancy separator the HTML report
        # uses becomes mojibake under Windows console code pages.
        print(f"  - [{label}] {issue.message} ({tag} {issue.code})")


def _commercial_file_rejecting(issues: list[Issue]) -> list[Issue]:
    """Findings that reject the whole file (source Section 6): a framing
    failure, an illegal Table 2 sequence, or TS count problems — all carried
    on the FILE/TS pseudo-segments at RECORD severity."""
    return [
        i
        for i in issues
        if i.severity is Severity.RECORD and i.segment in ("FILE", "TS")
    ]


_LAYERS = ("Base", "Middle", "Upper", "Top")
_WORKBOOK_SUFFIXES = (".xlsx", ".xlsm")


def _commercial_input(args) -> tuple[list[tuple[str, dict]] | None, list[Issue]]:
    """The decoded segment stream and every finding, envelope first.

    A .txt file goes through the full pipeline; if it cannot be decoded the
    stream is None (the FILE_UNPARSEABLE finding says why). A workbook is
    ingested through its mapping and flattened into the same stream shape,
    then validated directly; its grouping findings come first."""
    path = Path(args.input)
    if path.suffix.lower() not in _WORKBOOK_SUFFIXES:
        if args.mapping:
            raise commercial_ingest.IngestError(
                "--mapping applies only to a workbook (.xlsx); this input is "
                "read as a delimited submission file."
            )
        data = path.read_bytes()
        issues = validate_file(data)
        try:
            stream = codec.decode_file(data, SEGMENT_SPECS)
        except codec.DelimitedCodecError:
            stream = None
        return stream, issues
    if not args.mapping:
        raise commercial_ingest.IngestError(
            "a workbook needs its sheet-mapping YAML: pass --mapping."
        )
    config = commercial_ingest.load_mapping_config(args.mapping)
    submission = commercial_ingest.ingest_workbook(path, config)
    stream = commercial_ingest.flatten(submission)
    return stream, list(submission.issues) + validate_stream(stream)


def _print_commercial_dqi(stream, layer: str | None) -> None:
    if layer is None:
        print(
            "Data quality score: not computed. Pass --layer "
            f"{'|'.join(_LAYERS)} (the member's RBI regulatory layer)."
        )
        return
    quality = CommercialDQIScorer(layer).score_batch(group_borrower_blocks(stream))
    score = "n/a" if quality.batch_dqi is None else f"{quality.batch_dqi}"
    print(
        f"Batch DQI: {score}  ({quality.record_count} borrower(s), "
        f"RBI Annex VI, {layer} layer)"
    )


def run_commercial_validate(args) -> int:
    stream, issues = _commercial_input(args)
    _print_commercial_issues(issues)
    if _commercial_file_rejecting(issues):
        print("FILE REJECTED - the bureau would reject this whole file.")
        return 1
    _print_commercial_dqi(stream, args.layer)
    return 0


def run_commercial_emit(args) -> int:
    stream, issues = _commercial_input(args)
    _print_commercial_issues(issues)
    record_rejecting = [i for i in issues if i.severity is Severity.RECORD]
    if record_rejecting:
        print(
            f"EMIT REFUSED - {len(record_rejecting)} record-rejecting issue(s) "
            "present, and commercial issues cannot yet be attributed to "
            "individual borrowers to drop them. Fix the data and rerun."
        )
        return 1
    try:
        # A stream exists here: an undecodable file carries a RECORD finding.
        grouped = commercial.group_decoded(stream)
        emitted = commercial.emit_file(grouped)
    except (codec.DelimitedCodecError, commercial.EmitError) as exc:
        # e.g. an over-length value in a field no wired validator length-
        # checks: the ordinary encode gate refuses it.
        print(f"Error: cannot emit - {exc}", file=sys.stderr)
        return 1
    out = Path(args.out) if args.out else Path.cwd()
    if out.is_dir():
        hd = grouped.hd
        out = out / commercial.emit_filename(
            hd.get("member_id") or "MEMBER",
            hd.get("date_of_creation_and_certification")
            or f"{datetime.now():%d%m%Y}",
            datetime.now(),
        )
    out.write_bytes(emitted)
    facilities = sum(len(b.facilities) for b in grouped.borrowers)
    print(
        f"Wrote {len(grouped.borrowers)} borrower(s) / {facilities} credit "
        f"facility(ies) in canonical form to {out}"
    )
    _print_commercial_dqi(stream, args.layer)
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (IngestError, commercial_ingest.IngestError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


# ---------------------------------------------------------------------------
# HTML report
# ---------------------------------------------------------------------------

_SEVERITY_LABELS = {
    Severity.FIELD: ("Field dropped", "sev-field"),
    Severity.SEGMENT: ("Section dropped", "sev-segment"),
    Severity.RECORD: ("Record rejected", "sev-record"),
}

_STYLE = """
body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 60rem; color: #1a1a2e; }
h1 { font-size: 1.4rem; } h2 { font-size: 1.1rem; margin-top: 2rem; }
table { border-collapse: collapse; width: 100%; margin-top: .5rem; }
th, td { text-align: left; padding: .4rem .6rem; border-bottom: 1px solid #ddd; font-size: .9rem; }
th { background: #f4f4f8; }
.tiles { display: flex; gap: 1rem; margin-top: 1rem; flex-wrap: wrap; }
.tile { border: 1px solid #ddd; border-radius: .5rem; padding: .8rem 1.2rem; min-width: 9rem; }
.tile .value { font-size: 1.6rem; font-weight: 600; }
.tile .label { font-size: .8rem; color: #666; }
.sev-field { color: #8a6d00; } .sev-segment { color: #b45309; } .sev-record { color: #b91c1c; font-weight: 600; }
.tag { color: #999; font-size: .75rem; font-family: monospace; }
.rejected-banner { background: #fee; border: 1px solid #b91c1c; padding: 1rem; border-radius: .5rem; }
"""


def _tile(value, label) -> str:
    return f'<div class="tile"><div class="value">{html.escape(str(value))}</div><div class="label">{html.escape(label)}</div></div>'


def render_html_report(batch: BatchResult, quality: ConsumerBatchQuality) -> str:
    parts = [f"<style>{_STYLE}</style>", "<h1>CECEde validation report</h1>"]

    if batch.file_rejected:
        items = "".join(f"<li>{html.escape(i.message)}</li>" for i in batch.header_issues)
        parts.append(f'<div class="rejected-banner"><strong>The bureau would reject this whole file.</strong><ul>{items}</ul></div>')
        return "\n".join(parts)

    dqi = quality.batch_dqi if quality.batch_dqi is not None else "n/a"
    accepted = quality.record_count - quality.tier_counts.get(TIER_REJECTED, 0)
    parts.append('<div class="tiles">')
    parts.append(_tile(quality.record_count, "records processed"))
    parts.append(_tile(accepted, "will be submitted"))
    parts.append(_tile(quality.tier_counts.get(TIER_REJECTED, 0), "rejected"))
    parts.append(_tile(dqi, "batch DQI (0-100)"))
    parts.append("</div>")

    if quality.batch_dqi is not None:
        def dqi_rows(keys):
            return "".join(
                f"<tr><td>{html.escape(ATTRIBUTE_LABELS[key])}</td>"
                f"<td>{quality.attribute_pass_rates[key]}%</td></tr>"
                for key in keys
            )
        parts.append(
            "<h2>Data quality score (RBI Annex V)</h2>"
            f"<p>Demographics {quality.demographics_dqi} and trade data {quality.trade_dqi}; "
            "the batch DQI is their average. Each line below is worth 20 points in its half, "
            "earned by the share of submitted records that meet it.</p>"
            "<table><tr><th>Demographics</th><th>Records meeting it</th></tr>"
            + dqi_rows(DEMOGRAPHIC_ATTRIBUTES)
            + "<tr><th>Trade data</th><th>Records meeting it</th></tr>"
            + dqi_rows(TRADE_ATTRIBUTES)
            + "</table>"
        )

    percentages = quality.tier_percentages()
    rows = "".join(
        f"<tr><td>{html.escape(_TIER_LABELS[tier])}</td>"
        f"<td>{quality.tier_counts.get(tier, 0)}</td>"
        f"<td>{percentages.get(tier, 0.0)}%</td></tr>"
        for tier in (TIER_CLEAN, TIER_FIELD, TIER_SEGMENT, TIER_REJECTED)
    )
    parts.append(f"<h2>Records by outcome</h2><table><tr><th>Outcome</th><th>Records</th><th>Share</th></tr>{rows}</table>")

    issue_rows = []
    for index, validated in enumerate(batch.records, start=1):
        borrower = validated.record.name.name_field1 or "(no name)"
        for issue in sorted(validated.issues, key=lambda i: i.severity, reverse=True):
            label, css = _SEVERITY_LABELS[issue.severity]
            tag = f"{issue.segment}.{issue.field_tag}" if issue.field_tag else issue.segment
            issue_rows.append(
                f'<tr><td>{index}</td><td>{html.escape(borrower)}</td>'
                f'<td class="{css}">{label}</td>'
                f'<td>{html.escape(issue.message)} <span class="tag">{html.escape(tag)} · {html.escape(issue.code)}</span></td></tr>'
            )
        for warning in validated.warnings:
            issue_rows.append(
                f'<tr><td>{index}</td><td>{html.escape(borrower)}</td>'
                f'<td>Note</td><td>{html.escape(warning)}</td></tr>'
            )
    if issue_rows:
        parts.append(
            "<h2>What needs attention</h2>"
            "<table><tr><th>Row</th><th>Borrower</th><th>Outcome</th><th>Details</th></tr>"
            + "".join(issue_rows) + "</table>"
        )
    else:
        parts.append("<h2>What needs attention</h2><p>Nothing — every record is clean.</p>")
    return "\n".join(parts)
