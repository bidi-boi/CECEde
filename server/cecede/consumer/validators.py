"""Field-level validators for the UCRF consumer format (spec Section 3, Rule column).

Pure functions: raw string values in (plus whatever explicit context a rule
needs), :class:`~cecede.core.severity.FieldResult` / issue lists out. No
exceptions, no I/O. Cross-field *date comparison* rules live in
``cross_field.py`` (Section 6); this module owns single-field rules and
same-segment pairwise rules.

Severities are transcribed from the spec's Failure column — FIELD drops or
defaults the field, SEGMENT drops the segment instance, RECORD rejects the
whole borrower-account record. Rules the spec marks "configurable to reject
record" set ``configurable_to_record=True`` and are upgraded by the record
assembler in strict mode.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from cecede import reference_data as rd
from cecede.core.severity import FieldResult, Issue, Severity

FIELD = Severity.FIELD
SEGMENT = Severity.SEGMENT
RECORD = Severity.RECORD

# The spec says the minimum account-number length for types other than
# 02/05/10/16 is a "bureau-configured default" without giving the value.
# 1 (i.e. any non-empty number) is the deliberately permissive fallback —
# override via config once a bureau supplies the real default.
DEFAULT_ACCOUNT_NUMBER_MIN_LEN = 1
ACCOUNT_NUMBER_MIN_LEN_BY_TYPE = {"02": 4, "05": 4, "10": 7, "16": 10}

DOB_REQUIRED_FROM = date(2005, 5, 1)       # account opened on/after -> DOB+gender required
ID_OR_PHONE_REQUIRED_FROM = date(2007, 6, 1)
STATE_PIN_REQUIRED_FROM = date(2006, 6, 1)

NDPD_CAP = 900

_RELATIONSHIP_MARKER = re.compile(r"\b[SWD][/\\]O\b", re.IGNORECASE)


def _issue(
    severity: Severity,
    segment: str,
    field_tag: str | None,
    code: str,
    message: str,
    configurable: bool = False,
) -> Issue:
    return Issue(severity, segment, field_tag, code, message, configurable)


# --------------------------------------------------------------------------
# Generic helpers
# --------------------------------------------------------------------------


def parse_ddmmyyyy(value: str | None) -> date | None:
    """Parse a UCRF date; None if missing or not a real DDMMYYYY calendar date."""
    if not value or len(value) != 8 or not value.isdigit():
        return None
    try:
        return datetime.strptime(value, "%d%m%Y").date()
    except ValueError:
        return None


def validate_date_format(value: str | None, segment: str, field_tag: str) -> list[Issue]:
    """Section 6 blanket rule: dates are exactly 8 digits, a real calendar
    date, and after 01011900 — anything else rejects the record."""
    if value is None:
        return []
    parsed = parse_ddmmyyyy(value)
    if parsed is None:
        return [
            _issue(
                RECORD, segment, field_tag, f"{segment}{field_tag}_NOT_A_DATE",
                f"'{value}' is not a valid date in DDMMYYYY form.",
            )
        ]
    if parsed <= date(1900, 1, 1):
        return [
            _issue(
                RECORD, segment, field_tag, f"{segment}{field_tag}_DATE_TOO_OLD",
                f"Date '{value}' must be after 01-01-1900.",
            )
        ]
    return []


def _is_whole_number(value: str) -> bool:
    return value.isdigit()


def validate_whole_amount(
    value: str | None,
    segment: str,
    field_tag: str,
    severity: Severity,
    reject_zero: bool = False,
) -> list[Issue]:
    """Monetary amounts are whole INR numbers >= 0 (Section 4)."""
    if value is None:
        return []
    if not _is_whole_number(value):
        return [
            _issue(
                severity, segment, field_tag, f"{segment}{field_tag}_NOT_WHOLE_NUMBER",
                f"Amount '{value}' must be a whole number in rupees, without decimals or symbols.",
            )
        ]
    if reject_zero and int(value) == 0:
        return [
            _issue(
                FIELD, segment, field_tag, f"{segment}{field_tag}_ZERO",
                "This amount may not be zero when reported.",
            )
        ]
    return []


def validate_code(
    value: str | None,
    allowed: frozenset[str] | set[str],
    segment: str,
    field_tag: str,
    severity: Severity,
    what: str,
) -> list[Issue]:
    if value is None or value in allowed:
        return []
    return [
        _issue(
            severity, segment, field_tag, f"{segment}{field_tag}_INVALID_CODE",
            f"'{value}' is not a valid {what}.",
        )
    ]


# --------------------------------------------------------------------------
# PN — Consumer Name segment
# --------------------------------------------------------------------------


def _name_tokens(full_name: str) -> list[str]:
    return [t for t in full_name.split() if t]


def _is_initial(token: str) -> bool:
    return len(token.replace(".", "")) <= 1


def validate_consumer_name(name_fields: list[str | None]) -> list[Issue]:
    """Name rules across Consumer Name Field1-5 (spec 3.2 + Appendix A)."""
    issues: list[Issue] = []
    parts = [p for p in name_fields if p and p.strip()]
    full = " ".join(p.strip() for p in parts)
    if not full:
        return [
            _issue(RECORD, "PN", "01", "PN01_NAME_MISSING", "Consumer name is required.")
        ]

    rules = rd.name_character_rules()
    # Conditional characters (/ and \) are legal only inside a relationship
    # marker (S/O, W/O, D/O); strip markers first, then any remaining
    # occurrence is a violation.
    without_markers = _RELATIONSHIP_MARKER.sub(" ", full)
    bad_chars = set()
    for ch in without_markers:
        if ch.isalpha() or ch.isspace():
            continue
        if ch.isdigit():
            bad_chars.add(ch)  # "no numerals"
        elif ch in rules.disallowed or ch in rules.conditional:
            bad_chars.add(ch)
        elif ch not in rules.allowed:
            bad_chars.add(ch)
    if bad_chars:
        shown = " ".join(sorted(bad_chars))
        issues.append(
            _issue(
                RECORD, "PN", "01", "PN01_INVALID_CHARS",
                f"Consumer name contains characters that are not allowed: {shown}",
            )
        )

    tokens = _name_tokens(without_markers)
    if tokens and all(_is_initial(t) for t in tokens):
        issues.append(
            _issue(
                RECORD, "PN", "01", "PN01_INITIALS_ONLY",
                "Consumer name must contain at least one full word, not just initials.",
            )
        )
    elif len(_name_tokens(full)) == 1 and not _RELATIONSHIP_MARKER.search(full):
        issues.append(
            _issue(
                RECORD, "PN", "01", "PN01_SINGLE_WORD",
                "A single-word name must include the father/mother/husband's name "
                "using S/O, W/O or D/O (for example 'AMIT S/O SUNIL').",
            )
        )
    return issues


def validate_dob_presence(dob: str | None, date_opened: str | None) -> list[Issue]:
    """DOB is required when the account was opened on/after 01-May-2005."""
    opened = parse_ddmmyyyy(date_opened)
    if dob is None and opened is not None and opened >= DOB_REQUIRED_FROM:
        return [
            _issue(
                FIELD, "PN", "07", "PN07_DOB_REQUIRED",
                "Date of birth is required for accounts opened on or after 1 May 2005.",
                configurable=True,
            )
        ]
    return []


def validate_gender(value: str | None) -> list[Issue]:
    return validate_code(value, {"1", "2", "3"}, "PN", "08", FIELD, "gender code (1=Female, 2=Male, 3=Transgender)")


# --------------------------------------------------------------------------
# ID — Identification segment
# --------------------------------------------------------------------------

SUPPORTED_ID_TYPES = frozenset({"01", "02", "03", "04", "05", "06", "09", "10"})
UNSUPPORTED_ID_TYPES = frozenset({"07", "08"})

_PAN_RE = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
_PASSPORT_RE = re.compile(r"^[A-Z][0-9]{6,9}$")
_VOTER_OLD_RE = re.compile(r"^[A-Z]{2,3}[/0-9]*[0-9][/0-9]*$")
_VOTER_NEW_RE = re.compile(r"^[A-Z]{3}/[0-9]{6}/[0-9]$")
_NREGA_RE = re.compile(r"^[A-Z]{2}-[0-9]{2}-[0-9]{3}-[0-9]{3}-[0-9]{3}/[A-Z0-9]+$", re.IGNORECASE)
_CKYC_RE = re.compile(r"^[0-9]{14}$")

# Verhoeff dihedral-group tables. The spec only says UID digit 12 "is a check
# digit"; UID (Aadhaar) publicly documents Verhoeff as that algorithm — if a
# bureau ever disputes rejected UIDs, this is the assumption to revisit.
_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def verhoeff_valid(number: str) -> bool:
    c = 0
    for i, digit in enumerate(reversed(number)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[i % 8][int(digit)]]
    return c == 0


def validate_id_type(value: str | None) -> list[Issue]:
    if value is None:
        return [_issue(SEGMENT, "ID", "01", "ID01_TYPE_MISSING", "ID type is required for an ID entry.")]
    if value in UNSUPPORTED_ID_TYPES:
        return [
            _issue(
                SEGMENT, "ID", "01", "ID01_TYPE_UNSUPPORTED",
                f"ID type '{value}' is reserved and not supported by the bureau.",
            )
        ]
    if value not in SUPPORTED_ID_TYPES:
        return [
            _issue(SEGMENT, "ID", "01", "ID01_TYPE_INVALID", f"'{value}' is not a valid ID type code.")
        ]
    return []


def validate_id_number(id_type: str | None, number: str | None) -> list[Issue]:
    if number is None or id_type not in SUPPORTED_ID_TYPES:
        return []
    value = number.strip().upper()

    def bad(code: str, message: str) -> list[Issue]:
        return [_issue(SEGMENT, "ID", "02", code, message)]

    if id_type == "01":  # PAN
        if not _PAN_RE.match(value):
            return bad("ID02_PAN_MALFORMED", "PAN must be 5 letters, 4 digits, then 1 letter.")
        if value[3] not in ("P", "H"):
            return bad(
                "ID02_PAN_IGNORED",
                "The 4th letter of a personal PAN must be P or H; this PAN is ignored by the bureau.",
            )
    elif id_type == "02":  # Passport
        if not _PASSPORT_RE.match(value):
            return bad("ID02_PASSPORT_MALFORMED", "Passport number must be 7-10 characters: a letter followed by digits.")
    elif id_type == "03":  # Voter ID
        if not (_VOTER_OLD_RE.match(value) or _VOTER_NEW_RE.match(value)):
            return bad("ID02_VOTER_MALFORMED", "Voter ID does not match the old (e.g. MT/08/039/0060725) or new (AAA/999999/0) format.")
    elif id_type == "06":  # UID
        if not (len(value) == 12 and value.isdigit()):
            return bad("ID02_UID_MALFORMED", "UID must be exactly 12 digits.")
        if not verhoeff_valid(value):
            return bad("ID02_UID_CHECK_DIGIT", "UID check digit (12th digit) is invalid.")
    elif id_type == "09":  # CKYC
        if not _CKYC_RE.match(value):
            return bad("ID02_CKYC_MALFORMED", "CKYC identifier must be a 14-digit number.")
    elif id_type == "10":  # NREGA
        if not _NREGA_RE.match(value):
            return bad(
                "ID02_NREGA_MALFORMED",
                "NREGA card must look like SS-DD-BBB-GGG-VVV/HHHSurname (state letters, then district/block/panchayat/village numbers, then household).",
            )
    # types 04 (driver's license) and 05 (ration card): no format validation
    return []


# --------------------------------------------------------------------------
# PT — Telephone segment
# --------------------------------------------------------------------------

_PHONE_DELIMITERS = re.compile(r"[\\/,:;&]")
TELEPHONE_TYPES = frozenset({"00", "01", "02", "03"})


def _digits_only(value: str) -> str:
    return re.sub(r"[^0-9]", "", value)


def _is_straight_or_repeated(digits: str) -> bool:
    if len(set(digits)) == 1:
        return True
    steps = {int(b) - int(a) for a, b in zip(digits, digits[1:])}
    return steps in ({1}, {-1})


def validate_telephone_number(number: str | None, telephone_type: str | None) -> FieldResult:
    """Validate + normalize PT tag 01. The returned value is the surviving
    number(s), comma-joined; junk sequences and truncated trailing entries are
    stripped per the spec rather than failed."""
    if not number or not number.strip():
        return FieldResult(None, [
            _issue(SEGMENT, "PT", "01", "PT01_MISSING", "Telephone number is required in a telephone entry.")
        ])

    candidates = [c.strip() for c in _PHONE_DELIMITERS.split(number) if c.strip()]
    issues: list[Issue] = []
    if len(candidates) > 1 and (telephone_type or "00") != "00":
        issues.append(
            _issue(
                SEGMENT, "PT", "01", "PT01_MULTIPLE_NOT_ALLOWED",
                "Multiple telephone numbers in one entry are only allowed when the type is 00 (not classified).",
            )
        )

    kept: list[str] = []
    for pos, cand in enumerate(candidates):
        is_isd = cand.lstrip().startswith("+") or _digits_only(cand).startswith("00")
        digits = _digits_only(cand)
        if is_isd:
            digits = digits[2:] if digits.startswith("00") else digits
        if pos == len(candidates) - 1 and len(candidates) > 1 and len(digits) < 5:
            continue  # truncated trailing number in a delimited list: strip silently
        if digits and _is_straight_or_repeated(digits):
            continue  # ascending/descending or repeated-digit junk: strip silently
        if len(digits) < 5:
            issues.append(
                _issue(SEGMENT, "PT", "01", "PT01_TOO_SHORT", f"Telephone number '{cand}' has fewer than 5 digits.")
            )
            continue
        if is_isd:
            if len(digits) < 9:
                issues.append(
                    _issue(SEGMENT, "PT", "01", "PT01_ISD_TOO_SHORT", f"International number '{cand}' needs at least 9 digits.")
                )
                continue
            national = digits[2:] if digits.startswith("91") and len(digits) == 12 else digits
        else:
            national = digits
        if national.startswith("1"):
            issues.append(
                _issue(SEGMENT, "PT", "01", "PT01_STARTS_WITH_1", f"Telephone number '{cand}' cannot start with 1.")
            )
            continue
        if national[0] in "6789" and len(national) < 10:
            issues.append(
                _issue(
                    SEGMENT, "PT", "01", "PT01_MOBILE_TOO_SHORT",
                    f"'{cand}' looks like an Indian mobile number and must have at least 10 digits.",
                )
            )
            continue
        kept.append(digits if not is_isd else "00" + digits)

    if not kept and not issues:
        issues.append(
            _issue(SEGMENT, "PT", "01", "PT01_NO_VALID_NUMBER", "No usable telephone number remains after removing junk sequences.")
        )
    return FieldResult(",".join(kept) if kept else None, issues)


def validate_telephone_type(value: str | None) -> FieldResult:
    # Missing or invalid silently defaults to 00 (not classified) — a
    # normalization, not a failure.
    if value in TELEPHONE_TYPES:
        return FieldResult(value)
    return FieldResult("00")


def validate_telephone_extension(value: str | None) -> list[Issue]:
    if value is None or re.fullmatch(r"[A-Za-z0-9]*", value):
        return []
    return [
        _issue(FIELD, "PT", "02", "PT02_EXTENSION_INVALID", f"Telephone extension '{value}' may only contain letters and digits.")
    ]


# --------------------------------------------------------------------------
# EC — Email segment
# --------------------------------------------------------------------------

_EMAIL_LOCAL_RE = re.compile(r"^[A-Za-z0-9.!#$%&'*+\-/=?^_`{|}~]+$")
_EMAIL_DOMAIN_RE = re.compile(r"^[A-Za-z0-9.\-]+$")


def validate_email(value: str | None) -> list[Issue]:
    if value is None:
        return []

    def bad(code: str, message: str) -> list[Issue]:
        return [_issue(SEGMENT, "EC", "01", code, message)]

    if value.count("@") != 1:
        return bad("EC01_AT_SIGN", "Email address must contain exactly one @.")
    local, domain = value.split("@")
    if not local or not _EMAIL_LOCAL_RE.match(local):
        return bad("EC01_LOCAL_INVALID", "The part of the email before the @ contains invalid characters.")
    if not domain or not _EMAIL_DOMAIN_RE.match(domain):
        return bad("EC01_DOMAIN_INVALID", "The part of the email after the @ contains invalid characters.")
    if "." not in domain:
        return bad("EC01_NO_DOT_AFTER_AT", "Email address needs at least one dot after the @.")
    if ".." in value:
        return bad("EC01_CONSECUTIVE_DOTS", "Email address may not contain two dots in a row.")
    if domain[0] in ".-" or domain[-1] in ".-":
        return bad("EC01_DOMAIN_EDGE", "Email domain may not start or end with a dot or hyphen.")
    return []


# --------------------------------------------------------------------------
# PA — Address segment
# --------------------------------------------------------------------------

ADDRESS_CATEGORIES = frozenset({"01", "02", "03", "04", "05"})
RESIDENCE_CODES = frozenset({"01", "02"})
APO_STATE_CODE = "99"


def validate_address_line1(value: str | None) -> list[Issue]:
    if value is None or len(value.strip()) < 3:
        return [
            _issue(SEGMENT, "PA", "01", "PA01_LINE1_TOO_SHORT", "Address line 1 is required and must be at least 3 characters.")
        ]
    return []


def validate_state_code(value: str | None, required_context: bool) -> list[Issue]:
    """State code per Appendix B. ``required_context`` = account opened on or
    after 01-Jun-2006, where a bad/missing state kills the whole segment."""
    severity = SEGMENT if required_context else FIELD
    if value is None:
        if required_context:
            return [
                _issue(SEGMENT, "PA", "06", "PA06_STATE_REQUIRED", "State code is required for accounts opened on or after 1 June 2006.")
            ]
        return []
    if value not in rd.state_codes():
        return [
            _issue(severity, "PA", "06", "PA06_STATE_INVALID", f"'{value}' is not a valid state code.")
        ]
    return []


def validate_pin_code(pin: str | None, state_code: str | None, required_context: bool) -> FieldResult:
    """PIN per spec 3.6 tag 07: normalize to digits, 6 exactly, cross-checked
    against the state's Appendix C range."""
    severity = SEGMENT if required_context else FIELD
    if pin is None:
        if required_context:
            return FieldResult(None, [
                _issue(SEGMENT, "PA", "07", "PA07_PIN_REQUIRED", "PIN code is required for accounts opened on or after 1 June 2006.")
            ])
        return FieldResult(None)

    digits = _digits_only(pin)
    if len(digits) != 6:
        return FieldResult(None, [
            _issue(severity, "PA", "07", "PA07_PIN_NOT_6_DIGITS", f"PIN code '{pin}' must contain exactly 6 digits.")
        ])
    if digits.endswith("000"):
        return FieldResult(None, [
            _issue(severity, "PA", "07", "PA07_PIN_ENDS_000", f"PIN code '{digits}' may not end in 000.")
        ])
    if state_code == APO_STATE_CODE:
        # DECISION: two spec rules conflict for APO addresses. The PIN field's
        # own rule (spec 3.6 tag 07) says an unknown APO PIN may be "any value
        # in 900000-999999", while Appendix C's row for state 99 allows only
        # the first-two-digit prefix 90-90. The field-level rule takes
        # precedence: state 99 skips the Appendix C prefix cross-check
        # entirely and validates only the 900000-999999 range, so prefixes
        # 91-99 are accepted. Revisit only if a bureau rejects such PINs.
        if not ("900000" <= digits <= "999999"):
            return FieldResult(None, [
                _issue(severity, "PA", "07", "PA07_APO_PIN_RANGE", "APO addresses must use a PIN between 900000 and 999999.")
            ])
        return FieldResult(digits)
    ranges = rd.pincode_ranges()
    if state_code in ranges:
        lo, hi = ranges[state_code]
        if not (lo <= int(digits[:2]) <= hi):
            return FieldResult(None, [
                _issue(
                    severity, "PA", "07", "PA07_PIN_STATE_MISMATCH",
                    f"PIN code '{digits}' does not belong to the PIN range of state {state_code} ({rd.state_codes()[state_code]}).",
                )
            ])
    return FieldResult(digits)


