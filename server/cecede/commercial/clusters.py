"""Coordinated multi-field validators for the commercial format (brief Section 5).

Same contract as validators.py: decoded-segment dicts in, Issue lists out,
no exceptions, no I/O. Each cluster is a single function owning one
coordinated rule, not per-field conditionals scattered across callers.

Built here: the CR wilful-default cluster (field 35 gates 36), the CR
suit-filed cluster (field 37 gates 38-40 together), Annexure B's ARC rules
and Annexure D's Legal Constitution x Relationship matrix — the latter two
driven by rule tables in reference_data/, never hardcoded. Still deferred
from Section 5: the RS/GS Entity-vs-Individual branch and RS's six-way ID
mutual requirement.

Severities: as with the field validators, the commercial source states no
failure action for these rules; everything reports at FIELD severity as the
conservative default until a bureau confirms otherwise.
"""

from __future__ import annotations

from typing import Mapping

from cecede.commercial import reference_data as rd
from cecede.commercial.segments import CR_SPEC, RS_SPEC
from cecede.core.severity import Issue, Severity

FIELD = Severity.FIELD

Values = Mapping[str, "str | None"]


def _issue(segment: str, field_number: int, code_suffix: str, message: str) -> Issue:
    tag = f"{field_number:02d}"
    return Issue(FIELD, segment, tag, f"{segment}{tag}_{code_suffix}", message)


def _as_int(value: str | None) -> int | None:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def validate_wilful_default_cluster(cr: Values) -> list[Issue]:
    """CR.35 gates CR.36: a wilful-default flag of '1' requires the date it
    was classified. The field table states the flag's domain as 0/1."""
    issues: list[Issue] = []
    status = cr.get("wilful_default_status")
    if status is not None and status not in ("0", "1"):
        issues.append(
            _issue(
                "CR", 35, "INVALID_CODE",
                f"Wilful Default Status must be 0 or 1, not '{status}'.",
            )
        )
    if status == "1" and cr.get("wilful_default_date") is None:
        issues.append(
            _issue(
                "CR", 36, "REQUIRED_WITH_WILFUL_DEFAULT",
                "Date Classified as Wilful Default is required when Wilful "
                "Default Status is 1.",
            )
        )
    return issues


_SUIT_GATED_FIELDS = (
    (38, "suit_reference_number", "Suit Reference Number"),
    (39, "suit_amount", "Suit Amount"),
    (40, "date_of_suit", "Date of Suit"),
)


def validate_suit_filed_cluster(cr: Values) -> list[Issue]:
    """CR.37 gates CR.38-40 together: any suit-filed status other than '00'
    requires the reference number, amount and date as a unit."""
    status = cr.get("suit_filed_status")
    if status is None or status == "00":
        return []
    return [
        _issue(
            "CR", number, "REQUIRED_WITH_SUIT",
            f"{label} is required when Suit Filed Status is '{status}'.",
        )
        for number, field, label in _SUIT_GATED_FIELDS
        if cr.get(field) is None
    ]


def validate_annexure_b(cr: Values) -> list[Issue]:
    """Annexure B ARC rules, applied from the reference_data rule table.

    Numeric checks skip blank or unparseable values: missingness of a
    Required amount and malformed numbers are owned by other rules, and
    double-reporting would obscure the actual ARC violation. ``not_blank``
    checks are the exception — blankness IS their violation.
    """
    status = cr.get("account_status")
    issues: list[Issue] = []
    for rule in rd.annexure_b_rules():
        if rule.account_status != status:
            continue
        value = cr.get(rule.field)
        number = CR_SPEC.field_number(rule.field)
        if rule.check == "not_blank":
            if value is None:
                issues.append(
                    _issue(
                        "CR", number, "ANNEXURE_B",
                        f"Annexure B: with Account Status {status}, "
                        f"{rule.source_label} cannot be blank.",
                    )
                )
        elif rule.check == "eq_code":
            if value is not None and value != rule.value:
                issues.append(
                    _issue(
                        "CR", number, "ANNEXURE_B",
                        f"Annexure B: with Account Status {status}, "
                        f"{rule.source_label} must be '{rule.value}', not '{value}'.",
                    )
                )
        elif rule.check in ("eq_number", "gt_number"):
            parsed = _as_int(value)
            if parsed is None:
                continue
            bound = int(rule.value or "0")
            if rule.check == "eq_number" and parsed != bound:
                issues.append(
                    _issue(
                        "CR", number, "ANNEXURE_B",
                        f"Annexure B: with Account Status {status}, "
                        f"{rule.source_label} must be {bound}, not {value}.",
                    )
                )
            elif rule.check == "gt_number" and parsed <= bound:
                issues.append(
                    _issue(
                        "CR", number, "ANNEXURE_B",
                        f"Annexure B: with Account Status {status}, "
                        f"{rule.source_label} must be greater than {bound}, "
                        f"not {value}.",
                    )
                )
        else:  # pragma: no cover - a new check kind must be wired explicitly
            raise ValueError(f"unknown Annexure B check '{rule.check}'")
    return issues


def validate_annexure_d(
    legal_constitution: str | None, relationship: str | None
) -> list[Issue]:
    """Annexure D: is this Relationship code valid for the borrower's Legal
    Constitution? Cross-segment: the constitution comes from the borrower's
    BS, the relationship from one of its RS sub-segments.

    Codes invalid on their own (unknown constitution or relationship) are
    the field validators' finding, not a matrix violation — skipped here.
    """
    if legal_constitution is None or relationship is None:
        return []
    allowed = rd.annexure_d_matrix().get(legal_constitution)
    if allowed is None or relationship not in rd.relationship_types():
        return []
    if relationship in allowed:
        return []
    lc_name = rd.legal_constitutions()[legal_constitution]
    rel_name = rd.relationship_types()[relationship]
    return [
        _issue(
            "RS", RS_SPEC.field_number("relationship"), "INVALID_FOR_LEGAL_CONSTITUTION",
            f"Annexure D: relationship '{relationship}' ({rel_name}) is not "
            f"valid for a borrower whose Legal Constitution is "
            f"'{legal_constitution}' ({lc_name}).",
        )
    ]
