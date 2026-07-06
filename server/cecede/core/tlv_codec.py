"""Generic TLV / fixed-positional segment schema and byte codec.

Format-agnostic by design: this module knows about tag+length+value framing,
fixed-segment positional framing and the UCRF padding conventions, but nothing
about "consumer", "PN" or "TL". A concrete format (consumer today, commercial
in Phase 2) supplies :class:`SegmentSpec` tables and gets byte encoding for
free.

Byte conventions (spec Section 4):

* fixed non-numeric fields: left-justified, space-padded;
* fixed numeric/decimal fields: right-justified, zero-padded;
* signed numerics: the +/- sign occupies the rightmost byte (missing sign
  encodes as +);
* variable fields: emitted verbatim, never padded;
* TLV framing: ``[2-byte tag][2-byte length][value]`` per field, the segment
  tag itself being the first framed field; fixed segments are pure
  positional bytes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Mapping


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

    def tag_value(self, instance_index: int = 1) -> str:
        """Value of the segment-tag field for the given 1-based instance."""
        if self.tag_value_literal is not None:
            return self.tag_value_literal
        assert self.tag_value_prefix is not None, f"{self.name} has no tag value"
        return f"{self.tag_value_prefix}{instance_index:02d}"


class TlvCodecError(ValueError):
    """A value cannot be encoded/decoded against its schema."""


_NUMERIC_TYPES = (CharType.NUMERIC, CharType.DECIMAL)


def pad_value(spec: FieldSpec, value: str) -> str:
    """Apply the Section 4 padding conventions for one field."""
    if spec.signed:
        sign = "+"
        digits = value
        if value and value[-1] in "+-":
            sign, digits = value[-1], value[:-1]
        if spec.fixed_length:
            if len(digits) > spec.length - 1:
                raise TlvCodecError(f"{spec.name}: '{value}' exceeds {spec.length} bytes")
            return digits.rjust(spec.length - 1, "0") + sign
        result = digits + sign
    elif spec.fixed_length:
        if len(value) > spec.length:
            raise TlvCodecError(f"{spec.name}: '{value}' exceeds {spec.length} bytes")
        if spec.char_type in _NUMERIC_TYPES:
            return value.rjust(spec.length, "0")
        return value.ljust(spec.length)
    else:
        result = value
    if len(result) > spec.length:
        raise TlvCodecError(f"{spec.name}: '{value}' exceeds {spec.length} bytes")
    return result


def encode_field(spec: FieldSpec, value: str) -> bytes:
    """One TLV-framed field: [2-byte tag][2-byte length][padded value]."""
    if spec.tag is None:
        raise TlvCodecError(f"{spec.name} has no tag; it belongs to a fixed segment")
    padded = pad_value(spec, value)
    return f"{spec.tag}{len(padded):02d}{padded}".encode("ascii")


def encode_tlv_segment(
    spec: SegmentSpec,
    values: Mapping[str, str | None],
    instance_index: int = 1,
) -> bytes:
    """One TLV segment: the segment tag plus every non-None field, in table order."""
    if spec.framing is not Framing.TLV:
        raise TlvCodecError(f"{spec.name} is a fixed segment; use encode_fixed_segment")
    out = encode_field(spec.fields[0], spec.tag_value(instance_index))
    for f in spec.fields[1:]:
        value = values.get(f.name)
        if value is not None:
            out += encode_field(f, value)
    return out


def encode_fixed_segment(spec: SegmentSpec, values: Mapping[str, str | None]) -> bytes:
    """A fixed positional segment: padded values only, no tags or lengths.

    Missing values fill with the type's padding (zeros for numeric fields,
    spaces otherwise); reserved fields with special fill (e.g. the header's
    zero-filled Future Use, which is P-typed) must be passed explicitly.
    """
    if spec.framing is not Framing.FIXED:
        raise TlvCodecError(f"{spec.name} is a TLV segment; use encode_tlv_segment")
    out = ""
    for f in spec.fields:
        out += pad_value(f, values.get(f.name) or "")
    return out.encode("ascii")


def decode_tlv_segment(spec: SegmentSpec, data: bytes) -> dict[str, str]:
    """Parse one TLV segment back into a name->value dict (values unpadded
    as-stored; fixed-width padding is not stripped)."""
    by_tag = {f.tag: f for f in spec.fields}
    text = data.decode("ascii")
    pos = 0
    values: dict[str, str] = {}
    while pos < len(text):
        if pos + 4 > len(text):
            raise TlvCodecError(f"{spec.name}: truncated frame at byte {pos}")
        tag, length_str = text[pos:pos + 2], text[pos + 2:pos + 4]
        if tag not in by_tag or not length_str.isdigit():
            raise TlvCodecError(f"{spec.name}: unknown tag '{tag}' at byte {pos}")
        length = int(length_str)
        if pos + 4 + length > len(text):
            raise TlvCodecError(f"{spec.name}: value for tag '{tag}' runs past the end")
        values[by_tag[tag].name] = text[pos + 4:pos + 4 + length]
        pos += 4 + length
    return values