def validate_address_category(value: str | None) -> FieldResult:
    # Missing/invalid silently defaults to 04 (not categorized).
    if value in ADDRESS_CATEGORIES:
        return FieldResult(value)
    return FieldResult("04")


def validate_residence_code(value: str | None) -> list[Issue]:
    return validate_code(value, RESIDENCE_CODES, "PA", "09", FIELD, "residence code (01=Owned, 02=Rented)")


# --------------------------------------------------------------------------
# TL — Account segment
# --------------------------------------------------------------------------

OWNERSHIP_INDICATORS = frozenset({"1", "2", "3", "4", "5"})
SUIT_FILED_CODES = frozenset({"00", "01", "02", "03"})
CREDIT_FACILITY_STATUSES = frozenset(
    {"00", "01", "02", "03", "04", "05", "06", "07", "08", "09", "10",
     "11", "12", "13", "14", "15", "16", "17", "99"}
)
ASSET_CLASSIFICATIONS = frozenset({"01", "02", "03", "04", "05"})
COLLATERAL_TYPES = frozenset({"00", "01", "02", "03", "04", "05", "06"})
PAYMENT_FREQUENCIES = frozenset({"01", "02", "03", "04", "05", "06", "07", "08", "09"})
OCCUPATION_CODES = frozenset({"01", "02", "03", "04"})

