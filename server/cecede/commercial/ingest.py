"""Commercial Excel ingestion via per-lender sheet-mapping configs.

Commercial follows consumer ingestion's philosophy — one hand-written YAML
per lender, mapping their arbitrary workbook to canonical UCRF fields — but
not its schema: consumer's ``#n``/``CO<n>`` mini-language exists to pack
multiple segment instances into one flat row, and a multi-sheet workbook
has no such problem. Here each sheet feeds exactly one segment type, and a
``key`` column per sheet expresses the nesting:

.. code-block:: yaml

    header:                          # HD field values for this lender
      member_id: NBFC00001
    sheets:
      Borrower:                      # the lender's actual sheet name
        key: "Borrower Ref"          # synthetic, ingestion-time only
        columns:
          "Legal Name": BS.04        # <segment>.<1-based spec field number>
          "PAN":        BS.08
      Guarantor:
        key: "Loan Account No"       # joins on the facility sheet's CR.02
        columns: {...}

Join keys are CECEde-internal grouping constructs and never appear in
emitted TUDF output — grouping there is pure sequence/position. ``Borrower
Ref`` is fully synthetic (BS carries no member-assigned reference field,
source 7.2); the facility-level key is the CR.02 account number, which a
valid file may not repeat per branch (source Section 3) but a raw workbook
can — so duplicates are detected and flagged, never silently misattributed.

All tabular work uses Polars — no pandas anywhere.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field as dc_field
from datetime import date, datetime
from pathlib import Path

import polars as pl
import yaml

from cecede.commercial.segments import HD_SPEC, SEGMENT_SPECS, TS_SPEC
from cecede.core.delimited_codec import FieldType
from cecede.core.severity import Issue, Severity

# RBI Master Directions Section 16(6), Explanation (a): reporting of RS data
# is mandatory for all accounts opened on or after July 01, 2018. The CIBIL
# source (7.4) exempts borrowers reported under Credit Type 9026 (Factoring
# without Recourse - Buyer).
RS_MANDATE_START = date(2018, 7, 1)
RS_EXEMPT_CREDIT_TYPE = "9026"

# Sheets may feed exactly these segments; HD comes from the config's
# ``header`` block and TS is computed, so neither is a mapping target.
_BORROWER_CHILD_SEGMENTS = ("AS", "RS")
_FACILITY_CHILD_SEGMENTS = ("GS", "SS", "CD")
_SHEET_SEGMENTS = ("BS", "CR") + _BORROWER_CHILD_SEGMENTS + _FACILITY_CHILD_SEGMENTS

_TARGET_RE = re.compile(r"^(?P<seg>[A-Z]{2})\.(?P<num>\d{2})$")


class IngestError(ValueError):
    """A mapping config or source workbook cannot be used."""


@dataclass(frozen=True)
class ColumnTarget:
    segment: str
    field_number: int          # 1-based, as printed in the spec's field table
    name: str                  # the FieldSpec name the value lands on
    is_date: bool = False


@dataclass(frozen=True)
class SheetConfig:
    name: str                  # the lender's sheet name in the workbook
    segment: str
    key: str                   # grouping column; not itself a mapping target
    columns: dict[str, ColumnTarget]


@dataclass
class MappingConfig:
    sheets: dict[str, SheetConfig]        # keyed by workbook sheet name
    header: dict[str, str | None] = dc_field(default_factory=dict)

    @property
    def by_segment(self) -> dict[str, SheetConfig]:
        return {cfg.segment: cfg for cfg in self.sheets.values()}


@dataclass
class CreditFacility:
    values: dict[str, str | None]
    guarantors: list[dict[str, str | None]] = dc_field(default_factory=list)
    securities: list[dict[str, str | None]] = dc_field(default_factory=list)
    dishonours: list[dict[str, str | None]] = dc_field(default_factory=list)


@dataclass
class Borrower:
    values: dict[str, str | None]
    addresses: list[dict[str, str | None]] = dc_field(default_factory=list)
    relationships: list[dict[str, str | None]] = dc_field(default_factory=list)
    facilities: list[CreditFacility] = dc_field(default_factory=list)


@dataclass
class CommercialSubmission:
    header: dict[str, str | None]         # sparse HD field name -> value
    borrowers: list[Borrower]
    issues: list[Issue]


def parse_target(raw: str) -> ColumnTarget:
    """Parse a canonical target like ``BS.04`` or ``CR.02``.

    The number is the field's 1-based position in the source spec's field
    table (field 1 is always the segment identifier and cannot be mapped).
    """
    match = _TARGET_RE.match(raw.strip())
    if not match:
        raise IngestError(
            f"'{raw}' is not a valid mapping target (expected e.g. 'BS.04': "
            "segment identifier, dot, two-digit spec field number)."
        )
    segment, num = match["seg"], int(match["num"])
    if segment not in _SHEET_SEGMENTS:
        detail = (
            "HD values belong in the config's 'header' block and TS is computed"
            if segment in ("HD", "TS")
            else f"valid segments: {', '.join(_SHEET_SEGMENTS)}"
        )
        raise IngestError(f"'{raw}': columns cannot target {segment} — {detail}.")
    spec = SEGMENT_SPECS[segment]
    if not 2 <= num <= len(spec.fields):
        raise IngestError(
            f"'{raw}': {segment} has fields 02-{len(spec.fields):02d} "
            "(field 01 is the segment identifier itself)."
        )
    f = spec.fields[num - 1]
    if f.name in ("filler", "future_use"):
        raise IngestError(
            f"'{raw}': {segment} field {num:02d} is reserved for future use "
            "and must be reported blank — mapping a column to it is a mistake."
        )
    return ColumnTarget(
        segment=segment,
        field_number=num,
        name=f.name,
        is_date=f.field_type is FieldType.DATE,
    )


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


def _parse_header(raw: dict) -> dict[str, str | None]:
    allowed = {
        f.name: f for f in HD_SPEC.fields
        if f.name not in ("segment_identifier", "filler")
    }
    unknown = set(raw) - set(allowed)
    if unknown:
        raise IngestError(
            f"Unknown header field(s) in mapping config: {', '.join(sorted(unknown))}."
        )
    return {
        name: cell_to_str(value, allowed[name].field_type is FieldType.DATE)
        for name, value in raw.items()
    }


def load_mapping_config(path: str | Path) -> MappingConfig:
    with open(path, "r", encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    sheets_raw = raw.get("sheets")
    if not isinstance(sheets_raw, dict) or not sheets_raw:
        raise IngestError(f"{path}: mapping config needs a non-empty 'sheets' section.")

    sheets: dict[str, SheetConfig] = {}
    by_segment: dict[str, str] = {}
    for name, entry in sheets_raw.items():
        if not isinstance(entry, dict):
            raise IngestError(f"{path}: sheet '{name}' must be a mapping.")
        key = entry.get("key")
        if not isinstance(key, str) or not key.strip():
            raise IngestError(f"{path}: sheet '{name}' needs a 'key' column name.")
        columns_raw = entry.get("columns")
        if not isinstance(columns_raw, dict) or not columns_raw:
            raise IngestError(f"{path}: sheet '{name}' needs a non-empty 'columns' section.")
        columns = {source: parse_target(target) for source, target in columns_raw.items()}
        segments = {target.segment for target in columns.values()}
        if len(segments) > 1:
            raise IngestError(
                f"{path}: sheet '{name}' maps columns into multiple segments "
                f"({', '.join(sorted(segments))}) — one sheet feeds one segment."
            )
        segment = segments.pop()
        if segment in by_segment:
            raise IngestError(
                f"{path}: sheets '{by_segment[segment]}' and '{name}' both feed "
                f"{segment} — one sheet per segment."
            )
        by_segment[segment] = name
        sheets[name] = SheetConfig(name=name, segment=segment, key=key, columns=columns)

    if "BS" not in by_segment:
        raise IngestError(f"{path}: a Borrower (BS) sheet is required.")
    facility_children = [s for s in _FACILITY_CHILD_SEGMENTS if s in by_segment]
    if facility_children:
        cr_name = by_segment.get("CR")
        if cr_name is None:
            raise IngestError(
                f"{path}: {'/'.join(facility_children)} sheet(s) need a Credit "
                "Facility (CR) sheet to join against."
            )
        cr_columns = sheets[cr_name].columns.values()
        if not any(target.field_number == 2 for target in cr_columns):
            raise IngestError(
                f"{path}: sheet '{cr_name}' must map the account-number column "
                f"(CR.02) so {'/'.join(facility_children)} rows have a facility "
                "reference to join against."
            )

    return MappingConfig(sheets=sheets, header=_parse_header(raw.get("header") or {}))


def read_workbook(path: str | Path) -> dict[str, pl.DataFrame]:
    return pl.read_excel(path, sheet_id=0, engine="calamine")


def _sheet_rows(
    frames: dict[str, pl.DataFrame], cfg: SheetConfig
) -> list[tuple[str | None, dict[str, str | None]]]:
    """One sheet -> (key value, full canonical values dict) per non-blank row."""
    if cfg.name not in frames:
        raise IngestError(
            f"Sheet '{cfg.name}' not found in the workbook "
            f"(it has: {', '.join(sorted(frames))})."
        )
    df = frames[cfg.name]
    missing = [c for c in (cfg.key, *cfg.columns) if c not in df.columns]
    if missing:
        raise IngestError(
            f"Sheet '{cfg.name}' is missing mapped column(s): " + ", ".join(sorted(missing))
        )
    spec = SEGMENT_SPECS[cfg.segment]
    rows: list[tuple[str | None, dict[str, str | None]]] = []
    for row in df.iter_rows(named=True):
        key = cell_to_str(row[cfg.key])
        values: dict[str, str | None] = {f.name: None for f in spec.fields}
        values["segment_identifier"] = cfg.segment
        populated = False
        for column, target in cfg.columns.items():
            value = cell_to_str(row[column], target.is_date)
            if value is not None:
                populated = True
            values[target.name] = value
        if key is None and not populated:
            continue  # an entirely blank spreadsheet row, not data
        rows.append((key, values))
    return rows


def _issue(severity: Severity, segment: str, code: str, message: str) -> Issue:
    return Issue(severity, segment, None, code, message)


def group_workbook(
    frames: dict[str, pl.DataFrame], config: MappingConfig
) -> CommercialSubmission:
    """Grouped, canonical-tagged records at the corrected nesting:
    Borrower -> [Address*, Relationship*, CreditFacility -> [Guarantor*,
    Security*, Dishonour*]].

    Grouping-integrity defects never silently misattribute: duplicate refs
    keep every row (children attach to the first occurrence) and report at
    RECORD severity; child rows with a blank or unknown reference are
    dropped and reported at SEGMENT severity.
    """
    by_segment = config.by_segment
    issues: list[Issue] = []

    borrowers: list[Borrower] = []
    borrowers_by_ref: dict[str, Borrower] = {}
    bs_cfg = by_segment["BS"]
    for key, values in _sheet_rows(frames, bs_cfg):
        borrower = Borrower(values=values)
        borrowers.append(borrower)
        if key is None:
            issues.append(_issue(
                Severity.RECORD, "BS", "BS_ROW_WITHOUT_REF",
                f"A row in sheet '{bs_cfg.name}' has no value in its "
                f"'{bs_cfg.key}' column, so rows in the other sheets cannot "
                "be attached to this borrower.",
            ))
        elif key in borrowers_by_ref:
            issues.append(_issue(
                Severity.RECORD, "BS", "BS_DUPLICATE_REF",
                f"Borrower reference '{key}' appears on more than one row of "
                f"sheet '{bs_cfg.name}'; rows referencing it are attached to "
                "the first occurrence, which may be the wrong borrower.",
            ))
        else:
            borrowers_by_ref[key] = borrower

    facilities_by_ref: dict[str, CreditFacility] = {}
    cr_cfg = by_segment.get("CR")
    facility_children_configured = any(s in by_segment for s in _FACILITY_CHILD_SEGMENTS)
    if cr_cfg is not None:
        for key, values in _sheet_rows(frames, cr_cfg):
            if key is None:
                issues.append(_issue(
                    Severity.SEGMENT, "CR", "CR_ROW_WITHOUT_REF",
                    f"A row in sheet '{cr_cfg.name}' has no value in its "
                    f"'{cr_cfg.key}' column and cannot be attached to a "
                    "borrower; the row was dropped.",
                ))
                continue
            borrower = borrowers_by_ref.get(key)
            if borrower is None:
                issues.append(_issue(
                    Severity.SEGMENT, "CR", "CR_ORPHAN_ROW",
                    f"A row in sheet '{cr_cfg.name}' references borrower "
                    f"'{key}', which no borrower row defines; the row was "
                    "dropped.",
                ))
                continue
            facility = CreditFacility(values=values)
            borrower.facilities.append(facility)
            ref = values["account_number"]
            if ref is None:
                if facility_children_configured:
                    issues.append(_issue(
                        Severity.SEGMENT, "CR", "CR_ROW_WITHOUT_ACCOUNT_NUMBER",
                        f"A credit facility row in sheet '{cr_cfg.name}' has "
                        "no account number, so guarantor/security/dishonour "
                        "rows cannot be attached to it.",
                    ))
            elif ref in facilities_by_ref:
                # A valid file never repeats an account number per branch
                # (source Section 3), but a raw workbook can.
                issues.append(_issue(
                    Severity.RECORD, "CR", "CR_DUPLICATE_ACCOUNT_NUMBER",
                    f"Account number '{ref}' appears on more than one row of "
                    f"sheet '{cr_cfg.name}'; rows referencing it are attached "
                    "to the first occurrence, which may be the wrong facility.",
                ))
            else:
                facilities_by_ref[ref] = facility

    attach_plans = [
        (segment, borrowers_by_ref, "borrower")
        for segment in _BORROWER_CHILD_SEGMENTS
    ] + [
        (segment, facilities_by_ref, "credit facility")
        for segment in _FACILITY_CHILD_SEGMENTS
    ]
    child_lists = {
        "AS": lambda parent: parent.addresses,
        "RS": lambda parent: parent.relationships,
        "GS": lambda parent: parent.guarantors,
        "SS": lambda parent: parent.securities,
        "CD": lambda parent: parent.dishonours,
    }
    for segment, parents_by_ref, parent_kind in attach_plans:
        cfg = by_segment.get(segment)
        if cfg is None:
            continue
        for key, values in _sheet_rows(frames, cfg):
            if key is None:
                issues.append(_issue(
                    Severity.SEGMENT, segment, f"{segment}_ROW_WITHOUT_REF",
                    f"A row in sheet '{cfg.name}' has no value in its "
                    f"'{cfg.key}' column and cannot be attached to a "
                    f"{parent_kind}; the row was dropped.",
                ))
                continue
            parent = parents_by_ref.get(key)
            if parent is None:
                issues.append(_issue(
                    Severity.SEGMENT, segment, f"{segment}_ORPHAN_ROW",
                    f"A row in sheet '{cfg.name}' references {parent_kind} "
                    f"'{key}', which nothing defines; the row was dropped.",
                ))
                continue
            child_lists[segment](parent).append(values)

    issues += validate_rs_presence(borrowers)
    return CommercialSubmission(header=dict(config.header), borrowers=borrowers, issues=issues)


def ingest_workbook(excel_path: str | Path, config: MappingConfig) -> CommercialSubmission:
    """Workbook -> grouped canonical records + grouping/validation issues."""
    return group_workbook(read_workbook(excel_path), config)


def _parse_ddmmyyyy(value: str | None) -> date | None:
    """Strictly DDMMYYYY — exactly the wire format, nothing looser."""
    if value is None or len(value) != 8 or not value.isdigit():
        return None
    try:
        return datetime.strptime(value, "%d%m%Y").date()
    except ValueError:
        return None


def validate_rs_presence(borrowers: list[Borrower]) -> list[Issue]:
    """The RS date-gate: a borrower with no relationship rows is a finding
    only when a facility proves the mandate applies — sanctioned on/after
    1 July 2018 (RBI Master Directions 16(6)) and not Credit Type 9026
    (source 7.4 exemption). A facility whose sanction date does not parse
    cannot trigger the gate; the malformed date is its own finding elsewhere.
    """
    issues: list[Issue] = []
    for borrower in borrowers:
        if borrower.relationships:
            continue
        for facility in borrower.facilities:
            if facility.values.get("credit_type") == RS_EXEMPT_CREDIT_TYPE:
                continue
            sanctioned = _parse_ddmmyyyy(facility.values.get("sanction_date"))
            if sanctioned is None or sanctioned < RS_MANDATE_START:
                continue
            name = borrower.values.get("borrower_name") or "(unnamed)"
            issues.append(_issue(
                Severity.RECORD, "RS", "RS_REQUIRED_MISSING",
                f"Borrower '{name}' has no relationship rows, but credit "
                f"facility '{facility.values.get('account_number') or '?'}' "
                f"was sanctioned on {facility.values['sanction_date']} — "
                "relationship reporting is mandatory for accounts opened on "
                "or after 1 July 2018 (RBI Master Directions).",
            ))
            break
    return issues


def flatten(submission: CommercialSubmission) -> list[tuple[str, dict[str, str | None]]]:
    """Grouped records -> a complete (identifier, values) file stream in
    Table 2 order: HD from the config header, each borrower block at the
    corrected nesting, then TS with computed BS/CR counts. The exact shape
    ``decode_file`` yields, so the sequencing checks, per-segment validators
    and the emit path consume it unchanged.
    """
    hd: dict[str, str | None] = {f.name: None for f in HD_SPEC.fields}
    hd["segment_identifier"] = "HD"
    hd.update(submission.header)
    out: list[tuple[str, dict[str, str | None]]] = [("HD", hd)]
    facility_count = 0
    for borrower in submission.borrowers:
        out.append(("BS", borrower.values))
        out += [("AS", values) for values in borrower.addresses]
        out += [("RS", values) for values in borrower.relationships]
        for facility in borrower.facilities:
            facility_count += 1
            out.append(("CR", facility.values))
            out += [("GS", values) for values in facility.guarantors]
            out += [("SS", values) for values in facility.securities]
            out += [("CD", values) for values in facility.dishonours]
    ts: dict[str, str | None] = {f.name: None for f in TS_SPEC.fields}
    ts["segment_identifier"] = "TS"
    ts["number_of_borrower_segments"] = str(len(submission.borrowers))
    ts["number_of_credit_facility_segments"] = str(facility_count)
    out.append(("TS", ts))
    return out
