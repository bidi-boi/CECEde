"""Coordinated multi-field validators for the commercial format (brief Section 5).

Same contract as validators.py: decoded-segment dicts in, Issue lists out,
no exceptions, no I/O. Each cluster is a single function owning one
coordinated rule, not per-field conditionals scattered across callers.

Built here: the CR wilful-default cluster (field 35 gates 36), the CR
suit-filed cluster (field 37 gates 38-40 together), Annexure B's ARC rules
and Annexure D's Legal Constitution x Relationship matrix — the latter two
driven by rule tables in reference_data/, never hardcoded — and the RS/GS
Entity-vs-Individual requirement branch (field 3 in both segments deciding
which fields are required) and the six-way ID mutual requirements (RS
fields 14-19, GS fields 13-18). With those, Section 5 is fully built.

Severities: as with the field validators, the commercial source states no
failure action for these rules; everything reports at FIELD severity as the
conservative default until a bureau confirms otherwise.
"""

from __future__ import annotations

from typing import Mapping

from cecede.commercial import reference_data as rd
from cecede.commercial.segments import CR_SPEC, GS_SPEC, RS_SPEC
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


# --- RS/GS Entity-vs-Individual requirement branch (Section 5, Sprint 3) ---
#
# RS.3 (Related Type) and GS.3 (Guarantor Type) carry the same four-value
# split, and the Section 4.4/4.6 field tables hang their conditionality on
# it. Each table below is (field, source label, types requiring it) —
# requirements only. The tables' "only when Type ..." presence gates (DIN
# et al.) are NOT enforced: the source's own gating there is flagged as
# unconfirmed (brief 4.4), and presence-with-wrong-type is a different rule
# from required-and-missing.

_TYPE_LABELS = {
    "1": "entity in India",
    "2": "resident individual",
    "3": "entity outside India",
    "4": "NRI individual",
}

_ENTITY = ("1", "3")
_INDIVIDUAL = ("2", "4")
_IN_INDIA = ("1", "2")

_RS_TYPE_REQUIRED = (
    ("business_entity_name", "Business Entity Name", _ENTITY),
    ("business_category", "Business Category", _ENTITY),
    ("business_industry_type", "Business/Industry Type", _ENTITY),
    ("full_name", "Full Name", _INDIVIDUAL),
    ("gender", "Gender", _INDIVIDUAL),
    ("date_of_birth", "Date of Birth", _INDIVIDUAL),
    # RS.14's Type=1 arm. Its other arm ("Type=2 and none of fields 15-19")
    # is the six-way ID cluster's, not a per-type requirement.
    ("pan", "PAN", ("1",)),
    ("state_ut", "State/Union Territory", _IN_INDIA),
    ("pin_code", "Pin Code", _IN_INDIA),
)

# GS's table is smaller by design: its Gender, Date of Birth, State and Pin
# Code rows are all When-Available in the source, not Conditional like RS's.
_GS_TYPE_REQUIRED = (
    ("business_category", "Business Category", _ENTITY),
    ("business_industry_type", "Business/Industry Type", _ENTITY),
    ("guarantor_entity_name", "Guarantor Entity Name", _ENTITY),
    ("full_name", "Full Name", _INDIVIDUAL),
)


def _validate_type_branch(segment, spec, type_label, type_value, rules, values):
    if type_value is None:
        # A missing Required field is general requirement enforcement's
        # finding, not the branch's; without a type there is no branching.
        return []
    if type_value not in _TYPE_LABELS:
        return [
            _issue(
                segment, 3, "INVALID_CODE",
                f"{type_label} must be 1, 2, 3 or 4, not '{type_value}'.",
            )
        ]
    return [
        _issue(
            segment, spec.field_number(field), "REQUIRED_FOR_TYPE",
            f"{label} is required when {type_label} is '{type_value}' "
            f"({_TYPE_LABELS[type_value]}).",
        )
        for field, label, types in rules
        if type_value in types and values.get(field) is None
    ]


def validate_rs_type_branch(rs: Values) -> list[Issue]:
    """RS.3 (Related Type) decides which RS fields are required — the
    Section 4.4 conditions applied as one coordinated check."""
    return _validate_type_branch(
        "RS", RS_SPEC, "Related Type", rs.get("related_type"),
        _RS_TYPE_REQUIRED, rs,
    )


def validate_gs_type_branch(gs: Values) -> list[Issue]:
    """GS.3 (Guarantor Type) decides which GS fields are required — the
    Section 4.6 conditions applied as one coordinated check."""
    return _validate_type_branch(
        "GS", GS_SPEC, "Guarantor Type", gs.get("guarantor_type"),
        _GS_TYPE_REQUIRED, gs,
    )


# --- six-way ID mutual requirement (Section 5, Sprint 3) --------------------
#
# RS fields 14-19 and GS fields 13-18 name the same six ID types under the
# same field names. The Section 4.4 per-field conditions reduce to: for an
# individual related party, ANY one of the six present satisfies every
# condition; only when all six are blank is anything required. (True for
# NRI individuals too — the source obliges only Passport/Driving Licence
# there, but each is excused whenever any other ID is given.) Same lesson
# as Phase 1's consumer PT/ID logic: one coordinated check, one finding,
# not six entangled per-field conditionals — and, following that precedent
# (ID_OR_PHONE_REQUIRED), the finding is segment-scoped with no field tag,
# since blaming one of six equally-acceptable fields would be arbitrary.

_ID_FIELDS = (
    "pan", "voter_id", "passport_number",
    "driving_licence_id", "uid", "ration_card_no",
)
_ID_LABELS = (
    "PAN, Voter ID, Passport Number, Driving Licence ID, UID or "
    "Ration Card No"
)


def _validate_id_cluster(segment: str, type_label: str, type_value, values: Values) -> list[Issue]:
    if type_value not in _INDIVIDUAL:
        # Entity types carry no six-way rule (RS Type=1's PAN duty is the
        # type branch's); missing/invalid types are handled there too.
        return []
    if any(values.get(field) is not None for field in _ID_FIELDS):
        return []
    nri_note = (
        " (for an NRI individual the source names Passport Number or "
        "Driving Licence ID)"
        if type_value == "4" else ""
    )
    return [
        Issue(
            FIELD, segment, None, f"{segment}_ID_REQUIRED",
            f"At least one of {_ID_LABELS} is required when {type_label} "
            f"is '{type_value}' ({_TYPE_LABELS[type_value]}){nri_note}.",
        )
    ]


def validate_rs_id_cluster(rs: Values) -> list[Issue]:
    """RS fields 14-19: at least one of the six ID types is required for an
    individual related party (Related Type 2 or 4)."""
    return _validate_id_cluster("RS", "Related Type", rs.get("related_type"), rs)


def validate_gs_id_cluster(gs: Values) -> list[Issue]:
    """GS fields 13-18: the same six ID types, the same shape as RS's
    cluster, deliberately un-special-cased.

    PROVISIONAL (brief 4.6): the source marks these fields "When Available"
    rather than "Conditional" like RS's — a real distinction that may
    warrant different severity or UX, deferred until this sprint's output
    is reviewed. An unbuilt check is worse than a provisional one.
    """
    return _validate_id_cluster("GS", "Guarantor Type", gs.get("guarantor_type"), gs)