WRITEOFF_STATUSES = frozenset({"02", "03", "04", "13", "15", "16"})   # require tags 41 & 42
SETTLEMENT_STATUSES = frozenset({"03", "04", "15", "16"})             # require tag 43
CREDIT_CARD_LIKE_TYPES = frozenset({"10"})
NO_EMI_ACCOUNT_TYPES = frozenset({"10", "12"})


def validate_tl_required_presence(values: dict[str, str | None]) -> list[Issue]:
    """Tags 01-05, 08, 12, 13 are unconditionally required; absence rejects the record."""
    required = {
        "01": "reporting member code",
        "02": "member short name",
        "03": "account number",
        "04": "account type",
        "05": "ownership indicator",
        "08": "date opened/disbursed",
        "12": "high credit / sanctioned amount",
        "13": "current balance",
    }
    return [
        _issue(RECORD, "TL", tag, f"TL{tag}_REQUIRED", f"The {label} is required for every account.")
        for tag, label in required.items()
        if not values.get(tag)
    ]


def validate_account_type(value: str | None) -> FieldResult:
    if value is None:
        return FieldResult(None)
    types = rd.account_types()
    if value not in types:
        return FieldResult(None, [
            _issue(RECORD, "TL", "04", "TL04_TYPE_INVALID", f"'{value}' is not a valid account type code.")
        ])
    result = FieldResult(value)
    if types[value].future_use:
        # Spec: flag future-use codes (18-20) if encountered, but they are not invalid.
        result.warnings.append(
            f"Account type {value} ({types[value].description}) is marked 'future use' in the UCRF spec."
        )
    return result


