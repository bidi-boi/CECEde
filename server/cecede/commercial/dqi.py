"""Commercial DQI scorer — RBI Master Directions (2025, upd. July 2026) Annex VI.

Unlike the consumer scorer (CECEde's own heuristic), this rubric is the
regulator's: five categories totalling 100, scored per borrower block and
averaged per file. Every weight below is hardcoded from
``docs/CECEDE_COMMERCIAL_DQI_BRIEF.md`` — the Relationship reallocation in
particular is NOT derivable from any scaling formula (five attributes +1,
one +5, one untouched) and must never be turned into one.

Two independent conditionals, combinable (brief "Combined-conditions"):

* Guarantor-not-reported — any credit facility of THIS borrower without a
  GS sub-segment zeroes the Guarantor category and moves Relationship to
  its 30-point column. Scope pinned per-borrower by sign-off (2026-07-20);
  the source sentence gives no scoping keyword, see the brief §4.
* Wilful-Defaulter exemption — a Base-layer reporting NBFC is categorically
  outside the Wilful Defaulter instructions (RBI-NBFC-Wilful-Large-
  Defaulters §2(1)), which self-cancels inside Credit Facility (+3 Asset
  Classification/DPD, −3 Wilful Default). Per-member config, not per-record.

Aggregation across repeated segments (multiple AS/RS/CR/GS per borrower) is
proportional — attribute score = weight x pass-fraction over instances —
pinned by sign-off (2026-07-20); Annex VI itself is silent on aggregation.

Attribute criteria whose reference data has no primary source in ``docs/``
are scored on their checkable part only, each pinned below where defined:
pin-code/state applicability, the CIC junk-value list, the India city
gazetteer, MCA/NSDL identifier formats, and the BSR Class of Activity
handbook. None of these were filled in from memory.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable, Mapping, Sequence

from cecede.commercial import dpd_encoding
from cecede.commercial import reference_data as rd
from cecede.commercial import validators
from cecede.core.dqi import BatchQuality, DQIScorer

Values = Mapping[str, "str | None"]

# --- weights, hardcoded from the brief -------------------------------------

BASE_WEIGHTS = {
    "Address": 15, "Borrower": 20, "Relationship": 20,
    "Guarantor": 10, "Credit Facility": 35,
}
REALLOCATED_WEIGHTS = {
    "Address": 15, "Borrower": 20, "Relationship": 30,
    "Guarantor": 0, "Credit Facility": 35,
}
# Pin this — do not let the reallocation logic drift from these two totals.
assert BASE_WEIGHTS["Relationship"] + BASE_WEIGHTS["Guarantor"] == 30
assert REALLOCATED_WEIGHTS["Relationship"] + REALLOCATED_WEIGHTS["Guarantor"] == 30
assert sum(BASE_WEIGHTS.values()) == 100
assert sum(REALLOCATED_WEIGHTS.values()) == 100

ADDRESS_WEIGHTS = {"address": 3, "city": 3, "pin_code": 3, "state": 3, "telephone": 3}
assert sum(ADDRESS_WEIGHTS.values()) == BASE_WEIGHTS["Address"]

BORROWER_WEIGHTS = {
    "business_category": 2, "identifier": 10, "class_of_activity": 2,
    "industry_type": 2, "legal_constitution": 4,
}
assert sum(BORROWER_WEIGHTS.values()) == BASE_WEIGHTS["Borrower"]

# Pin the exact distribution — this is not derivable from a generic scaling
# rule (five attributes +1, relationship_related_type +5, the ID row
# untouched at 5 in both branches).
RELATIONSHIP_WEIGHTS = {
    "guarantor_reported": {
        "address": 2, "city": 2, "pan_cin_passport_din": 5, "pin_code": 2,
        "state": 2, "relationship_related_type": 5, "telephone": 2,
    },
    "guarantor_not_reported": {
        "address": 3, "city": 3, "pan_cin_passport_din": 5, "pin_code": 3,
        "state": 3, "relationship_related_type": 10, "telephone": 3,
    },
}
assert sum(RELATIONSHIP_WEIGHTS["guarantor_reported"].values()) == 20
assert sum(RELATIONSHIP_WEIGHTS["guarantor_not_reported"].values()) == 30
assert (
    RELATIONSHIP_WEIGHTS["guarantor_reported"]["pan_cin_passport_din"]
    == RELATIONSHIP_WEIGHTS["guarantor_not_reported"]["pan_cin_passport_din"]
    == 5
)

GUARANTOR_WEIGHTS = {
    "address": 3, "city": 2, "pan_cin_passport_din": 3, "pin_state": 2,
}
assert sum(GUARANTOR_WEIGHTS.values()) == BASE_WEIGHTS["Guarantor"]

CREDIT_FACILITY_WEIGHTS = {
    "wilful_defaulter_applicable": {
        "credit_type": 8, "asset_classification_dpd": 8, "sanction_date": 3,
        "suit_filed": 3, "wilful_default": 3, "account_status": 10,
    },
    # Self-cancelling redistribution: +3 Asset Classification/DPD, -3
    # Wilful Default; everything else untouched (brief Section 5).
    "wilful_defaulter_exempt": {
        "credit_type": 8, "asset_classification_dpd": 11, "sanction_date": 3,
        "suit_filed": 3, "wilful_default": 0, "account_status": 10,
    },
}
assert sum(CREDIT_FACILITY_WEIGHTS["wilful_defaulter_applicable"].values()) == 35
assert sum(CREDIT_FACILITY_WEIGHTS["wilful_defaulter_exempt"].values()) == 35

# Both conditionals active at once — must still total 100 (brief
# "Combined-conditions check").
assert (
    BASE_WEIGHTS["Address"] + BASE_WEIGHTS["Borrower"]
    + sum(RELATIONSHIP_WEIGHTS["guarantor_not_reported"].values())
    + REALLOCATED_WEIGHTS["Guarantor"]
    + sum(CREDIT_FACILITY_WEIGHTS["wilful_defaulter_exempt"].values())
) == 100

# --- pinned judgment calls (each flips with a case citation, never silently) -

# Brief §1 footnote scope: the City validation rule applies to City wherever
# it appears in Annex VI — Address, Relationship and Guarantor.
CITY_FOOTNOTE_APPLIES_TO_ALL_OCCURRENCES = True

# Brief §4 open item 1, signed off 2026-07-20: the GS-zeroing trigger is
# scoped per borrower — any CR of this borrower lacking a GS zeroes this
# borrower's Guarantor category only. (Candidates were file / borrower /
# credit-facility; the source sentence has no scoping keyword.)
GUARANTOR_TRIGGER_SCOPE = "borrower"

# Brief §4 open item 3: Guarantor's "Pin Code + STATE Code" is one combined
# 2-point attribute, binary on the conjunction — no partial credit.
GUARANTOR_PIN_STATE_IS_BINARY_CONJUNCTION = True

# UCRF source RBI note (Phase 2 brief §4.4), signed off 2026-07-20: for a
# borrower whose every facility is Credit Type 9026 (Factoring without
# Recourse - Buyer) and who reports no RS, the Relationship category is
# excluded from DQI weighting and the remaining categories renormalize.
CREDIT_TYPE_RS_NOT_MANDATORY = "9026"

# Annex VI's junk examples, verbatim; the CIC-maintained cross-CIC junk list
# is not public, so this pinned set (plus the special-characters-only rule)
# is the whole check until a CIC list is available.
JUNK_VALUES = frozenset({"SAME AS ABOVE", "NULL", "#NA", "ZZZZZ", "NONE", "ABCDE"})


def _is_junk(value: str) -> bool:
    stripped = value.strip()
    if not stripped:
        return False
    return (
        stripped.upper() in JUNK_VALUES
        or not any(ch.isalnum() for ch in stripped)  # special-characters-only
    )


# --- borrower blocks --------------------------------------------------------


@dataclass(frozen=True)
class CreditFacility:
    """One CR segment with its GS sub-segments (SS/CD carry no DQI weight)."""

    values: Values
    guarantors: tuple[Values, ...] = ()


@dataclass(frozen=True)
class BorrowerBlock:
    """One borrower's segments — the unit `score_record` scores 0-100."""

    borrower: Values                                # BS
    addresses: tuple[Values, ...] = ()              # AS
    relationships: tuple[Values, ...] = ()          # RS
    facilities: tuple[CreditFacility, ...] = ()     # CR (+GS)
    reporting_cycle_date: "str | None" = None       # HD.5, for CR.4's cross-check


