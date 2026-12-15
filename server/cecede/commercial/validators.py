"""Field-level validators for the UCRF commercial format (brief Section 4).

Pure functions, same contract as the consumer package: raw string values in,
:class:`~cecede.core.severity.Issue` lists out; no exceptions for data
problems, no I/O. ``Issue.field_tag`` carries the field's 2-digit position
in its segment table (commercial fields have positions, not TLV tags).

Scope: only catalogues read directly against the source are enforced —
Legal Constitution (8.2), Business Category (8.3), Business/Industry Type
(8.4), Location Type (8.5), State (8.6), Type of Relationship (8.7),
Credit Type (8.9), Asset Classification/DPD (8.10, via dpd_encoding),
Account Status (8.11), Suit Filed Status (8.12) — plus two catalogue-free
format rules: the DDMMYYYY date rule (brief Section 3) and PAN structure.
Every validator whose catalogue has not been read directly against the
source is an explicit ``NotImplementedError`` stub below: the schema slot
exists, the codes do not — do NOT guess them (brief Section 10).

Severities: the commercial source has no per-field Failure column (unlike
consumer's Section 3 tables). Invalid dates reject the record — Section 3's
envelope rule, "any date field not in valid DDMMYYYY -> reject" — and
invalid catalogue codes are reported at FIELD severity as the conservative
default until the bureau confirms otherwise. Requirement/conditionality
enforcement (Related-Type branching, ID clusters, gates) is Section 5
cluster work and does not live here.
"""

from __future__ import annotations

import re
from datetime import datetime
from typing import Mapping

from cecede.commercial import dpd_encoding
from cecede.commercial import reference_data as rd
from cecede.core.delimited_codec import FieldType, SegmentSpec
from cecede.core.severity import Issue, Severity

FIELD = Severity.FIELD
RECORD = Severity.RECORD


def _issue(
    severity: Severity, segment: str, field_number: int, code_suffix: str, message: str
) -> Issue:
    tag = f"{field_number:02d}"
    return Issue(severity, segment, tag, f"{segment}{tag}_{code_suffix}", message)


# --------------------------------------------------------------------------
# Dates (brief Section 3: any date field not in valid DDMMYYYY -> reject)
# --------------------------------------------------------------------------


def validate_date_format(
    value: str | None, segment: str, field_number: int
) -> list[Issue]:
    """Dates are exactly 8 digits forming a real DDMMYYYY calendar date.

    The length check runs separately and first so an over- or under-length
    value gets a precise length-mismatch message rather than a generic
    not-a-date one — and is never silently truncated to fit.
    """
    if value is None:
        return []
    if len(value) != 8:
        return [
            _issue(
                RECORD, segment, field_number, "DATE_LENGTH",
                f"Date '{value}' is {len(value)} characters long; dates must "
                "be exactly 8 digits in DDMMYYYY form.",
            )
        ]
    if not value.isdigit():
        return [
            _issue(
                RECORD, segment, field_number, "NOT_A_DATE",
                f"Date '{value}' contains non-digit characters; dates must "
                "be 8 digits in DDMMYYYY form.",
            )
        ]
    try:
        datetime.strptime(value, "%d%m%Y")
    except ValueError:
        return [
            _issue(
                RECORD, segment, field_number, "NOT_A_DATE",
                f"'{value}' is not a real calendar date in DDMMYYYY form.",
            )
        ]
    return []


def validate_segment_dates(
    spec: SegmentSpec, values: Mapping[str, str | None]
) -> list[Issue]:
    """Run the date rule over every Date-typed field of one decoded segment."""
    issues: list[Issue] = []
    for number, f in enumerate(spec.fields, start=1):
        if f.field_type is FieldType.DATE:
            issues.extend(
                validate_date_format(values.get(f.name), spec.identifier, number)
            )
    return issues


# --------------------------------------------------------------------------
# PAN format (BS.8, RS.14, GS.13)
# --------------------------------------------------------------------------

