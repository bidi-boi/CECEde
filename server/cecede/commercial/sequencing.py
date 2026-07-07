"""Segment sequencing (source Table 2) and file-envelope pre-flight checks.

The grammar is an explicit adjacency table checked over the file's decoded
identifier stream — not an assumption baked into read order (brief
Section 2). It naturally enforces the per-borrower required segments: BS can
only be followed by AS, an address block must reach RS, and RS must reach CR,
so a borrower with no address, relationship or credit facility cannot parse
as a legal sequence.

CD appears in the grammar even though its segment schema is deferred
(fields unread): sequencing judges identifiers, not contents, and a file
containing CD segments is sequence-legal — it fails later at decode time
until the CD schema lands.

Envelope violations reject the whole file, so everything here reports at
RECORD severity; sequencing issues carry segment "FILE" (they belong to no
single segment), the TS count check reports against TS itself.
"""

from __future__ import annotations

from typing import Mapping, Sequence

from cecede.core.severity import Issue, Severity

# Source Table 2, verbatim. TS is terminal: nothing may follow it.
ALLOWED_NEXT: dict[str, frozenset[str]] = {
    "HD": frozenset({"BS"}),
    "BS": frozenset({"AS"}),
    "AS": frozenset({"AS", "RS"}),
    "RS": frozenset({"RS", "CR"}),
    "CR": frozenset({"CR", "GS", "SS", "CD", "BS", "TS"}),
    "GS": frozenset({"GS", "SS", "CD", "CR", "BS", "TS"}),
    "SS": frozenset({"SS", "CD", "CR", "BS", "TS"}),
    "CD": frozenset({"CD", "CR", "BS", "TS"}),
    "TS": frozenset(),
}


def _file_issue(code: str, message: str) -> Issue:
    return Issue(Severity.RECORD, "FILE", None, code, message)


def validate_sequence(identifiers: Sequence[str]) -> list[Issue]:
    """Check a file's segment-identifier stream against Table 2.

    Every violation is reported (with 1-based line numbers), but a pair
    involving an unknown identifier is judged only once — as unknown, not
    additionally as a bad transition.
    """
    issues: list[Issue] = []
    if not identifiers:
        return [_file_issue("SEQ_EMPTY_FILE", "The file contains no segments.")]
    if identifiers[0] != "HD":
        issues.append(
            _file_issue(
                "SEQ_MUST_START_WITH_HD",
                f"The first segment must be HD, not {identifiers[0]}.",
            )
        )
    for line, identifier in enumerate(identifiers, start=1):
        if identifier not in ALLOWED_NEXT:
            issues.append(
                _file_issue(
                    "SEQ_UNKNOWN_SEGMENT",
                    f"Line {line}: unknown segment identifier '{identifier}'.",
                )
            )
    for line, (current, following) in enumerate(
        zip(identifiers, identifiers[1:]), start=1
    ):
        if current not in ALLOWED_NEXT or following not in ALLOWED_NEXT:
            continue
        if following not in ALLOWED_NEXT[current]:
            issues.append(
                _file_issue(
                    "SEQ_INVALID_TRANSITION",
                    f"Line {line + 1}: a {following} segment cannot follow "
                    f"{current} (Table 2 allows: "
                    f"{', '.join(sorted(ALLOWED_NEXT[current])) or 'nothing - TS is terminal'}).",
                )
            )
    if identifiers[-1] != "TS":
        issues.append(
            _file_issue(
                "SEQ_MUST_END_WITH_TS",
                f"The file must close with a TS segment, not {identifiers[-1]}.",
            )
        )
    return issues


def _declared_count(
    ts: Mapping[str, "str | None"], field: str, number: int, what: str, actual: int
) -> list[Issue]:
    tag = f"{number:02d}"
    declared = ts.get(field)
    if declared is None or not declared.isdigit():
        return [
            Issue(
                Severity.RECORD, "TS", tag, f"TS{tag}_NOT_A_COUNT",
                f"TS's declared number of {what} must be a whole number, "
                f"not '{declared or ''}'.",
            )
        ]
    if int(declared) != actual:
        return [
            Issue(
                Severity.RECORD, "TS", tag, f"TS{tag}_COUNT_MISMATCH",
                f"TS declares {int(declared)} {what} but the file contains "
                f"{actual}.",
            )
        ]
    return []


def validate_ts_counts(
    decoded: Sequence[tuple[str, Mapping[str, "str | None"]]]
) -> list[Issue]:
    """Pre-flight integrity check (brief Section 3): TS's declared borrower
    and credit-facility counts must equal the file's actual BS/CR counts.

    A file with no TS at all is a sequencing finding, not a count finding —
    this returns [] and leaves it to :func:`validate_sequence`.
    """
    ts_values = [values for identifier, values in decoded if identifier == "TS"]
    if not ts_values:
        return []
    identifiers = [identifier for identifier, _ in decoded]
    ts = ts_values[-1]
    return _declared_count(
        ts, "number_of_borrower_segments", 2, "borrower segments (BS)",
        identifiers.count("BS"),
    ) + _declared_count(
        ts, "number_of_credit_facility_segments", 3,
        "credit facility segments (CR)", identifiers.count("CR"),
    )