def group_borrower_blocks(
    decoded: Iterable[tuple[str, Values]]
) -> list[BorrowerBlock]:
    """Group a decoded segment stream into borrower blocks along Table 2's
    hierarchy. Trusts, not re-checks, sequencing: stray segments before the
    first BS (or GS before any CR) are dropped, because a file that has them
    was already rejected by the envelope pre-flight."""
    blocks: list[BorrowerBlock] = []
    reporting_date: str | None = None
    bs: Values | None = None
    addresses: list[Values] = []
    relationships: list[Values] = []
    facilities: list[CreditFacility] = []
    gs_buffer: list[Values] = []
    cr: Values | None = None

    def close_facility() -> None:
        nonlocal cr
        if cr is not None:
            facilities.append(CreditFacility(cr, tuple(gs_buffer)))
        cr = None
        gs_buffer.clear()

    def close_borrower() -> None:
        nonlocal bs
        close_facility()
        if bs is not None:
            blocks.append(
                BorrowerBlock(
                    borrower=bs,
                    addresses=tuple(addresses),
                    relationships=tuple(relationships),
                    facilities=tuple(facilities),
                    reporting_cycle_date=reporting_date,
                )
            )
        bs = None
        addresses.clear()
        relationships.clear()
        facilities.clear()

    for identifier, values in decoded:
        if identifier == "HD":
            reporting_date = values.get("reporting_cycle_date")
        elif identifier == "BS":
            close_borrower()
            bs = values
        elif identifier == "AS" and bs is not None:
            addresses.append(values)
        elif identifier == "RS" and bs is not None:
            relationships.append(values)
        elif identifier == "CR" and bs is not None:
            close_facility()
            cr = values
        elif identifier == "GS" and cr is not None:
            gs_buffer.append(values)
    close_borrower()
    return blocks