def validate_account_number(
    value: str | None,
    account_type: str | None,
    default_min_len: int = DEFAULT_ACCOUNT_NUMBER_MIN_LEN,
) -> list[Issue]:
    if value is None:
        return []
    min_len = ACCOUNT_NUMBER_MIN_LEN_BY_TYPE.get(account_type or "", default_min_len)
    if len(value.strip()) < min_len:
        return [
            _issue(
                RECORD, "TL", "03", "TL03_ACCOUNT_NUMBER_TOO_SHORT",
                f"Account number '{value}' is shorter than the minimum of {min_len} characters for account type {account_type}.",
            )
        ]
    return []


def validate_ownership_indicator(value: str | None, account_type: str | None) -> list[Issue]:
    if value is None:
        return []
    if value not in OWNERSHIP_INDICATORS:
        return [
            _issue(RECORD, "TL", "05", "TL05_OWNERSHIP_INVALID", f"'{value}' is not a valid ownership indicator (1-5).")
        ]
    if value == "2" and account_type != "10":
        return [
            _issue(
                RECORD, "TL", "05", "TL05_AUTH_USER_NEEDS_CREDIT_CARD",
                "Ownership 'Authorised User' (2) is only valid for credit card accounts (account type 10).",
            )
        ]
    return []


def validate_current_balance(value: str | None, segment: str = "TL", field_tag: str = "13") -> FieldResult:
    """Signed numeric: up to 9 digits with an optional trailing +/- (defaults
    to positive). Severity is RECORD on TL, SEGMENT on TH (per each table)."""
    severity = RECORD if segment == "TL" else SEGMENT
    if value is None:
        return FieldResult(None)
    raw = value.strip()
    sign = "+"
    if raw and raw[-1] in "+-":
        sign, raw = raw[-1], raw[:-1]
    if not raw.isdigit() or len(raw) > 9:
        return FieldResult(None, [
            _issue(
                severity, segment, field_tag, f"{segment}{field_tag}_BALANCE_INVALID",
                f"Current balance '{value}' must be a whole number of up to 9 digits with an optional +/- at the end.",
            )
        ])
    return FieldResult(raw + sign)


