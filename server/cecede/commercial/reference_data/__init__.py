"""Loaders for the commercial UCRF catalogue tables (brief Section 6).

Same discipline as :mod:`cecede.reference_data`: every table is a CSV
transcription loaded once per process, and nothing elsewhere in the codebase
may hardcode a catalogue code.

Transcribed and verified directly against the source document: Legal
Constitution (8.2), Business Category (8.3), Business/Industry Type (8.4),
Location Type (8.5), State (8.6), Type of Relationship (8.7), Credit Type
(8.9), the enum half of Asset Classification/DPD (8.10 — its ``1nnn``
days-past-due arm is an encoding, owned by :mod:`cecede.commercial.
dpd_encoding`, not a lookup row), Account Status (8.11) and Suit Filed
Status (8.12) — plus the two annexure rule tables (Annexure B's ARC rules
and Annexure D's Legal Constitution x Relationship validity matrix).
8.10's transcription keeps the source's own gaps: codes 0003 and 0005 do
not exist in its table and were not filled in. Every other catalogue —
Currency (8.8), Transaction Type (8.13), Security Type/Classification
(8.14/8.15), Country (8.16), coverage and frequency tables (8.17-8.19),
Assessment Agency (8.20), Reason for Dishonour (8.21) — is deliberately
absent until read directly against the source. Do NOT add one from memory
(brief Section 10).
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from types import MappingProxyType
from typing import Mapping


def _read_csv(relpath: str) -> list[dict[str, str]]:
    path = resources.files(__package__).joinpath(relpath)
    with path.open("r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _code_table(relpath: str) -> Mapping[str, str]:
    return MappingProxyType({row["code"]: row["name"] for row in _read_csv(relpath)})


@lru_cache(maxsize=1)
def legal_constitutions() -> Mapping[str, str]:
    """Catalogue 8.2: Legal Constitution code -> name (11 codes)."""
    return _code_table("legal_constitution.csv")


@lru_cache(maxsize=1)
def business_categories() -> Mapping[str, str]:
    """Catalogue 8.3: Business Category code -> name (7 codes)."""
    return _code_table("business_category.csv")


@lru_cache(maxsize=1)
def industry_types() -> Mapping[str, str]:
    """Catalogue 8.4: Business/Industry Type code -> name (11 codes)."""
    return _code_table("industry_type.csv")


@lru_cache(maxsize=1)
def location_types() -> Mapping[str, str]:
    """Catalogue 8.5: address Location Type code -> name (6 codes)."""
    return _code_table("location_type.csv")


@lru_cache(maxsize=1)
def states() -> Mapping[str, str]:
    """Catalogue 8.6: State/Union Territory code -> name (36 codes)."""
    return _code_table("state.csv")


@lru_cache(maxsize=1)
def relationship_types() -> Mapping[str, str]:
    """Catalogue 8.7: Type of Relationship code -> name (14 codes)."""
    return _code_table("relationship_type.csv")


@lru_cache(maxsize=1)
def credit_types() -> Mapping[str, str]:
    """Catalogue 8.9: Credit Type code -> name (59 codes)."""
    return _code_table("credit_type.csv")


@lru_cache(maxsize=1)
def asset_classifications() -> Mapping[str, str]:
    """Catalogue 8.10, enum arm only: Asset Classification code -> name
    (11 codes; the source table has no 0003 or 0005). ``1nnn`` DPD values
    are valid too but are an encoding — see ``dpd_encoding.py``."""
    return _code_table("asset_classification.csv")


@lru_cache(maxsize=1)
def account_statuses() -> Mapping[str, str]:
    """Catalogue 8.11: Account Status code -> name (12 codes)."""
    return _code_table("account_status.csv")


@lru_cache(maxsize=1)
def suit_filed_statuses() -> Mapping[str, str]:
    """Catalogue 8.12: Suit Filed Status code -> name (6 codes)."""
    return _code_table("suit_filed_status.csv")


@lru_cache(maxsize=1)
def annexure_d_matrix() -> Mapping[str, frozenset[str]]:
    """Annexure D: Legal Constitution code -> the set of valid Relationship
    codes (39 pairs, verified cell by cell against the source's tick matrix).
    """
    matrix: dict[str, set[str]] = {}
    for row in _read_csv("annexure_d.csv"):
        matrix.setdefault(row["legal_constitution"], set()).add(row["relationship"])
    return MappingProxyType({k: frozenset(v) for k, v in matrix.items()})


@dataclass(frozen=True)
class AnnexureBRule:
    """One ARC reporting rule: when CR's Account Status equals
    ``account_status``, ``field`` must satisfy ``check`` (against ``value``).

    Checks: ``eq_number`` (numeric equality), ``gt_number`` (numeric strictly
    greater), ``eq_code`` (string equality), ``not_blank``. ``source_label``
    keeps the source's own wording of which field the rule names.
    """

    account_status: str
    source_label: str
    field: str
    check: str
    value: str | None


@lru_cache(maxsize=1)
def annexure_b_rules() -> tuple[AnnexureBRule, ...]:
    """Annexure B: the seven ARC data-reporting rules, verbatim rows a-g.

    SOURCE FLAG: rule (d) reads "If Account status=10, then Date Closed
    cannot be blank" — but the source's own CR field table defines no "Date
    Closed" field (verified directly). The table maps it to
    ``account_status_date`` (CR.27, the date attached to the status that
    triggers the rule) as the closest documented field; confirm with a
    bureau contact before treating that mapping as settled.
    """
    return tuple(
        AnnexureBRule(
            account_status=row["account_status"],
            source_label=row["source_label"],
            field=row["field"],
            check=row["check"],
            value=row["value"] or None,
        )
        for row in _read_csv("annexure_b.csv")
    )
