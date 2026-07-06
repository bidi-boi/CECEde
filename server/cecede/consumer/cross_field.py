"""Cross-field date constraint graph (spec Section 6), as a data rule table.

The same pattern ("at least 16 years after date of birth", "not after the
header date") recurs across many fields, so the constraints are DATA — a list
of :class:`DateRule` rows iterated by one comparator — not per-field branches.

Anchoring and severity choices (the spec states each pairwise constraint on
*both* fields' rows, with different failure levels; each pair is implemented
once, anchored on the field that gets dropped/blamed):

* All date-of-birth comparisons anchor on ``PN.07`` with FIELD severity and
  ``configurable_to_record=True`` — exactly DOB's own failure column ("reject
  field, or configurable to reject record"). Strict mode therefore reproduces
  the TL rows' record-level failure; default mode drops the suspect DOB and
  keeps the record.
* Optional-date-vs-required-date pairs (TL.09/TL.10 against TL.08/TL.11)
  anchor on the optional date with FIELD severity: the bureau drops the
  contradictory optional field, not the account.
* TL.08 and TL.11 envelope violations are RECORD, per their rows.
* The Section 6 blanket bound ("all dates <= min(header date, today)") is
  covered per-field by the ``<= HEADER.DATE`` rows; the "<= today" half is
  implied because the header date itself is validated to be yesterday at the
  latest. ID.04 (expiration date) is explicitly EXEMPT from that ceiling: an
  identity document expiring after the reporting date is the normal, valid
  case, so ID.04 is validated only against its own Section 6 row ("> DOB",
  "> Issue Date" — the latter anchored on ID.03) and never against
  HEADER.DATE.

Date keys are ``"<SEGMENT>.<tag>"`` (e.g. ``"TL.08"``) plus ``"HEADER.DATE"``.
Repeatable segments (ID, TH) are validated one instance at a time — the
caller merges that instance's dates into the context per call.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Mapping

from cecede.core.severity import Issue, Severity

FIELD = Severity.FIELD
SEGMENT = Severity.SEGMENT
RECORD = Severity.RECORD


def add_years(d: date, years: int) -> date:
    """d plus N calendar years; 29 Feb collapses to 28 Feb in non-leap years."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        return d.replace(year=d.year + years, day=28)


def _month_index(d: date) -> int:
    return d.year * 12 + (d.month - 1)


_OPS = {
    # value(field) + years  OP  value(other)
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    # month-granularity ops for TH history dates (day is always 01)
    "month_le_prev": lambda a, b: _month_index(a) <= _month_index(b) - 1,
    "month_ge_minus_36": lambda a, b: _month_index(a) >= _month_index(b) - 36,
}


@dataclass(frozen=True)
class DateRule:
    field: str            # anchor: the field blamed when the rule fails
    op: str               # key into _OPS
    other: str
    severity: Severity
    code: str
    message: str
    years: int = 0        # offset added to the anchor value before comparing
    configurable: bool = False


