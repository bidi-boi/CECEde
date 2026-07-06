"""Loaders for the UCRF appendix reference tables.

Every table is transcribed from the UCRF v3.73 spec into CSV (Appendices A-D of
the Phase 1 build brief) and loaded exactly once per process. Nothing in these
tables may be hardcoded elsewhere in the codebase.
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


@lru_cache(maxsize=1)
def state_codes() -> Mapping[str, str]:
    """Appendix B: state/UT code -> name. Includes ``99`` (APO Address)."""
    return MappingProxyType({row["code"]: row["name"] for row in _read_csv("shared/state_codes.csv")})


@lru_cache(maxsize=1)
def pincode_ranges() -> Mapping[str, tuple[int, int]]:
    """Appendix C: state code -> (min, max) allowed for the PIN's first two digits."""
    return MappingProxyType(
        {
            row["state_code"]: (int(row["pin_min"]), int(row["pin_max"]))
            for row in _read_csv("shared/pincode_ranges.csv")
        }
    )


@dataclass(frozen=True)
class NameCharacterRules:
    """Appendix A: special characters permitted in Consumer Name Field1-5.

    ``conditional`` holds characters that appear on BOTH the allowed and
    disallowed lists in the spec (``/`` and ``\\``): they are valid only inside
    a relationship marker (S/O, W/O, D/O and their backslash variants) and
    reject the record anywhere else.
    """

    allowed: frozenset[str]
    disallowed: frozenset[str]
    conditional: frozenset[str]


@lru_cache(maxsize=1)
def name_character_rules() -> NameCharacterRules:
    allowed: set[str] = set()
    disallowed: set[str] = set()
    for row in _read_csv("shared/allowed_chars.csv"):
        (allowed if row["list"] == "allowed" else disallowed).add(row["char"])
    conditional = allowed & disallowed
    return NameCharacterRules(
        allowed=frozenset(allowed - conditional),
        disallowed=frozenset(disallowed - conditional),
        conditional=frozenset(conditional),
    )


@dataclass(frozen=True)
class AccountType:
    code: str
    description: str
    future_use: bool  # codes 18-20: flag if encountered, but not invalid


@lru_cache(maxsize=1)
def account_types() -> Mapping[str, AccountType]:
    """Appendix D: consumer account-type table. Absent codes (22, 48-49, 60,
    62-68) are genuinely absent from the published table, not gaps to fill."""
    return MappingProxyType(
        {
            row["code"]: AccountType(
                code=row["code"],
                description=row["description"],
                future_use=row["status"] == "future",
            )
            for row in _read_csv("consumer/account_types.csv")
        }
    )