# --- attribute predicates ---------------------------------------------------
#
# One function per Annex VI measurement criterion, bool out, no partial
# credit inside an attribute. AS, RS and GS share field names for their
# address blocks, so the same predicate serves all three categories.

_ADDRESS_LINES = ("address_line1", "address_line2", "address_line3")


def _address_ok(values: Values) -> bool:
    """Min length 5 across the address lines; no line junk."""
    lines = [values.get(f) for f in _ADDRESS_LINES]
    text = "".join(line.strip() for line in lines if line)
    if len(text) < 5:
        return False
    return not any(line and _is_junk(line) for line in lines)


def _city_ok(values: Values) -> bool:
    """Footnote criteria (i)+(ii): length 3-40, not junk. The 'of India'
    gazetteer check has no primary source in docs/ — not invented."""
    city = values.get("city_town")
    return city is not None and 3 <= len(city.strip()) <= 40 and not _is_junk(city)


def _pin_code_ok(values: Values) -> bool:
    """6-digit format. 'Applicable for the State' needs a pin-to-state map
    no source in docs/ provides — format-only until one exists."""
    pin = values.get("pin_code")
    return pin is not None and len(pin) == 6 and pin.isdigit()


def _state_ok(values: Values) -> bool:
    state = values.get("state_ut")
    return state is not None and state in rd.states()


def _telephone_ok(values: Values) -> bool:
    """'Valid phone with STD Code or Mobile Number': a mobile, or a landline
    together with its STD area code. Presence-based — no digit format is
    stated in the annex and none was invented."""
    if values.get("mobile_numbers"):
        return True
    return bool(values.get("telephone_numbers")) and bool(
        values.get("telephone_area_code")
    )


