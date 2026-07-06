"""Generic TLV / fixed-positional segment schema and byte codec.

Format-agnostic by design: this module knows about tag+length+value framing,
fixed-segment positional framing and the UCRF padding conventions, but nothing
about "consumer", "PN" or "TL". A concrete format (consumer today, commercial
in Phase 2) supplies :class:`SegmentSpec` tables and gets byte encoding for
free.

Encoding/decoding logic lands in build step 7; this module currently defines
the schema vocabulary that the step-2 segment models are declared in.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class CharType(Enum):
    """UCRF character types (spec Section 3 legend)."""

    ALPHA = "A"                    # alphabetic
    NUMERIC = "N"                  # numeric
    DECIMAL = "D"                  # decimal number
    ALPHANUMERIC = "A/N"           # alphanumeric
    ALPHANUMERIC_SPACE = "A/N*"    # alphanumeric + space
    PRINTABLE = "P"                # printable ASCII 32-126 / space / - / ~


class Requirement(Enum):
    """UCRF field-type column: when a field must be present."""

    REQUIRED = "Required"
    WHEN_AVAILABLE = "WhenAvailable"
    SEE_COMMENTS = "SeeComments"   # conditionally required; condition lives in the rule


class Framing(Enum):
    TLV = "tlv"       # each field is [2-byte tag][2-byte length][value]
    FIXED = "fixed"   # pure positional bytes, no tags or length prefixes


@dataclass(frozen=True)
class FieldSpec:
    """One field of a segment, as transcribed from the spec's field table."""

    tag: str | None            # 2-byte TLV tag ("01".."49"), segment-tag mnemonic
                               # ("PN", "TL", ...), or None inside FIXED segments
    name: str                  # python-side identifier, matches the model attribute
    char_type: CharType
    length: int                # fixed byte length, or max byte length if variable
    fixed_length: bool         # F(ixed) vs V(ariable)
    requirement: Requirement = Requirement.WHEN_AVAILABLE
    signed: bool = False       # signed numeric: +/- occupies the rightmost byte


@dataclass(frozen=True)
class SegmentSpec:
    """One segment type, as transcribed from the spec's overview + field tables."""

    name: str                       # "PN", "ID", ... "HEADER", "ES", "TRLR"
    framing: Framing
    fields: tuple[FieldSpec, ...]
    max_bytes_declared: int         # the overview table's stated max segment size
    max_per_record: int = 1
    # For repeatable TLV segments the segment-tag value is <prefix><2-digit
    # ordinal> (I01..I08, T01..T10, ...); for single-instance segments it is a
    # literal ("N01", "T001").
    tag_value_literal: str | None = None
    tag_value_prefix: str | None = None

    def max_bytes_computed(self) -> int:
        """Max output size implied by the field table (framing + value maxima).

        For most segments this equals ``max_bytes_declared``. The source spec's
        own arithmetic is internally inconsistent for PT (fields sum to 51 vs a
        declared 28) and TL (430 vs 433) — both values are kept so the
        discrepancy stays visible instead of being silently resolved.
        """
        per_field_overhead = 4 if self.framing is Framing.TLV else 0
        return sum(f.length + per_field_overhead for f in self.fields)
