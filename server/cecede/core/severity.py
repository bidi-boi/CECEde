"""Severity taxonomy for validation outcomes (build brief Section 5).

Format-agnostic: the FIELD/SEGMENT/RECORD pattern applies to any UCRF format.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class Severity(Enum):
    FIELD = "FIELD"      # field dropped or defaulted; segment and record survive
    SEGMENT = "SEGMENT"  # segment instance dropped; record may survive
    RECORD = "RECORD"    # entire borrower-account record rejected

    def __lt__(self, other: "Severity") -> bool:
        order = [Severity.FIELD, Severity.SEGMENT, Severity.RECORD]
        return order.index(self) < order.index(other)


@dataclass(frozen=True)
class Issue:
    """One validation failure, tag-addressable for debugging.

    ``message`` is written in plain language (the rendered report shows it to
    NBFC ops staff who don't speak bureau jargon); ``segment``/``field_tag``/
    ``code`` keep it addressable.
    """

    severity: Severity
    segment: str                  # "PN", "TL", ... or "FILE" for envelope issues
    field_tag: str | None         # "07", or None for segment-level conditions
    code: str                     # stable machine code, e.g. "PN07_NOT_A_DATE"
    message: str
    # Spec marks some failures "configurable to reject record": in strict mode
    # the record assembler upgrades these to RECORD.
    configurable_to_record: bool = False


@dataclass
class FieldResult:
    """Outcome of one field-level validation: possibly-normalized value + issues.

    Validators never raise; several UCRF rules *normalize* rather than fail
    (NDPD capped at 900, invalid telephone type defaulting to 00, rate of
    interest truncated to 3 decimals), so the corrected value travels with
    any issues.
    """

    value: str | None
    issues: list[Issue] = field(default_factory=list)
    # Non-failure observations (e.g. a "future use" account-type code): worth
    # surfacing in the report, but the field is kept as-is.
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.issues