def _id_gate_ok(values: Values, fields: Sequence[str]) -> bool:
    """The 'at least 1 valid identifier' gates (Borrower's 10-point row,
    RS/GS's PAN/CIN/Passport/DIN rows): binary pass-fail, pinned per brief
    §2. PAN gets its structural check; the other identifier types'
    MCA/NSDL-approved formats are not in docs/, so they count on presence.
    """
    for f in fields:
        value = values.get(f)
        if value is None:
            continue
        if f == "pan":
            if not validators.validate_pan(value):
                return True
        elif value.strip():
            return True
    return False


def _date_valid(value: "str | None") -> "datetime | None":
    if value is None or len(value) != 8 or not value.isdigit():
        return None
    try:
        return datetime.strptime(value, "%d%m%Y")
    except ValueError:
        return None


# Address category (Annex VI §1) — over the borrower's AS segments.
_ADDRESS_CHECKS = {
    "address": _address_ok,
    "city": _city_ok,
    "pin_code": _pin_code_ok,
    "state": _state_ok,
    "telephone": _telephone_ok,
}
assert set(_ADDRESS_CHECKS) == set(ADDRESS_WEIGHTS)
assert CITY_FOOTNOTE_APPLIES_TO_ALL_OCCURRENCES  # same _city_ok everywhere


def _borrower_checks(bs: Values) -> dict[str, bool]:
    """Borrower category (Annex VI §2) — single BS, no aggregation."""
    bc = bs.get("business_category")
    it = bs.get("business_industry_type")
    lc = bs.get("legal_constitution")
    return {
        "business_category": bc is not None and bc in rd.business_categories() and bc != "07",
        "identifier": _id_gate_ok(bs, ("pan", "cin", "tin", "service_tax_number")),
        # 'Per RBI handbook of BSR' — the handbook is not in docs/; presence
        # of the mandatory first slot is the checkable part.
        "class_of_activity": bool(bs.get("class_of_activity_1")),
        "industry_type": it is not None and it in rd.industry_types() and it != "11",
        "legal_constitution": lc is not None and lc in rd.legal_constitutions(),
    }


def _relationship_checks(rs: Values, legal_constitution: "str | None") -> dict[str, bool]:
    """Relationship category (Annex VI §3) — one RS instance."""
    rel = rs.get("relationship")
    rel_ok = rel is not None and rel in rd.relationship_types() and rel != "60"
    if rel_ok and legal_constitution in rd.annexure_d_matrix():
        # Consistency with the borrower's Legal Constitution is only
        # checkable when the constitution itself is a known matrix key;
        # an invalid constitution is the Borrower category's failure.
        rel_ok = rel in rd.annexure_d_matrix()[legal_constitution]
    return {
        "address": _address_ok(rs),
        "city": _city_ok(rs),
        "pan_cin_passport_din": _id_gate_ok(rs, ("pan", "cin", "passport_number", "din")),
        "pin_code": _pin_code_ok(rs),
        "state": _state_ok(rs),
        "relationship_related_type": rel_ok,
        "telephone": _telephone_ok(rs),
    }


def _guarantor_checks(gs: Values) -> dict[str, bool]:
    """Guarantor category (Annex VI §4) — one GS instance. Pin Code + STATE
    Code is one 2-point attribute, binary on the conjunction (pinned)."""
    return {
        "address": _address_ok(gs),
        "city": _city_ok(gs),
        "pan_cin_passport_din": _id_gate_ok(gs, ("pan", "cin", "passport_number", "din")),
        "pin_state": _pin_code_ok(gs) and _state_ok(gs),
    }


def _facility_checks(cr: Values, reporting_date: "str | None") -> dict[str, bool]:
    """Credit Facility category (Annex VI §5) — one CR instance."""
    ct = cr.get("credit_type")
    status = cr.get("account_status")
    suit = cr.get("suit_filed_status")
    sanction = _date_valid(cr.get("sanction_date"))
    reporting = _date_valid(reporting_date)
    # 'Valid DDMMYYYY + cross-validation with Reporting Date': pinned as
    # sanction-not-after-reporting; without a parseable reporting date the
    # format check is the whole criterion.
    sanction_ok = sanction is not None and (reporting is None or sanction <= reporting)
    return {
        "credit_type": ct is not None and ct in rd.credit_types() and ct != "9999",
        "asset_classification_dpd": dpd_encoding.is_valid(cr.get("asset_classification_dpd")),
        "sanction_date": sanction_ok,
        "suit_filed": suit is not None and suit in rd.suit_filed_statuses(),
        "wilful_default": cr.get("wilful_default_status") in ("0", "1"),
        "account_status": status is not None and status in rd.account_statuses(),
    }