DATE_RULES: tuple[DateRule, ...] = (
    # --- PN.07 date of birth (all DOB rules: FIELD, configurable to record)
    DateRule("PN.07", "le", "HEADER.DATE", FIELD, "PN07_UNDER_16_AT_REPORT",
             "Date of birth must be at least 16 years before the reporting date.",
             years=16, configurable=True),
    DateRule("PN.07", "le", "TL.08", FIELD, "PN07_UNDER_16_AT_OPEN",
             "The borrower must have been at least 16 years old when the account was opened.",
             years=16, configurable=True),
    DateRule("PN.07", "le", "TL.09", FIELD, "PN07_UNDER_16_AT_PAYMENT",
             "The borrower must have been at least 16 years old on the date of last payment.",
             years=16, configurable=True),
    DateRule("PN.07", "le", "TL.10", FIELD, "PN07_UNDER_16_AT_CLOSE",
             "The borrower must have been at least 16 years old when the account was closed.",
             years=16, configurable=True),
    DateRule("PN.07", "le", "TL.11", FIELD, "PN07_UNDER_16_AT_CERTIFY",
             "The borrower must have been at least 16 years old on the account's reported date.",
             years=16, configurable=True),
    # --- ID.03 issue date
    DateRule("ID.03", "le", "HEADER.DATE", FIELD, "ID03_AFTER_HEADER",
             "An ID's issue date cannot be after the reporting date."),
    DateRule("ID.03", "gt", "PN.07", FIELD, "ID03_NOT_AFTER_DOB",
             "An ID's issue date must be after the date of birth."),
    DateRule("ID.03", "lt", "ID.04", FIELD, "ID03_NOT_BEFORE_EXPIRY",
             "An ID's issue date must be before its expiration date."),
    # --- ID.04 expiration date (exempt from the header-date ceiling; a
    #     future expiry is the normal case for a live identity document)
    DateRule("ID.04", "gt", "PN.07", FIELD, "ID04_NOT_AFTER_DOB",
             "An ID's expiration date must be after the date of birth."),
    # --- TL.08 date opened/disbursed
    DateRule("TL.08", "le", "HEADER.DATE", RECORD, "TL08_AFTER_HEADER",
             "The account's opening date cannot be after the reporting date."),
    # --- TL.09 date of last payment
    DateRule("TL.09", "le", "HEADER.DATE", FIELD, "TL09_AFTER_HEADER",
             "The date of last payment cannot be after the reporting date."),
    DateRule("TL.09", "ge", "TL.08", FIELD, "TL09_BEFORE_OPEN",
             "The date of last payment cannot be before the account was opened."),
    DateRule("TL.09", "le", "TL.11", FIELD, "TL09_AFTER_CERTIFIED",
             "The date of last payment cannot be after the account's reported date."),
    # --- TL.10 date closed
    DateRule("TL.10", "le", "HEADER.DATE", FIELD, "TL10_AFTER_HEADER",
             "The closing date cannot be after the reporting date."),
    DateRule("TL.10", "ge", "TL.08", FIELD, "TL10_BEFORE_OPEN",
             "The closing date cannot be before the account was opened."),
    DateRule("TL.10", "ge", "TL.09", FIELD, "TL10_BEFORE_LAST_PAYMENT",
             "The closing date cannot be before the date of last payment."),
    DateRule("TL.10", "le", "TL.11", FIELD, "TL10_AFTER_CERTIFIED",
             "The closing date cannot be after the account's reported date."),
    # --- TL.11 date reported and certified
    DateRule("TL.11", "le", "HEADER.DATE", RECORD, "TL11_AFTER_HEADER",
             "The account's reported date cannot be after the file's reporting date."),
    DateRule("TL.11", "ge", "TL.08", RECORD, "TL11_BEFORE_OPEN",
             "The account's reported date cannot be before the account was opened."),
    DateRule("TL.11", "ge", "HEADER.DATE", RECORD, "TL11_TOO_OLD",
             "The account's reported date may be at most one year old.",
             years=1),
    # --- TH.01 account history date (month granularity)
    DateRule("TH.01", "month_le_prev", "TL.11", SEGMENT, "TH01_NOT_BEFORE_CERTIFIED_MONTH",
             "A history entry must be for a month before the account's reported month."),
    DateRule("TH.01", "month_ge_minus_36", "TL.11", SEGMENT, "TH01_TOO_OLD",
             "A history entry may be at most 36 months older than the account's reported date."),
    # --- TH.08 history date of last payment
    DateRule("TH.08", "le", "HEADER.DATE", FIELD, "TH08_AFTER_HEADER",
             "A history entry's payment date cannot be after the reporting date."),
    DateRule("TH.08", "le", "TH.01", FIELD, "TH08_AFTER_HISTORY_DATE",
             "A history entry's payment date cannot be after that entry's history month."),
)


def validate_dates(dates: Mapping[str, date | None]) -> list[Issue]:
    """Apply every rule whose two dates are both present in ``dates``."""
    issues: list[Issue] = []
    for rule in DATE_RULES:
        left = dates.get(rule.field)
        right = dates.get(rule.other)
        if left is None or right is None:
            continue
        if rule.years:
            left = add_years(left, rule.years)
        if not _OPS[rule.op](left, right):
            segment, _, tag = rule.field.partition(".")
            issues.append(
                Issue(rule.severity, segment, tag, rule.code, rule.message,
                      rule.configurable)
            )
    return issues


def validate_date_closed_balance(date_closed: str | None, current_balance: str | None) -> list[Issue]:
    """TL.10 may be populated only when the current balance is zero."""
    if date_closed is None or current_balance is None:
        return []
    digits = current_balance.rstrip("+-")
    if digits.isdigit() and int(digits) != 0:
        return [
            Issue(FIELD, "TL", "10", "TL10_BALANCE_NOT_ZERO",
                  "A closing date may only be reported when the current balance is zero.")
        ]
    return []


def default_date_reported(tl_date_reported: str | None, header_date: str | None) -> str | None:
    """TL.11 defaults to the header's date reported & certified when absent."""
    return tl_date_reported if tl_date_reported is not None else header_date
