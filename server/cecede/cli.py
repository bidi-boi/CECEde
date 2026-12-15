"""CLI harness (build step 10).

    python -m cecede consumer validate loans.xlsx --mapping lender.yaml --report report.html
    python -m cecede consumer emit     loans.xlsx --mapping lender.yaml --out submissions/

The rendered report favors plain-language descriptions over UCRF tag jargon —
the audience is NBFC ops staff, not bureau specialists. The underlying issue
objects stay tag-addressable; the report shows the tag only as a small
debugging reference.

Exit codes: 0 = processed; 1 = the file envelope (header) is invalid and the
bureau would reject the whole file; 2 = usage error (argparse).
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
from cecede.core.severity import Severity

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

    emit = commands.add_parser("emit", help="validate and serialize accepted records to a TUDF file")
    common(emit)
    emit.add_argument("--out", help="output file, or a directory to use the bureau naming convention (default: current directory)")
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


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return {"validate": run_validate, "emit": run_emit}[args.command](args)
    except (IngestError, FileNotFoundError) as exc:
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