def validate_days_past_due(value: str | None) -> FieldResult:
    if value is None:
        return FieldResult(None)
    if not value.isdigit():
        return FieldResult(None, [
            _issue(RECORD, "TL", "15", "TL15_NDPD_INVALID", f"Days past due '{value}' must be a whole number.")
        ])
    if int(value) > NDPD_CAP:
        return FieldResult(str(NDPD_CAP))  # spec: cap actual values above 900
    return FieldResult(value)


def validate_overdue_dpd_consistency(
    amount_overdue: str | None, days_past_due: str | None, account_type: str | None
) -> list[Issue]:
    """For non-credit-card accounts, overdue amount and days past due must
    agree: one being positive forces the other positive (both reject record)."""
    if account_type == "10":
        return []
    overdue = int(amount_overdue) if amount_overdue and amount_overdue.isdigit() else None
    dpd = int(days_past_due) if days_past_due and days_past_due.isdigit() else None
    issues: list[Issue] = []
    if dpd and dpd > 0 and (overdue is None or overdue == 0):
        issues.append(
            _issue(
                RECORD, "TL", "14", "TL14_OVERDUE_REQUIRED_WITH_DPD",
                "Amount overdue must be greater than 0 when days past due is greater than 0.",
            )
        )
    if overdue and overdue > 0 and (dpd is None or dpd == 0):
        issues.append(
            _issue(
                RECORD, "TL", "15", "TL15_DPD_REQUIRED_WITH_OVERDUE",
                "Days past due must be greater than 0 when an overdue amount is reported.",
            )
        )
    return issues