# The commercial source describes PAN only as "Permanent Account Number
# issued by Income Tax Authority"; the structural format (5 letters, 4
# digits, 1 letter) is the Income Tax Department's, shared with the consumer
# package. Consumer's extra 4th-letter P/H rule is NOT ported: it is
# specific to personal PANs, and commercial parties include companies,
# firms and trusts whose PANs legitimately carry other holder-type letters.
_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")


def validate_pan(
    value: str | None, segment: str = "BS", field_number: int = 8
) -> list[Issue]:
    """PAN structural format (BS.8; also RS.14 and GS.13 — pass positions)."""
    if value is None or _PAN_RE.match(value):
        return []
    return [
        _issue(
            FIELD, segment, field_number, "PAN_MALFORMED",
            f"'{value}' is not a valid PAN: 5 letters, 4 digits, then 1 letter.",
        )
    ]


# --------------------------------------------------------------------------
# Confirmed catalogues (8.2-8.7, 8.9-8.12 — all read from the source)
# --------------------------------------------------------------------------


def _validate_catalogue(
    value: str | None,
    table: Mapping[str, str],
    what: str,
    segment: str,
    field_number: int,
) -> list[Issue]:
    if value is None or value in table:
        return []
    return [
        _issue(
            FIELD, segment, field_number, "INVALID_CODE",
            f"'{value}' is not a valid {what} code.",
        )
    ]


def validate_legal_constitution(
    value: str | None, segment: str = "BS", field_number: int = 13
) -> list[Issue]:
    """Catalogue 8.2 (BS.13)."""
    return _validate_catalogue(
        value, rd.legal_constitutions(), "Legal Constitution", segment, field_number
    )


def validate_business_category(
    value: str | None, segment: str = "BS", field_number: int = 14
) -> list[Issue]:
    """Catalogue 8.3 (BS.14; also RS.6 and GS.4 — pass their positions)."""
    return _validate_catalogue(
        value, rd.business_categories(), "Business Category", segment, field_number
    )


def validate_industry_type(
    value: str | None, segment: str = "BS", field_number: int = 15
) -> list[Issue]:
    """Catalogue 8.4 (BS.15; also RS.7 and GS.5 — pass their positions)."""
    return _validate_catalogue(
        value, rd.industry_types(), "Business/Industry Type", segment, field_number
    )


def validate_location_type(
    value: str | None, segment: str = "AS", field_number: int = 2
) -> list[Issue]:
    """Catalogue 8.5 (AS.2). '01' Registered Office being mandatory per
    borrower is a segment-level rule, not a field rule."""
    return _validate_catalogue(
        value, rd.location_types(), "Location Type", segment, field_number
    )


def validate_relationship_type(
    value: str | None, segment: str = "RS", field_number: int = 4
) -> list[Issue]:
    """Catalogue 8.7 (RS.4). The Legal Constitution x Relationship validity
    matrix (Annexure D) is a cluster validator, not a field rule."""
    return _validate_catalogue(
        value, rd.relationship_types(), "Type of Relationship", segment, field_number
    )


# --------------------------------------------------------------------------
# TODO stubs — catalogues not yet read directly against the source.
#
# Each raises rather than silently passing so that pipeline wiring cannot
# mistake "not validated" for "valid". Replace the body once the catalogue
# CSV is transcribed and verified (brief Sections 6 and 10).
# --------------------------------------------------------------------------


def _todo(catalogue: str, what: str) -> list[Issue]:
    raise NotImplementedError(
        f"TODO: catalogue {catalogue} ({what}) has not been transcribed and "
        "verified against the source spec — do not guess codes."
    )


def validate_state_ut(
    value: str | None, segment: str = "AS", field_number: int = 9
) -> list[Issue]:
    """Catalogue 8.6 (AS.9; also RS.31 and GS.29 — pass their positions).
    36 India-only codes, numbered differently from consumer's Appendix B."""
    return _validate_catalogue(
        value, rd.states(), "State/Union Territory", segment, field_number
    )


def validate_currency_code(
    value: str | None, segment: str = "CR", field_number: int = 6
) -> list[Issue]:
    """TODO: catalogue 8.8 — script-extract currency_code.csv from
    docs/commercial-ucrf-spec.md (brief Section 6 note)."""
    return _todo("8.8", "Currency Code")


