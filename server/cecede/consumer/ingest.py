"""Excel ingestion via per-lender column-mapping configs (spec Section 10).

Target lenders are RBI base-layer NBFCs and smaller — no standardized
internal schemas, so a fixed input template is the wrong call. Each lender
gets one YAML config mapping their arbitrary Excel headers to canonical UCRF
field tags. The format is optimized for CECEde's own team to write quickly
from a sample file:

.. code-block:: yaml

    header:                      # file-envelope values for this lender
      reporting_member_id: NBFC00001
      member_short_name: TESTBANK
    needs_explosion: false       # Section 7 flag, off by default
    columns:
      "Borrower Full Name": PN.01
      "Date of Birth":      PN.07
      "Mobile":             PT.01        # instance 1 implied
      "Office Phone":       PT.01#2      # '#n' = nth instance of a segment
      "Loan Account No":    TL.03
      "Co-applicant Name":  CO1.PN.01    # 'CO<n>.' = co-applicant n (only
      "Co-applicant Role":  CO1.ROLE     #  meaningful with needs_explosion)

All tabular work uses Polars — no pandas anywhere.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dc_field
from datetime import date, datetime
from pathlib import Path

import polars as pl
import yaml

from cecede.consumer.explode import CoApplicant, SourceRecord, explode
from cecede.consumer.segments import (
    SEGMENT_SPECS,
    AccountHistorySegment,
    AddressSegment,
    ConsumerRecord,
    EmailSegment,
    Header,
    IdentificationSegment,
    NameSegment,
    TelephoneSegment,
)
from cecede.core.tlv_codec import CharType

_SEGMENT_MODELS = {
    "ID": IdentificationSegment,
    "PT": TelephoneSegment,
    "EC": EmailSegment,
    "PA": AddressSegment,
    "TH": AccountHistorySegment,
}

_TARGET_RE = re.compile(
    r"^(?:CO(?P<co>[1-9]\d*)\.)?(?:(?P<seg>PN|ID|PT|EC|PA|TL|TH)\.(?P<tag>\d{2})(?:#(?P<idx>[1-9]\d*))?|(?P<role>ROLE))$"
)


class IngestError(ValueError):
    """A mapping config or source workbook cannot be used."""


@dataclass(frozen=True)
class ColumnTarget:
    segment: str | None        # None for the ROLE pseudo-target
    attr: str | None
    instance: int = 1          # 1-based, for repeatable segments
    co_applicant: int | None = None  # 1-based co-applicant number, or None
    is_date: bool = False


@dataclass
class MappingConfig:
    columns: dict[str, ColumnTarget]
    needs_explosion: bool = False
    header: dict[str, str] = dc_field(default_factory=dict)


def parse_target(raw: str) -> ColumnTarget:
    """Parse a canonical target like ``TL.03``, ``PT.01#2`` or ``CO1.PN.07``."""
    match = _TARGET_RE.match(raw.strip())
    if not match:
        raise IngestError(
            f"'{raw}' is not a valid mapping target (expected e.g. 'TL.03', 'PT.01#2', 'CO1.PN.01' or 'CO1.ROLE')."
        )
    co = int(match["co"]) if match["co"] else None
    if match["role"]:
        if co is None:
            raise IngestError(f"'{raw}': ROLE is only valid for a co-applicant (e.g. 'CO1.ROLE').")
        return ColumnTarget(segment=None, attr=None, co_applicant=co)
    segment, tag = match["seg"], match["tag"]
    if co is not None and segment in ("TL", "TH"):
        raise IngestError(
            f"'{raw}': co-applicant columns cannot target {segment} — the facility (and its history) is shared."
        )
    spec_fields = {f.tag: f for f in SEGMENT_SPECS[segment].fields}
    if tag not in spec_fields:
        raise IngestError(f"'{raw}': segment {segment} has no field tag {tag}.")
    f = spec_fields[tag]
    return ColumnTarget(
        segment=segment,
        attr=f.name,
        instance=int(match["idx"]) if match["idx"] else 1,
        co_applicant=co,
        is_date=f.char_type is CharType.NUMERIC and f.fixed_length and f.length == 8,
    )


def load_mapping_config(path: str | Path) -> MappingConfig:
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    if not isinstance(raw.get("columns"), dict) or not raw["columns"]:
        raise IngestError(f"{path}: mapping config needs a non-empty 'columns' section.")
    return MappingConfig(
        columns={source: parse_target(target) for source, target in raw["columns"].items()},
        needs_explosion=bool(raw.get("needs_explosion", False)),
        header={k: str(v) for k, v in (raw.get("header") or {}).items()},
    )