def validate_dpd_asset_classification(
    days_past_due: str | None, asset_classification: str | None
) -> FieldResult:
    """Either NDPD (15) or asset classification (26) must be present; if both
    are, NDPD wins and tag 26 is dropped (FIELD). Returns the surviving tag-26
    value."""
    if days_past_due is None and asset_classification is None:
        return FieldResult(None, [
            _issue(
                RECORD, "TL", "26", "TL26_DPD_OR_ASSET_CLASS_REQUIRED",
                "Either days past due or asset classification must be reported for every account.",
            )
        ])
    if days_past_due is not None and asset_classification is not None:
        return FieldResult(None, [
            _issue(
                FIELD, "TL", "26", "TL26_NDPD_TAKES_PRECEDENCE",
                "Both days past due and asset classification were supplied; days past due takes precedence and asset classification is dropped.",
            )
        ])
    return FieldResult(asset_classification)


def validate_old_member_fields(old_code: str | None, old_short_name: str | None) -> list[Issue]:
    issues: list[Issue] = []
    if old_short_name and not old_code:
        issues.append(
            _issue(RECORD, "TL", "16", "TL16_REQUIRED_WITH_17", "Old reporting member code is required when the old member short name is given.")
        )
    if old_code and not old_short_name:
        issues.append(
            _issue(RECORD, "TL", "17", "TL17_REQUIRED_WITH_16", "Old member short name is required when the old reporting member code is given.")
        )
    return issues


