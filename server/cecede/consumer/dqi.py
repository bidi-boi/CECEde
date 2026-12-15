"""Consumer DQI v2: RBI Annex V (CICs Master Directions, as updated July 1, 2026).

Annex V defines two independent 100-point scores, each made of five
attributes worth 20 points: Demographics (Name, DOB, Identifier, PINCODE,
Phone) and Trade Data (DPD/Asset Classification, High Credit/Sanctioned
Amount, Date Opened, Balance Amount, Account Type). An attribute earns its
full 20 points when its measurement criteria are met and 0 otherwise; there
are no partial points and no penalties. Section 20(2) sets the consumer DQI
as the average of the demographic and trade data scores.

This replaces the v1 heuristic (Phase 1 build spec Section 9), which was
CECEde's own design: a flat deduction from 100 with junk-address and
"richness" penalties. None of those signals are Annex V attributes, so they
no longer touch the score.

Interpretation calls, each pinned by a test in test_consumer_dqi.py:

* Scoring runs on the record after hard validation. A value that hard
  validation dropped counts as not available.
* Rejected records are left out of every average and appear only in the
  tier counts (unchanged from v1; Annex V does not say how a CIC treats a
  record it never accepted).
* Name: the name fields are joined and split on whitespace. "1 token with
  minimum 2 alphabets" is read as "at least one token has 2 or more letters".
* DOB: both bounds are strict, as written ("earlier than Jan 1, 1998",
  "later than Jan 1, 1928"). The bounds are fixed dates in the regulation,
  not an age rule, so they do not move with the reporting date.
* Identifier: only ID types 01 (PAN), 03 (Voter ID) and 06 (UID) count.
  Passport (02) and the rest do not. Lengths count every character as
  supplied, slashes included, so an old-style Voter ID such as
  "MT/08/039/0060725" (17 characters) fails the 10-14 length condition.
* PINCODE: the annex's table prints "d) Exclude cases where last 3 digits
  are Zeros" on the Phone row; it is read as PINCODE's fourth condition,
  because the lettering continues PINCODE's a)-c) and Phone has only a).
  Any one address passing is enough.
* Phone: any one number that is all digits and at least 5 digits long.
* Account Type: the annex labels the weight "1-% of others". Each record
  earns the 20 points when an account type is reported and it is not
  "00" (Other). Averaged over a file, that equals 20 x (1 - share reported
  as Other) when every record carries a type. Only code 00 counts as
  "Others"; specific product codes whose names end in "Others" (for
  example 43, Microfinance - Others) are real account types and pass.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Mapping

from cecede.consumer.assemble import ValidatedRecord
from cecede.consumer.segments import ConsumerRecord
from cecede.consumer.validators import parse_ddmmyyyy
from cecede.core.dqi import BatchQuality, DQIScorer
from cecede.core.severity import Severity

ATTRIBUTE_WEIGHT = 20

# Attribute keys, in Annex V order.
DEMOGRAPHIC_ATTRIBUTES = ("name", "dob", "identifier", "pincode", "phone")
TRADE_ATTRIBUTES = (
    "dpd_or_asset_classification",
    "high_credit",
    "date_opened",
    "balance",
    "account_type",
)

ANNEX_V_ID_TYPES = frozenset({"01", "03", "06"})  # PAN, Voter ID, UID
ASSET_CLASSIFICATIONS = frozenset({"01", "02", "03", "04", "05"})
ACCOUNT_TYPE_OTHER = "00"

DOB_EARLIEST_EXCLUSIVE = date(1928, 1, 1)
DOB_LATEST_EXCLUSIVE = date(1998, 1, 1)

_PAN_RE = re.compile(r"^[A-Z]{3}[PH][A-Z][0-9]{4}[A-Z]$")

TIER_CLEAN = "clean"
TIER_FIELD = "field_issues"
TIER_SEGMENT = "segment_issues"
TIER_REJECTED = "rejected"


def _present(value: str | None) -> bool:
    return value is not None and value.strip() != ""


def _digits(value: str) -> bool:
    return value.isascii() and value.isdigit()


# --------------------------------------------------------------------------
# Demographics attributes
# --------------------------------------------------------------------------


def name_ok(record: ConsumerRecord) -> bool:
    n = record.name
    parts = [n.name_field1, n.name_field2, n.name_field3, n.name_field4, n.name_field5]
    tokens = " ".join(p for p in parts if p).split()
    if len(tokens) < 2:
        return False
    if any(ch.isdigit() for token in tokens for ch in token):
        return False
    return any(sum(ch.isalpha() for ch in token) >= 2 for token in tokens)


def dob_ok(record: ConsumerRecord) -> bool:
    dob = parse_ddmmyyyy(record.name.date_of_birth)
    return dob is not None and DOB_EARLIEST_EXCLUSIVE < dob < DOB_LATEST_EXCLUSIVE


def _identifier_valid(id_type: str | None, number: str | None) -> bool:
    if not number:
        return False
    if id_type == "01":
        return bool(_PAN_RE.match(number))
    if id_type == "03":
        prefix = number[:2]
        return 10 <= len(number) <= 14 and prefix.isascii() and prefix.isalpha()
    if id_type == "06":
        return len(number) == 12 and _digits(number)
    return False


def identifier_ok(record: ConsumerRecord) -> bool:
    return any(
        i.id_type in ANNEX_V_ID_TYPES and _identifier_valid(i.id_type, i.id_number)
        for i in record.ids
    )


def _pincode_valid(pin: str | None) -> bool:
    if not pin or len(pin) != 6 or not _digits(pin):
        return False
    if len(set(pin)) == 1:          # 000000, 111111 ... 999999
        return False
    if pin == "123456":
        return False
    return not pin.endswith("000")


def pincode_ok(record: ConsumerRecord) -> bool:
    return any(_pincode_valid(a.pin_code) for a in record.addresses)


def phone_ok(record: ConsumerRecord) -> bool:
    return any(
        t.telephone_number is not None
        and _digits(t.telephone_number)
        and len(t.telephone_number) >= 5
        for t in record.telephones
    )


# --------------------------------------------------------------------------
# Trade data attributes
# --------------------------------------------------------------------------


def dpd_or_asset_classification_ok(record: ConsumerRecord) -> bool:
    tl = record.account
    dpd, asset = tl.days_past_due, tl.asset_classification
    if not _present(dpd) and not _present(asset):
        return False
    if _present(dpd) and not _digits(dpd.strip()):
        return False
    if _present(asset) and asset.strip() not in ASSET_CLASSIFICATIONS:
        return False
    return True


def high_credit_ok(record: ConsumerRecord) -> bool:
    return _present(record.account.high_credit)


def date_opened_ok(record: ConsumerRecord) -> bool:
    return parse_ddmmyyyy(record.account.date_opened) is not None


def balance_ok(record: ConsumerRecord) -> bool:
    return _present(record.account.current_balance)


def account_type_ok(record: ConsumerRecord) -> bool:
    account_type = record.account.account_type
    return _present(account_type) and account_type.strip() != ACCOUNT_TYPE_OTHER


_CHECKS = {
    "name": name_ok,
    "dob": dob_ok,
    "identifier": identifier_ok,
    "pincode": pincode_ok,
    "phone": phone_ok,
    "dpd_or_asset_classification": dpd_or_asset_classification_ok,
    "high_credit": high_credit_ok,
    "date_opened": date_opened_ok,
    "balance": balance_ok,
    "account_type": account_type_ok,
}

ATTRIBUTE_LABELS = {
    "name": "Name",
    "dob": "Date of birth",
    "identifier": "Identifier (PAN / Voter ID / UID)",
    "pincode": "PIN code",
    "phone": "Phone",
    "dpd_or_asset_classification": "DPD / asset classification",
    "high_credit": "High credit / sanctioned amount",
    "date_opened": "Date opened",
    "balance": "Balance amount",
    "account_type": "Account type (not 'Other')",
}


# --------------------------------------------------------------------------
# Scorer
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class RecordQuality:
    attributes: Mapping[str, bool]   # attribute key -> criteria met

    def _half(self, keys: tuple[str, ...]) -> int:
        return ATTRIBUTE_WEIGHT * sum(self.attributes[k] for k in keys)

    @property
    def demographics(self) -> int:
        return self._half(DEMOGRAPHIC_ATTRIBUTES)

    @property
    def trade(self) -> int:
        return self._half(TRADE_ATTRIBUTES)

    @property
    def score(self) -> int:
        # Each half is a multiple of 20, so the average is a whole number.
        return (self.demographics + self.trade) // 2


@dataclass(frozen=True)
class ConsumerBatchQuality(BatchQuality):
    """Adds Annex V's two halves and, per attribute, the share of scored
    records that met it (the part that tells an ops team where points went)."""

    demographics_dqi: float | None = None
    trade_dqi: float | None = None
    attribute_pass_rates: Mapping[str, float] = field(default_factory=dict)  # key -> % of scored records


class ConsumerDQIScorer(DQIScorer):
    def record_quality(self, validated: ValidatedRecord) -> RecordQuality:
        record = validated.record
        return RecordQuality({key: check(record) for key, check in _CHECKS.items()})

    def score_record(self, validated: ValidatedRecord) -> int:
        return self.record_quality(validated).score

    def score_batch(self, validated_records: list[ValidatedRecord]) -> ConsumerBatchQuality:
        tier_counts = {TIER_CLEAN: 0, TIER_FIELD: 0, TIER_SEGMENT: 0, TIER_REJECTED: 0}
        scored: list[RecordQuality] = []
        for validated in validated_records:
            tier_counts[_tier(validated)] += 1
            if not validated.rejected:
                scored.append(self.record_quality(validated))

        if not scored:
            return ConsumerBatchQuality(
                batch_dqi=None,
                record_count=len(validated_records),
                tier_counts=tier_counts,
            )

        count = len(scored)
        demographics = sum(q.demographics for q in scored) / count
        trade = sum(q.trade for q in scored) / count
        return ConsumerBatchQuality(
            batch_dqi=round((demographics + trade) / 2, 1),
            record_count=len(validated_records),
            tier_counts=tier_counts,
            demographics_dqi=round(demographics, 1),
            trade_dqi=round(trade, 1),
            attribute_pass_rates={
                key: round(100.0 * sum(q.attributes[key] for q in scored) / count, 1)
                for key in _CHECKS
            },
        )


def _tier(validated: ValidatedRecord) -> str:
    """A record's tier is its most severe issue."""
    if validated.rejected:
        return TIER_REJECTED
    if validated.issues_at(Severity.SEGMENT):
        return TIER_SEGMENT
    if validated.issues_at(Severity.FIELD):
        return TIER_FIELD
    return TIER_CLEAN