def header_from_config(config: MappingConfig, date_reported: str | None = None) -> Header:
    values = dict(config.header)
    if date_reported is not None:
        values["date_reported"] = date_reported
    allowed = {f.name for f in SEGMENT_SPECS["HEADER"].fields}
    unknown = set(values) - allowed
    if unknown:
        raise IngestError(f"Unknown header field(s) in mapping config: {', '.join(sorted(unknown))}.")
    return Header(**values)


_DATE_PATTERNS = ("%d%m%Y", "%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d")


def _coerce_date(value: str) -> str:
    """Normalize common unambiguous date spellings to DDMMYYYY; anything else
    passes through untouched for the validators to flag."""
    for pattern in _DATE_PATTERNS:
        try:
            return datetime.strptime(value, pattern).strftime("%d%m%Y")
        except ValueError:
            continue
    return value


def cell_to_str(value, is_date: bool = False) -> str | None:
    """One Excel cell -> the engine's raw-string representation (or None)."""
    if value is None:
        return None
    if isinstance(value, (datetime, date)):
        return value.strftime("%d%m%Y") if is_date else str(value)
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, float):
        # Excel numerics arrive as floats; account numbers must not become "123.0"
        value = int(value) if value.is_integer() else value
    text = str(value).strip()
    if not text:
        return None
    return _coerce_date(text) if is_date else text


def read_excel(path: str | Path) -> pl.DataFrame:
    return pl.read_excel(path, engine="calamine")


def build_source_records(df: pl.DataFrame, config: MappingConfig) -> list[SourceRecord]:
    missing = [column for column in config.columns if column not in df.columns]
    if missing:
        raise IngestError(
            "Mapped column(s) not found in the workbook: " + ", ".join(sorted(missing))
        )

    sources: list[SourceRecord] = []
    for row in df.iter_rows(named=True):
        record = ConsumerRecord()
        instances: dict[tuple[str, int], object] = {}
        co_parties: dict[int, CoApplicant] = {}
        co_instances: dict[tuple[int, str, int], object] = {}

        def party_instance(segment: str, index: int, co: int | None):
            """The (possibly new) segment model the value lands on."""
            if co is None:
                if segment == "PN":
                    return record.name
                if segment == "TL":
                    return record.account
                key = (segment, index)
                if key not in instances:
                    instances[key] = _SEGMENT_MODELS[segment]()
                return instances[key]
            party = co_parties.setdefault(co, CoApplicant(name=NameSegment(), role="4"))
            if segment == "PN":
                return party.name
            co_key = (co, segment, index)
            if co_key not in co_instances:
                co_instances[co_key] = _SEGMENT_MODELS[segment]()
            return co_instances[co_key]

        for column, target in config.columns.items():
            value = cell_to_str(row[column], target.is_date)
            if value is None:
                continue
            if target.segment is None:  # CO<n>.ROLE
                co_parties.setdefault(
                    target.co_applicant, CoApplicant(name=NameSegment(), role="4")
                ).role = value
                continue
            setattr(party_instance(target.segment, target.instance, target.co_applicant),
                    target.attr, value)

        lists = {"ID": record.ids, "PT": record.telephones, "EC": record.emails,
                 "PA": record.addresses, "TH": record.history}
        for (segment, index), instance in sorted(instances.items(), key=lambda kv: (kv[0][0], kv[0][1])):
            lists[segment].append(instance)
        for (co, segment, index), instance in sorted(co_instances.items()):
            party = co_parties[co]
            {"ID": party.ids, "PT": party.telephones, "EC": party.emails,
             "PA": party.addresses}[segment].append(instance)

        # a co-applicant with no populated name is a blank spreadsheet column set
        co_applicants = [
            party for _, party in sorted(co_parties.items())
            if party.name.name_field1
        ]
        sources.append(SourceRecord(record=record, co_applicants=co_applicants))
    return sources


def ingest_excel(excel_path: str | Path, config: MappingConfig) -> list[ConsumerRecord]:
    """Workbook -> one ConsumerRecord per borrower-account-role."""
    sources = build_source_records(read_excel(excel_path), config)
    return explode(sources, needs_explosion=config.needs_explosion)