def validate_credit_type(
    value: str | None, segment: str = "CR", field_number: int = 7
) -> list[Issue]:
    """Catalogue 8.9 (CR.7), all 59 codes as printed — including 9015,
    which the source itself marks NOT TO BE USED for loan reporting; that
    usage warning is not a validity rule and is not enforced here."""
    return _validate_catalogue(
        value, rd.credit_types(), "Credit Type", segment, field_number
    )


def validate_asset_classification_dpd(
    value: str | None, segment: str = "CR", field_number: int = 15
) -> list[Issue]:
    """Catalogue 8.10 (CR.15) via dpd_encoding — valid on either arm:
    a named asset class or a 1nnn days-past-due value."""
    if value is None or dpd_encoding.is_valid(value):
        return []
    return [
        _issue(
            FIELD, segment, field_number, "INVALID_CODE",
            f"'{value}' is not a valid Asset Classification/DPD value: "
            "expected a catalogue 8.10 asset class or 1nnn days past due.",
        )
    ]


def validate_account_status(
    value: str | None, segment: str = "CR", field_number: int = 26
) -> list[Issue]:
    """Catalogue 8.11 (CR.26). Statuses 10/11 additionally trigger the
    Annexure B cluster rules — those live in clusters.py, not here."""
    return _validate_catalogue(
        value, rd.account_statuses(), "Account Status", segment, field_number
    )


def validate_suit_filed_status(
    value: str | None, segment: str = "CR", field_number: int = 37
) -> list[Issue]:
    """Catalogue 8.12 (CR.37). Non-'00' values gating CR.38-40 is the
    suit-filed cluster's rule, not a code-validity rule."""
    return _validate_catalogue(
        value, rd.suit_filed_statuses(), "Suit Filed Status", segment, field_number
    )


def validate_transaction_type_code(
    value: str | None, segment: str = "CR", field_number: int = 42
) -> list[Issue]:
    """TODO: catalogue 8.13."""
    return _todo("8.13", "Transaction Type Code")


def validate_security_type(
    value: str | None, segment: str = "SS", field_number: int = 4
) -> list[Issue]:
    """TODO: catalogue 8.14."""
    return _todo("8.14", "Security Type")


def validate_security_classification(
    value: str | None, segment: str = "SS", field_number: int = 5
) -> list[Issue]:
    """TODO: catalogue 8.15."""
    return _todo("8.15", "Security Classification")


def validate_country_code(
    value: str | None, segment: str = "AS", field_number: int = 11
) -> list[Issue]:
    """TODO: catalogue 8.16 — script-extract country_code.csv from
    docs/commercial-ucrf-spec.md (brief Section 6 note)."""
    return _todo("8.16", "Country Code")


def validate_security_coverage(
    value: str | None, segment: str = "CR", field_number: int = 32
) -> list[Issue]:
    """TODO: catalogue 8.17."""
    return _todo("8.17", "Security Coverage")


def validate_guarantee_coverage(
    value: str | None, segment: str = "CR", field_number: int = 33
) -> list[Issue]:
    """TODO: catalogue 8.18."""
    return _todo("8.18", "Guarantee Coverage")


def validate_repayment_frequency(
    value: str | None, segment: str = "CR", field_number: int = 9
) -> list[Issue]:
    """TODO: catalogue 8.19."""
    return _todo("8.19", "Repayment Frequency")


def validate_assessment_agency(
    value: str | None, segment: str = "BS", field_number: int = 24
) -> list[Issue]:
    """TODO: catalogue 8.20."""
    return _todo("8.20", "Assessment Agency/Authority")


def validate_reason_for_dishonour(
    value: str | None, segment: str = "CD", field_number: int = 7
) -> list[Issue]:
    """TODO: catalogue 8.21 — CD itself is deferred; note the brief's flag
    that the source documents only ONE code ('01' Insufficient Funds)
    despite naming two reportable reasons."""
    return _todo("8.21", "Reason for Dishonour")