def validate_credit_facility_status(
    status: str | None,
    written_off_total: str | None,
    written_off_principal: str | None,
    settlement_amount: str | None,
    ownership_indicator: str | None,
) -> list[Issue]:
    """Tag 22 code check plus its cross-checks with tags 41/42/43 and tag 05."""
    issues = validate_code(status, CREDIT_FACILITY_STATUSES, "TL", "22", FIELD, "credit facility status code")
    in_writeoff = status in WRITEOFF_STATUSES
    in_settlement = status in SETTLEMENT_STATUSES

    if in_writeoff:
        for tag, value, label in (("41", written_off_total, "total written-off amount"),
                                  ("42", written_off_principal, "principal written-off amount")):
            if not value:
                issues.append(
                    _issue(
                        FIELD, "TL", tag, f"TL{tag}_REQUIRED_FOR_STATUS",
                        f"The {label} is required when the credit facility status is {status}.",
                        configurable=True,
                    )
                )
        if written_off_total == "0" and written_off_principal == "0":
            issues.append(
                _issue(FIELD, "TL", "41", "TL41_BOTH_ZERO", "Written-off amounts cannot both be zero.")
            )
    else:
        for tag, value, label in (("41", written_off_total, "total written-off amount"),
                                  ("42", written_off_principal, "principal written-off amount")):
            if value is not None:
                issues.append(
                    _issue(
                        FIELD, "TL", tag, f"TL{tag}_NOT_ALLOWED",
                        f"The {label} may only be reported for written-off/settled statuses.",
                    )
                )

    if in_settlement and not settlement_amount:
        issues.append(
            _issue(FIELD, "TL", "43", "TL43_REQUIRED_FOR_STATUS", f"A settlement amount is required when the credit facility status is {status}.")
        )
    if not in_settlement and settlement_amount is not None:
        issues.append(
            _issue(FIELD, "TL", "43", "TL43_NOT_ALLOWED", "A settlement amount may only be reported for settled statuses.")
        )

    if (
        written_off_total and written_off_total.isdigit()
        and written_off_principal and written_off_principal.isdigit()
        and int(written_off_principal) > int(written_off_total)
    ):
        issues.append(
            _issue(FIELD, "TL", "42", "TL42_EXCEEDS_41", "The principal written-off amount cannot exceed the total written-off amount.")
        )

    if status == "17" and ownership_indicator != "3":
        issues.append(
            _issue(
                FIELD, "TL", "22", "TL22_GUARANTEE_NEEDS_GUARANTOR",
                "Status 17 (guarantee invoked) requires the ownership indicator to be 3 (Guarantor).",
                configurable=True,
            )
        )
    return issues


def validate_collateral(value: str | None, collateral_type: str | None) -> list[Issue]:
    issues = validate_code(collateral_type, COLLATERAL_TYPES, "TL", "35", FIELD, "collateral type code")
    issues += validate_whole_amount(value, "TL", "34", FIELD)
    if value is not None and (collateral_type is None or collateral_type == "00"):
        issues.append(
            _issue(FIELD, "TL", "34", "TL34_NEEDS_COLLATERAL_TYPE", "Value of collateral requires a collateral type other than 00 (none).")
        )
    return issues


def validate_credit_limit(value: str | None, account_type: str | None, field_tag: str) -> list[Issue]:
    """Tags 36 and 37 — the spec defines both lengths; both implemented, per the brief."""
    if value is None:
        return []
    if account_type != "10":
        return [
            _issue(FIELD, "TL", field_tag, f"TL{field_tag}_ONLY_CREDIT_CARD", "A credit limit may only be reported for credit card accounts (type 10).")
        ]
    if not value.isdigit() or int(value) == 0:
        return [
            _issue(FIELD, "TL", field_tag, f"TL{field_tag}_MUST_BE_POSITIVE", "Credit limit must be a whole number greater than 0.")
        ]
    return []


def validate_rate_of_interest(value: str | None) -> FieldResult:
    if value is None:
        return FieldResult(None)
    match = re.fullmatch(r"([0-9]+)(?:\.([0-9]+))?", value)
    if not match:
        return FieldResult(None, [
            _issue(FIELD, "TL", "38", "TL38_ROI_INVALID", f"Rate of interest '{value}' must be a decimal number.")
        ])
    whole, frac = match.group(1), match.group(2) or ""
    if len(whole) > 4:
        return FieldResult(None, [
            _issue(FIELD, "TL", "38", "TL38_ROI_TOO_LARGE", "Rate of interest may have at most 4 digits before the decimal point.")
        ])
    frac = frac[:3]  # truncate beyond 3 decimals — do not round
    normalized = whole + ("." + frac if frac else "")
    if float(normalized) == 0.0:
        return FieldResult(None, [
            _issue(FIELD, "TL", "38", "TL38_ROI_ZERO", "Rate of interest may not be zero when reported.")
        ])
    return FieldResult(normalized)


def validate_repayment_tenure(value: str | None) -> list[Issue]:
    if value is None:
        return []
    if not value.isdigit():
        return [_issue(FIELD, "TL", "39", "TL39_TENURE_INVALID", f"Repayment tenure '{value}' must be a whole number of months.")]
    if int(value) == 0:
        return [_issue(FIELD, "TL", "39", "TL39_TENURE_ZERO", "Repayment tenure may not be zero when reported.")]
    return []


def validate_emi(value: str | None, account_type: str | None) -> list[Issue]:
    if account_type in NO_EMI_ACCOUNT_TYPES:
        if value is not None:
            return [
                _issue(FIELD, "TL", "40", "TL40_EMI_NOT_ALLOWED", "EMI amount must not be reported for credit card (10) or overdraft (12) accounts.")
            ]
        return []
    if value is None:
        return [
            _issue(FIELD, "TL", "40", "TL40_EMI_REQUIRED", "EMI amount is required for this account type.")
        ]
    return validate_whole_amount(value, "TL", "40", FIELD)


