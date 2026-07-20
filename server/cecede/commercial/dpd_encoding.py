"""Catalogue 8.10's hybrid Asset Classification / Days Past Due encoding.

CR.15 carries one 4-character value with two arms (source 8.10, verbatim):

* an enum arm — the named asset classes (``0001`` Standard … ``0013`` ARC
  Loan, with the source's own gaps at 0003/0005), transcribed as rows in
  ``reference_data/asset_classification.csv``;
* a days-past-due arm — ``1nnn`` where ``nnn`` is the actual number of days
  (``1000`` = 0 DPD, ``1214`` = 214 DPD, ``1999`` = 999 or above).

The DPD arm is an encoding over 1000 values, so it is parsed here rather
than enumerated as lookup rows (build-order item 4). Nothing outside this
module should re-implement either arm.
"""

from __future__ import annotations

from dataclasses import dataclass

from cecede.commercial import reference_data as rd


@dataclass(frozen=True)
class AssetClassificationDPD:
    """One parsed CR.15 value. Exactly one of the two arms is set."""

    raw: str
    asset_class: str | None = None  # enum arm: the catalogue name
    dpd_days: int | None = None     # DPD arm: 0-999


def parse(value: str | None) -> AssetClassificationDPD | None:
    """Parse a CR.15 value; ``None`` means missing or not valid 8.10."""
    if value is None:
        return None
    name = rd.asset_classifications().get(value)
    if name is not None:
        return AssetClassificationDPD(raw=value, asset_class=name)
    if len(value) == 4 and value.isdigit() and value[0] == "1":
        return AssetClassificationDPD(raw=value, dpd_days=int(value[1:]))
    return None


def is_valid(value: str | None) -> bool:
    """True iff the value is a valid 8.10 code on either arm."""
    return parse(value) is not None
