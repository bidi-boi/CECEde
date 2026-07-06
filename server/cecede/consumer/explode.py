"""Joint / guarantor / authorised-user record explosion (spec Section 7).

Target lenders' source data very likely arrives pre-split — one row per
reporting role — so the default path is a pass-through. The explosion path
(one row per loan with named co-applicant columns) exists behind the
``needs_explosion`` flag from the lender's mapping config, off by default.
Do not delete it to "simplify": the flag exists precisely because "very
likely pre-split" is not "always".

Explosion semantics, from the spec's own example (Mr. Atul Patel & Mrs.
Veena Patel on a joint account -> two records, both Ownership=4, otherwise
carrying the same TL data):

* every party becomes its own record sharing a copy of the facility's TL;
* a joint co-applicant (role 4) makes the *primary's* record joint too;
* a guarantor (3) or authorised user (2) leaves the primary's ownership
  unchanged — only the co-party's record carries that role.

Ownership-validity rules (e.g. authorised user requires account type 10)
stay in the validators; explosion only sets values.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

from cecede.consumer.segments import (
    AddressSegment,
    ConsumerRecord,
    EmailSegment,
    IdentificationSegment,
    NameSegment,
    TelephoneSegment,
)

OWNERSHIP_JOINT = "4"
OWNERSHIP_GUARANTOR = "3"
OWNERSHIP_AUTHORISED_USER = "2"


@dataclass
class CoApplicant:
    """One additional party on a facility, with their own person segments."""

    name: NameSegment
    role: str  # ownership indicator for this party's record: 2, 3 or 4
    ids: list[IdentificationSegment] = field(default_factory=list)
    telephones: list[TelephoneSegment] = field(default_factory=list)
    emails: list[EmailSegment] = field(default_factory=list)
    addresses: list[AddressSegment] = field(default_factory=list)


@dataclass
class SourceRecord:
    """One ingested row: a primary borrower's record plus any co-applicants
    named on the same row (only populated on the explosion path)."""

    record: ConsumerRecord
    co_applicants: list[CoApplicant] = field(default_factory=list)


def explode(sources: list[SourceRecord], needs_explosion: bool = False) -> list[ConsumerRecord]:
    """Turn ingested rows into one ConsumerRecord per borrower-account-role."""
    if not needs_explosion:
        return [source.record for source in sources]

    records: list[ConsumerRecord] = []
    for source in sources:
        primary = copy.deepcopy(source.record)
        if any(co.role == OWNERSHIP_JOINT for co in source.co_applicants):
            primary.account.ownership_indicator = OWNERSHIP_JOINT
        records.append(primary)
        for co in source.co_applicants:
            account = copy.deepcopy(primary.account)
            account.ownership_indicator = co.role
            records.append(
                ConsumerRecord(
                    name=copy.deepcopy(co.name),
                    ids=copy.deepcopy(co.ids),
                    telephones=copy.deepcopy(co.telephones),
                    emails=copy.deepcopy(co.emails),
                    addresses=copy.deepcopy(co.addresses),
                    account=account,
                    history=copy.deepcopy(primary.history),
                )
            )
    return records