def validate_income_fields(
    income: str | None, net_gross: str | None, monthly_annual: str | None
) -> list[Issue]:
    issues = validate_whole_amount(income, "TL", "47", FIELD, reject_zero=True)
    if income is not None:
        if net_gross is None:
            issues.append(
                _issue(FIELD, "TL", "48", "TL48_REQUIRED_WITH_INCOME", "The net/gross indicator is required when income is reported.")
            )
        if monthly_annual is None:
            issues.append(
                _issue(FIELD, "TL", "49", "TL49_REQUIRED_WITH_INCOME", "The monthly/annual indicator is required when income is reported.")
            )
    issues += validate_code(net_gross, {"G", "N"}, "TL", "48", FIELD, "net/gross income indicator (G or N)")
    issues += validate_code(monthly_annual, {"M", "A"}, "TL", "49", FIELD, "monthly/annual income indicator (M or A)")
    return issues


# --------------------------------------------------------------------------
# TH — Account History segment
# --------------------------------------------------------------------------

_TH_CLASSIFICATIONS = frozenset({"STD", "SUB", "DBT", "LSS", "SMA"})


def normalize_history_date(value: str | None) -> str | None:
    """TH tag 01: the day component always resets to 01."""
    if value and len(value) == 8 and value.isdigit():
        return "01" + value[2:]
    return value


def validate_history_classification(value: str | None) -> list[Issue]:
    if value is None:
        return [
            _issue(SEGMENT, "TH", "02", "TH02_REQUIRED", "Each history entry needs an asset classification (STD/SUB/DBT/LSS/SMA) or a 3-digit days-past-due number.")
        ]
    if value in _TH_CLASSIFICATIONS or re.fullmatch(r"[0-9]{3}", value):
        return []
    return [
        _issue(SEGMENT, "TH", "02", "TH02_INVALID", f"'{value}' is not STD/SUB/DBT/LSS/SMA or a 3-digit days-past-due number.")
    ]


def validate_history_limits(
    credit_limit: str | None, cash_limit: str | None, parent_account_type: str | None
) -> list[Issue]:
    issues: list[Issue] = []
    for tag, value, label in (("05", credit_limit, "credit limit"), ("06", cash_limit, "cash limit")):
        if value is None:
            continue
        if parent_account_type != "10":
            issues.append(
                _issue(FIELD, "TH", tag, f"TH{tag}_ONLY_CREDIT_CARD", f"A history {label} may only be reported when the account is a credit card (type 10).")
            )
        elif not value.isdigit() or int(value) == 0:
            issues.append(
                _issue(FIELD, "TH", tag, f"TH{tag}_MUST_BE_POSITIVE", f"History {label} must be a whole number greater than 0.")
            )
    return issues


def validate_history_uniqueness(history_dates: list[str | None]) -> list[Issue]:
    """TH tag 01 must be unique within the record (month/year, day is always 01)."""
    seen: set[str] = set()
    issues: list[Issue] = []
    for raw in history_dates:
        norm = normalize_history_date(raw)
        if norm is None:
            continue
        if norm in seen:
            issues.append(
                _issue(SEGMENT, "TH", "01", "TH01_DUPLICATE_DATE", f"The history month {norm[2:4]}-{norm[4:]} appears more than once for this account.")
            )
        seen.add(norm)
    return issues


# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------


def validate_header(header_values: dict[str, str | None], today: date) -> FieldResult:
    """File-envelope checks: required header fields, version 12, header date at
    latest yesterday. Any failure rejects the whole file (severity RECORD is
    reused with segment='HEADER'; the CLI treats a header issue as fatal).
    Authentication method silently resets to L when invalid."""
    issues: list[Issue] = []
    for name, label in (
        ("reporting_member_id", "reporting member/processor user ID"),
        ("member_short_name", "member short name"),
        ("date_reported", "date reported and certified"),
        ("reporting_password", "reporting password"),
    ):
        if not header_values.get(name):
            issues.append(
                _issue(RECORD, "HEADER", None, f"HEADER_{name.upper()}_REQUIRED", f"The header {label} is required; the bureau rejects the whole file without it.")
            )
    reported = parse_ddmmyyyy(header_values.get("date_reported"))
    if header_values.get("date_reported") and reported is None:
        issues.append(
            _issue(RECORD, "HEADER", None, "HEADER_DATE_INVALID", "The header date reported and certified must be a valid DDMMYYYY date.")
        )
    elif reported is not None and reported >= today:
        issues.append(
            _issue(RECORD, "HEADER", None, "HEADER_DATE_NOT_PAST", "The header date reported and certified can be yesterday at the latest.")
        )
    method = header_values.get("authentication_method")
    normalized_method = method if method in ("L", "A") else "L"
    return FieldResult(normalized_method, issues)
