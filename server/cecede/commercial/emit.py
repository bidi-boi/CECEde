"""Commercial emit path: grouped canonical records -> sequenced TUDF bytes.

The grouped model here is the corrected structural nesting from the emit
brief (Borrower -> [Address*, Relationship*, CreditFacility -> [Guarantor*,
Security*, Dishonour*]]), carried as the same plain name -> value dicts the
delimited codec decodes to — no second value representation. Ingestion's job
is correct grouping; this module's job is correct ordering (brief,
"separation of concerns"): the internal keys ingestion groups by are
CECEde-internal and appear nowhere in the output — emitted grouping is pure
sequence/position, exactly as the golden sample proves.

Ordering guarantees, each pinned in tests:

* :func:`flatten` linearizes per Table 2 — HD, then per borrower BS AS* RS*,
  then per facility CR GS* SS* CD*, closing TS;
* TS is not part of the model: emit computes its BS/CR counts from the
  structure itself, so a count mismatch is unrepresentable;
* the flattened identifier stream is self-checked through
  :func:`cecede.commercial.sequencing.validate_sequence` — the one grammar
  authority — so a structure that cannot form a legal file (a borrower with
  no address, relationship or facility) raises :class:`EmitError` carrying
  the sequencing issues instead of emitting an illegal file.

Output is always the codec's canonical form: every schema field in table
order, blank for None, one trailing delimiter, CRLF. Real member files also
truncate trailing blanks — inconsistently, line by line, in the golden
sample — and the decoded dicts (documentedly) do not preserve that
formatting, so emit normalizes rather than reproduces it: re-emitting a
decoded file changes trailing-blank formatting only, never content, and
canonical files round-trip byte-for-byte. Field values are not validated
here (the pipeline's job); the codec's encode-time length/delimiter checks
are the only value gates, so known-bad data such as the sample's 9-char
dates is refused by the ordinary generic encoder, not special-cased.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Mapping, Sequence

from cecede.commercial import sequencing
from cecede.commercial.segments import SEGMENT_SPECS
from cecede.core import delimited_codec as codec
from cecede.core.severity import Issue

Values = Mapping[str, "str | None"]

#: IFF Type ID for the commercial repository in the bureau file-naming
#: convention (source Section 6: "IFF type id 01 signifying Commercial").
COMMERCIAL_IFF_TYPE = "01"


class EmitError(ValueError):
    """The records cannot form a legal submission.

    ``issues`` carries the sequencing findings that prove it, when the
    failure is grammatical.
    """

    def __init__(self, message: str, issues: Sequence[Issue] = ()) -> None:
        super().__init__(message)
        self.issues = tuple(issues)


@dataclass(frozen=True)
class CreditFacility:
    """One CR with its Table 2 sub-segments, in emit order."""

    cr: Values
    guarantors: Sequence[Values] = ()
    securities: Sequence[Values] = ()
    dishonours: Sequence[Values] = ()


@dataclass(frozen=True)
class Borrower:
    """One BS block: addresses, relationships, then credit facilities."""

    bs: Values
    addresses: Sequence[Values] = ()
    relationships: Sequence[Values] = ()
    facilities: Sequence[CreditFacility] = ()


@dataclass(frozen=True)
class CommercialFile:
    """A whole submission. TS is deliberately absent — emit computes it."""

    hd: Values
    borrowers: Sequence[Borrower] = ()


def flatten(file: CommercialFile) -> list[tuple[str, Values]]:
    """Linearize the grouped structure into Table 2 order, TS computed.

    Purely structural — no legality judgment here; :func:`emit_lines` runs
    the sequencing grammar over the result.
    """
    flat: list[tuple[str, Values]] = [("HD", file.hd)]
    for borrower in file.borrowers:
        flat.append(("BS", borrower.bs))
        flat += (("AS", values) for values in borrower.addresses)
        flat += (("RS", values) for values in borrower.relationships)
        for facility in borrower.facilities:
            flat.append(("CR", facility.cr))
            flat += (("GS", values) for values in facility.guarantors)
            flat += (("SS", values) for values in facility.securities)
            flat += (("CD", values) for values in facility.dishonours)
    flat.append(
        (
            "TS",
            {
                "number_of_borrower_segments": str(len(file.borrowers)),
                "number_of_credit_facility_segments": str(
                    sum(len(b.facilities) for b in file.borrowers)
                ),
            },
        )
    )
    return flat


def emit_lines(file: CommercialFile) -> list[str]:
    """Flatten, prove the sequence legal, and encode each segment line.

    Raises :class:`EmitError` (with the sequencing issues) if the structure
    cannot form a Table 2-legal file, or lets the codec's
    :class:`~cecede.core.delimited_codec.DelimitedCodecError` propagate for
    unencodable values — emit never produces a file the grammar rejects.
    """
    flat = flatten(file)
    issues = sequencing.validate_sequence([identifier for identifier, _ in flat])
    if issues:
        raise EmitError(
            "the grouped records cannot form a Table 2-legal file", issues
        )
    return [
        codec.encode_segment(SEGMENT_SPECS[identifier], values)
        for identifier, values in flat
    ]


def emit_file(file: CommercialFile) -> bytes:
    """Emit a whole submission as canonical CRLF-terminated bytes."""
    return codec.encode_file(emit_lines(file))


def group_decoded(
    decoded: Sequence[tuple[str, Values]]
) -> CommercialFile:
    """Rebuild the grouped structure from a decoded, sequence-legal file.

    The inverse of :func:`flatten` for legal sequences: each sub-segment
    attaches to its most recent parent, which is all that positional
    grouping means. An illegal sequence has no well-defined grouping and
    raises :class:`EmitError` with the sequencing issues. The incoming TS
    values are not kept — emit recomputes them; whether they matched the
    file is the pipeline's finding, not a grouping concern.
    """
    identifiers = [identifier for identifier, _ in decoded]
    issues = sequencing.validate_sequence(identifiers)
    if issues:
        raise EmitError(
            "an illegal segment sequence has no well-defined grouping", issues
        )
    # Legality guarantees HD first, TS last, and a live parent for every
    # sub-segment, so blind [-1] attachment below cannot miss.
    borrowers: list[dict] = []
    for identifier, values in decoded[1:-1]:
        if identifier == "BS":
            borrowers.append({"bs": values, "as": [], "rs": [], "cr": []})
        elif identifier == "AS":
            borrowers[-1]["as"].append(values)
        elif identifier == "RS":
            borrowers[-1]["rs"].append(values)
        elif identifier == "CR":
            borrowers[-1]["cr"].append(
                {"cr": values, "gs": [], "ss": [], "cd": []}
            )
        elif identifier == "GS":
            borrowers[-1]["cr"][-1]["gs"].append(values)
        elif identifier == "SS":
            borrowers[-1]["cr"][-1]["ss"].append(values)
        else:  # CD — the only other identifier a legal sequence can carry here
            borrowers[-1]["cr"][-1]["cd"].append(values)
    return CommercialFile(
        hd=decoded[0][1],
        borrowers=tuple(
            Borrower(
                bs=b["bs"],
                addresses=tuple(b["as"]),
                relationships=tuple(b["rs"]),
                facilities=tuple(
                    CreditFacility(
                        cr=f["cr"],
                        guarantors=tuple(f["gs"]),
                        securities=tuple(f["ss"]),
                        dishonours=tuple(f["cd"]),
                    )
                    for f in b["cr"]
                ),
            )
            for b in borrowers
        ),
    )


def emit_filename(member_id: str, creation_date: str, now: datetime) -> str:
    """Bureau naming convention (source Sections 4.3/6), commercial flavor.

    ``<Member ID>-<date of creation & certification DDMMYYYY>-<creation
    time HHMMSS>-<IFF Type ID>``; the extension is ``.txt``, one of the
    accepted forms (``.tap``/``.txt``/encrypted). The date is HD's own
    creation-and-certification date; only the time comes from the clock.
    """
    return f"{member_id}-{creation_date}-{now:%H%M%S}-{COMMERCIAL_IFF_TYPE}.txt"