def _proportional(
    weights: Mapping[str, int], instance_checks: Sequence[Mapping[str, bool]]
) -> float:
    """Aggregation pinned by sign-off: weight x pass-fraction per attribute.
    Zero instances earn zero — absence is not quality."""
    if not instance_checks:
        return 0.0
    return sum(
        weight * sum(checks[attr] for checks in instance_checks) / len(instance_checks)
        for attr, weight in weights.items()
    )


# --- the scorer -------------------------------------------------------------


class CommercialDQIScorer(DQIScorer):
    """Annex VI scorer, configured once per reporting member.

    ``member_layer`` is the reporting NBFC's regulatory layer; Base-layer
    members are categorically exempt from the Wilful Defaulter instructions
    (brief §5, RESOLVED item) — plausibly the default for CECEde's actual
    customers, not an edge case.
    """

    def __init__(self, member_layer: str) -> None:
        assert member_layer in {"Base", "Middle", "Upper", "Top"}
        self.member_layer = member_layer
        self.wilful_defaulter_exempt = member_layer == "Base"

    def score_record(self, validated: BorrowerBlock) -> int:
        block = validated
        assert GUARANTOR_TRIGGER_SCOPE == "borrower"
        guarantor_not_reported = any(
            not facility.guarantors for facility in block.facilities
        )
        weights = REALLOCATED_WEIGHTS if guarantor_not_reported else BASE_WEIGHTS
        relationship_branch = (
            "guarantor_not_reported" if guarantor_not_reported else "guarantor_reported"
        )
        facility_branch = (
            "wilful_defaulter_exempt"
            if self.wilful_defaulter_exempt
            else "wilful_defaulter_applicable"
        )

        earned: dict[str, float] = {
            "Address": _proportional(
                ADDRESS_WEIGHTS,
                [{a: check(addr) for a, check in _ADDRESS_CHECKS.items()}
                 for addr in block.addresses],
            ),
            "Borrower": _proportional(BORROWER_WEIGHTS, [_borrower_checks(block.borrower)]),
            "Relationship": _proportional(
                RELATIONSHIP_WEIGHTS[relationship_branch],
                [_relationship_checks(rs, block.borrower.get("legal_constitution"))
                 for rs in block.relationships],
            ),
            "Guarantor": 0.0 if guarantor_not_reported else _proportional(
                GUARANTOR_WEIGHTS,
                [_guarantor_checks(gs)
                 for facility in block.facilities
                 for gs in facility.guarantors],
            ),
            "Credit Facility": _proportional(
                CREDIT_FACILITY_WEIGHTS[facility_branch],
                [_facility_checks(facility.values, block.reporting_cycle_date)
                 for facility in block.facilities],
            ),
        }
        category_weights = dict(weights)
        # RS-not-mandatory exception (pinned above): all-9026 borrowers with
        # no RS drop the Relationship category and renormalize the rest.
        if not block.relationships and block.facilities and all(
            facility.values.get("credit_type") == CREDIT_TYPE_RS_NOT_MANDATORY
            for facility in block.facilities
        ):
            del earned["Relationship"]
            del category_weights["Relationship"]

        total_weight = sum(category_weights.values())
        assert total_weight in (70, 80, 100)  # full, or renormalized branches
        score = round(100 * sum(earned.values()) / total_weight)
        assert 0 <= score <= 100
        return score

    def score_batch(self, validated_records: list[BorrowerBlock]) -> BatchQuality:
        """Batch average over borrower blocks. ``tier_counts`` stays empty:
        commercial validation findings are file-scoped today, so per-borrower
        severity tiers don't exist yet — reported as absent, not faked."""
        scores = [self.score_record(block) for block in validated_records]
        return BatchQuality(
            batch_dqi=round(sum(scores) / len(scores), 1) if scores else None,
            record_count=len(validated_records),
            tier_counts={},
        )
