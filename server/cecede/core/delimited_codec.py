"""Generic pipe-delimited segment schema and codec.

Sibling to :mod:`cecede.core.tlv_codec`, not a reuse of it (Phase 2 brief,
Section 1): commercial UCRF submissions are pipe-delimited positional lines,
which shares nothing with TLV/fixed framing beyond the word "segment". This
module knows about delimiters, terminators and positional field tables, but
nothing about "commercial", "HD" or "CR" — a concrete format supplies
:class:`SegmentSpec` tables.

Framing conventions, confirmed against the real commercial sample fixture:

* fields are separated by ``|``, with one trailing ``|`` after the last
  emitted field;
* a blank field is zero characters between delimiters and decodes as None;
* trailing blank fields may be omitted outright — a line may carry fewer
  fields than its schema, and the missing tail decodes as None;
* every segment line is terminated by CRLF; a missing or non-CRLF terminator
  is an error (file-envelope rejection rule, brief Section 3);
* values travel verbatim — no padding. Max lengths are enforced on encode
  only, never on decode: real member files contain over-length values (the
  sample's 9-character dates) and those must reach the validators intact,
  not die or get truncated in the parser.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable, Mapping

DELIMITER = "|"
SEGMENT_TERMINATOR = "\r\n"


class FieldType(Enum):
    """The commercial spec's Type column."""

    TEXT = "Text"
    NUMERIC = "Numeric"
    DATE = "Date"       # DDMMYYYY text on the wire


class Requirement(Enum):
    """The commercial spec's Option column: when a field must be present."""

    REQUIRED = "Required"
    CONDITIONAL = "Conditional"          # the condition lives in the rule/cluster
    WHEN_AVAILABLE = "WhenAvailable"
    SEE_DESCRIPTION = "SeeDescription"   # e.g. DUNS fields: 999999999 if unassigned


@dataclass(frozen=True)
class FieldSpec:
    """One field of a segment, as transcribed from the spec's field table."""

    name: str                  # python-side identifier
    field_type: FieldType
    length: int                # max characters in the delimited encoding
    requirement: Requirement = Requirement.WHEN_AVAILABLE


@dataclass(frozen=True)
class SegmentSpec:
    """One segment type: its identifier and positional field table.

    ``fields`` includes field 1 (the segment identifier itself), so a field's
    1-based spec-table number is its tuple index + 1.
    """

    identifier: str            # value of field 1: "HD", "BS", ...
    fields: tuple[FieldSpec, ...]

    def field_number(self, name: str) -> int:
        """1-based field number as printed in the spec's field table."""
        for i, f in enumerate(self.fields):
            if f.name == name:
                return i + 1
        raise KeyError(f"{self.identifier} has no field named '{name}'")


class DelimitedCodecError(ValueError):
    """A line cannot be encoded/decoded against its schema."""


def split_segment_lines(data: bytes | str) -> list[str]:
    """Split a submission into segment lines, enforcing CRLF termination.

    Every segment — including the last — must end with CRLF; LF-only files,
    stray bare CR/LF bytes and empty segment lines are all errors.
    """
    text = data.decode("ascii") if isinstance(data, bytes) else data
    if not text.endswith(SEGMENT_TERMINATOR):
        raise DelimitedCodecError(
            "file does not end with the \\r\\n segment terminator"
        )
    lines = text[: -len(SEGMENT_TERMINATOR)].split(SEGMENT_TERMINATOR)
    for i, line in enumerate(lines):
        if not line:
            raise DelimitedCodecError(f"empty segment line at line {i + 1}")
        if "\r" in line or "\n" in line:
            raise DelimitedCodecError(
                f"stray CR/LF inside line {i + 1}; segment terminator must be \\r\\n"
            )
    return lines


def decode_segment(spec: SegmentSpec, line: str) -> dict[str, str | None]:
    """Parse one segment line into a name -> value dict, positionally.

    Blank and omitted-trailing fields decode as None. Values are NOT length-
    checked — over-length data is the validators' concern, not the parser's.
    """
    tokens = line.split(DELIMITER)
    if tokens and tokens[-1] == "":
        # The trailing delimiter after the last emitted field. A genuinely
        # blank final field is indistinguishable and decodes identically
        # (None), so dropping exactly one empty tail token is lossless.
        tokens.pop()
    if not tokens or tokens[0] != spec.identifier:
        got = tokens[0] if tokens else ""
        raise DelimitedCodecError(
            f"expected a '{spec.identifier}' segment, got '{got}'"
        )
    if len(tokens) > len(spec.fields):
        raise DelimitedCodecError(
            f"{spec.identifier}: line carries {len(tokens)} fields but the "
            f"schema defines only {len(spec.fields)} fields"
        )
    return {
        f.name: (tokens[i] if i < len(tokens) and tokens[i] != "" else None)
        for i, f in enumerate(spec.fields)
    }


def encode_segment(spec: SegmentSpec, values: Mapping[str, str | None]) -> str:
    """Emit one canonical segment line: every schema field in table order
    (blank for None), one trailing delimiter, no terminator.

    The segment identifier comes from the spec; ``values`` holds the rest.
    """
    known = {f.name for f in spec.fields}
    unknown = set(values) - known
    if unknown:
        raise DelimitedCodecError(
            f"{spec.identifier}: unknown field(s) {sorted(unknown)}"
        )
    out: list[str] = []
    for i, f in enumerate(spec.fields):
        value = spec.identifier if i == 0 else (values.get(f.name) or "")
        if DELIMITER in value:
            raise DelimitedCodecError(
                f"{spec.identifier}.{f.name}: value '{value}' contains the field delimiter"
            )
        if "\r" in value or "\n" in value:
            raise DelimitedCodecError(
                f"{spec.identifier}.{f.name}: value contains a CR/LF terminator byte"
            )
        if len(value) > f.length:
            raise DelimitedCodecError(
                f"{spec.identifier}.{f.name}: '{value}' exceeds {f.length} characters"
            )
        out.append(value)
    return DELIMITER.join(out) + DELIMITER


def decode_file(
    data: bytes | str, specs: Mapping[str, SegmentSpec]
) -> list[tuple[str, dict[str, str | None]]]:
    """Decode a whole submission into (identifier, values) pairs in file order.

    Purely structural: segment *sequencing* rules (Table 2) belong to the
    format's state machine, not the codec.
    """
    decoded: list[tuple[str, dict[str, str | None]]] = []
    for i, line in enumerate(split_segment_lines(data)):
        identifier = line.split(DELIMITER, 1)[0]
        spec = specs.get(identifier)
        if spec is None:
            raise DelimitedCodecError(
                f"line {i + 1}: unknown segment identifier '{identifier}'"
            )
        decoded.append((identifier, decode_segment(spec, line)))
    return decoded


def encode_file(lines: Iterable[str]) -> bytes:
    """Join encoded segment lines into submission bytes, CRLF after each."""
    return "".join(line + SEGMENT_TERMINATOR for line in lines).encode("ascii")
