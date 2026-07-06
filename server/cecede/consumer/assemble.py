"""Record assembly + severity classification (build brief Section 5).

Runs every field-level validator (Section 3) and the date constraint graph
(Section 6) over one :class:`ConsumerRecord`, then *applies* the severity
semantics:

* FIELD   — the offending field is dropped (set to ``None``) or replaced by
            its normalized/default value; the segment and record survive.
* SEGMENT — the segment instance is removed from the record; the record
            survives if the segment was optional/repeatable and valid
            instances remain.
* RECORD  — the record is rejected (it still carries its cleaned data so the
            report can show it, but it must not be serialized).

``ValidationConfig.strict_mode`` upgrades every issue the spec marks
"configurable to reject record" to RECORD severity before classification.

The result keeps all issues (with their final severities) so the report and
the DQI scorer can distinguish dropped-field records from rejected ones.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field, replace
from datetime import date

from cecede.consumer import cross_field as cf
from cecede.consumer import validators as v
from cecede.consumer.segments import (
    EC_SPEC,
    ID_SPEC,
    PA_SPEC,
    PT_SPEC,
    TH_SPEC,
    ConsumerRecord,
    Header,
)
from cecede.core.severity import Issue, Severity

FIELD = Severity.FIELD
SEGMENT = Severity.SEGMENT
RECORD = Severity.RECORD

# tag -> model attribute, per segment (used to apply FIELD drops generically)
_PN_ATTRS = {"07": "date_of_birth", "08": "gender"}
_ID_ATTRS = {"03": "issue_date", "04": "expiration_date"}
_PT_ATTRS = {"02": "telephone_extension"}
_PA_ATTRS = {"06": "state_code", "07": "pin_code", "09": "residence_code"}
_TL_ATTRS = {
    "09": "date_last_payment", "10": "date_closed", "14": "amount_overdue",
    "21": "suit_filed_wilful_default", "22": "credit_facility_status",
    "26": "asset_classification", "34": "value_of_collateral",
    "35": "type_of_collateral", "36": "credit_limit_short",
    "37": "credit_limit_long", "38": "rate_of_interest",
    "39": "repayment_tenure", "40": "emi_amount",
    "41": "written_off_total", "42": "written_off_principal",
    "43": "settlement_amount", "44": "payment_frequency",
    "45": "actual_payment_amount", "46": "occupation_code",
    "47": "income", "48": "net_gross_indicator", "49": "monthly_annual_indicator",
}
_TH_ATTRS = {
    "05": "credit_limit", "06": "cash_limit", "08": "date_last_payment",
    "09": "actual_payment_amount",
}

ID_TYPES_FOR_SINGLE_WORD_NAME = frozenset({"01", "02", "06"})
ID_TYPES_REPLACING_PHONE = frozenset({"01", "02", "03", "04", "06"})


@dataclass(frozen=True)
class ValidationConfig:
    strict_mode: bool = False
    account_number_default_min_len: int = v.DEFAULT_ACCOUNT_NUMBER_MIN_LEN


@dataclass
class ValidatedRecord:
    record: ConsumerRecord        # cleaned: normalizations applied, drops done
    issues: list[Issue] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def rejected(self) -> bool:
        return any(i.severity is RECORD for i in self.issues)

    def issues_at(self, severity: Severity) -> list[Issue]:
        return [i for i in self.issues if i.severity is severity]


def _finalize(issues: list[Issue], config: ValidationConfig) -> list[Issue]:
    if not config.strict_mode:
        return issues
    return [
        replace(i, severity=RECORD) if i.configurable_to_record else i
        for i in issues
    ]


def _drop_fields(instance, attrs: dict[str, str], issues: list[Issue]) -> None:
    for issue in issues:
        if issue.severity is FIELD and issue.field_tag in attrs:
            setattr(instance, attrs[issue.field_tag], None)


def assemble_record(
    source: ConsumerRecord,
    header: Header,
    config: ValidationConfig = ValidationConfig(),
) -> ValidatedRecord:
    record = copy.deepcopy(source)
    issues: list[Issue] = []
    warnings: list[str] = []
    tl = record.account
    header_date = v.parse_ddmmyyyy(header.date_reported)

    # ---- TL: required presence, codes, normalizations -----------------
    tl_values = {
        "01": tl.reporting_member_code, "02": tl.member_short_name,
        "03": tl.account_number, "04": tl.account_type,
        "05": tl.ownership_indicator, "08": tl.date_opened,
        "12": tl.high_credit, "13": tl.current_balance,
    }
    tl_issues: list[Issue] = v.validate_tl_required_presence(tl_values)

    type_result = v.validate_account_type(tl.account_type)
    tl_issues += type_result.issues
    warnings += type_result.warnings
    tl_issues += v.validate_account_number(
        tl.account_number, tl.account_type, config.account_number_default_min_len
    )
    tl_issues += v.validate_ownership_indicator(tl.ownership_indicator, tl.account_type)

    for tag, value in (("08", tl.date_opened), ("09", tl.date_last_payment),
                       ("10", tl.date_closed), ("11", tl.date_reported)):
        tl_issues += v.validate_date_format(value, "TL", tag)

    tl.date_reported = cf.default_date_reported(tl.date_reported, header.date_reported)

    tl_issues += v.validate_whole_amount(tl.high_credit, "TL", "12", RECORD)
    balance = v.validate_current_balance(tl.current_balance)
    tl_issues += balance.issues
    tl.current_balance = balance.value if balance.ok else tl.current_balance

    tl_issues += v.validate_whole_amount(tl.amount_overdue, "TL", "14", RECORD)
    dpd = v.validate_days_past_due(tl.days_past_due)
    tl_issues += dpd.issues
    if dpd.ok:
        tl.days_past_due = dpd.value
    tl_issues += v.validate_overdue_dpd_consistency(tl.amount_overdue, tl.days_past_due, tl.account_type)
    surviving_26 = v.validate_dpd_asset_classification(tl.days_past_due, tl.asset_classification)
    tl_issues += surviving_26.issues
    tl.asset_classification = surviving_26.value
    if tl.asset_classification is not None:
        tl_issues += v.validate_code(
            tl.asset_classification, v.ASSET_CLASSIFICATIONS, "TL", "26", FIELD, "asset classification code"
        )

    tl_issues += v.validate_old_member_fields(tl.old_reporting_member_code, tl.old_member_short_name)
    tl_issues += v.validate_code(tl.suit_filed_wilful_default, v.SUIT_FILED_CODES, "TL", "21", FIELD, "suit filed / wilful default code")
    tl_issues += v.validate_credit_facility_status(
        tl.credit_facility_status, tl.written_off_total, tl.written_off_principal,
        tl.settlement_amount, tl.ownership_indicator,
    )
    for tag, value in (("41", tl.written_off_total), ("42", tl.written_off_principal), ("43", tl.settlement_amount)):
        tl_issues += v.validate_whole_amount(value, "TL", tag, FIELD)
    tl_issues += v.validate_collateral(tl.value_of_collateral, tl.type_of_collateral)
    tl_issues += v.validate_credit_limit(tl.credit_limit_short, tl.account_type, "36")
    tl_issues += v.validate_credit_limit(tl.credit_limit_long, tl.account_type, "37")
    roi = v.validate_rate_of_interest(tl.rate_of_interest)
    tl_issues += roi.issues
    if roi.ok:
        tl.rate_of_interest = roi.value
    tl_issues += v.validate_repayment_tenure(tl.repayment_tenure)
    tl_issues += v.validate_emi(tl.emi_amount, tl.account_type)
    tl_issues += v.validate_code(tl.payment_frequency, v.PAYMENT_FREQUENCIES, "TL", "44", FIELD, "payment frequency code")
    tl_issues += v.validate_whole_amount(tl.actual_payment_amount, "TL", "45", FIELD, reject_zero=True)
    tl_issues += v.validate_code(tl.occupation_code, v.OCCUPATION_CODES, "TL", "46", FIELD, "occupation code")
    tl_issues += v.validate_income_fields(tl.income, tl.net_gross_indicator, tl.monthly_annual_indicator)
    tl_issues += cf.validate_date_closed_balance(tl.date_closed, tl.current_balance)

    tl_issues = _finalize(tl_issues, config)
    _drop_fields(tl, _TL_ATTRS, tl_issues)
    issues += tl_issues

    # ---- PN ------------------------------------------------------------
    pn = record.name
    name_fields = [pn.name_field1, pn.name_field2, pn.name_field3, pn.name_field4, pn.name_field5]
    pn_issues = v.validate_consumer_name(name_fields)
    pn_issues += v.validate_date_format(pn.date_of_birth, "PN", "07")
    pn_issues += v.validate_dob_presence(pn.date_of_birth, tl.date_opened)
    opened = v.parse_ddmmyyyy(tl.date_opened)
    if pn.gender is None and opened is not None and opened >= v.DOB_REQUIRED_FROM:
        pn_issues.append(Issue(FIELD, "PN", "08", "PN08_GENDER_REQUIRED",
                               "Gender is required for accounts opened on or after 1 May 2005.",
                               configurable_to_record=False))
    pn_issues += v.validate_gender(pn.gender)
    pn_issues = _finalize(pn_issues, config)
    _drop_fields(pn, _PN_ATTRS, pn_issues)
    issues += pn_issues

    # ---- record-level date constraint graph ----------------------------
    base_dates = {
        "HEADER.DATE": header_date,
        "PN.07": v.parse_ddmmyyyy(pn.date_of_birth),
        "TL.08": v.parse_ddmmyyyy(tl.date_opened),
        "TL.09": v.parse_ddmmyyyy(tl.date_last_payment),
        "TL.10": v.parse_ddmmyyyy(tl.date_closed),
        "TL.11": v.parse_ddmmyyyy(tl.date_reported),
    }
    date_issues = _finalize(cf.validate_dates(base_dates), config)
    _drop_fields(tl, {"09": "date_last_payment", "10": "date_closed"}, date_issues)
    _drop_fields(pn, _PN_ATTRS, date_issues)
    issues += date_issues

    # ---- repeatable segments -------------------------------------------
    def clean_instances(instances, spec, validate_one, attrs):
        """Run validate_one per instance; drop SEGMENT-failed instances and
        instances beyond the spec's per-record cap."""
        kept = []
        for idx, instance in enumerate(instances):
            if idx >= spec.max_per_record:
                issues.append(Issue(
                    SEGMENT, spec.name, None, f"{spec.name}_MAX_EXCEEDED",
                    f"A record allows at most {spec.max_per_record} {spec.name} entries; extra entries were dropped.",
                ))
                continue
            instance_issues = _finalize(validate_one(instance), config)
            _drop_fields(instance, attrs, instance_issues)
            issues.extend(instance_issues)
            has_record = any(i.severity is RECORD for i in instance_issues)
            has_segment = any(i.severity is SEGMENT for i in instance_issues)
            if has_segment and not has_record:
                continue  # drop the instance; the record survives
            kept.append(instance)
        return kept

    # ID — unique types, per-type number formats, date rules
    seen_id_types: set[str] = set()

    def validate_id(instance) -> list[Issue]:
        out = v.validate_id_type(instance.id_type)
        if not out and instance.id_type in seen_id_types:
            out.append(Issue(SEGMENT, "ID", "01", "ID01_DUPLICATE_TYPE",
                             f"ID type {instance.id_type} appears more than once; types must be unique within a record."))
        elif instance.id_type:
            seen_id_types.add(instance.id_type)
        out += v.validate_id_number(instance.id_type, instance.id_number)
        out += v.validate_date_format(instance.issue_date, "ID", "03")
        out += v.validate_date_format(instance.expiration_date, "ID", "04")
        out += cf.validate_dates({
            **base_dates,
            "ID.03": v.parse_ddmmyyyy(instance.issue_date),
            "ID.04": v.parse_ddmmyyyy(instance.expiration_date),
        })
        return out

    record.ids = clean_instances(record.ids, ID_SPEC, validate_id, _ID_ATTRS)

    # PT — number validation normalizes; type defaults
    def validate_pt(instance) -> list[Issue]:
        result = v.validate_telephone_number(instance.telephone_number, instance.telephone_type)
        if result.ok:
            instance.telephone_number = result.value
        instance.telephone_type = v.validate_telephone_type(instance.telephone_type).value
        return result.issues + v.validate_telephone_extension(instance.telephone_extension)

    record.telephones = clean_instances(record.telephones, PT_SPEC, validate_pt, _PT_ATTRS)

    # EC
    record.emails = clean_instances(
        record.emails, EC_SPEC, lambda e: v.validate_email(e.email_id), {}
    )

    # PA — state/PIN required for accounts opened on/after 01-Jun-2006
    pa_required_context = opened is not None and opened >= v.STATE_PIN_REQUIRED_FROM

    def validate_pa(instance) -> list[Issue]:
        out = v.validate_address_line1(instance.line1)
        out += v.validate_state_code(instance.state_code, pa_required_context)
        pin = v.validate_pin_code(instance.pin_code, instance.state_code, pa_required_context)
        out += pin.issues
        if pin.ok:
            instance.pin_code = pin.value
        instance.address_category = v.validate_address_category(instance.address_category).value
        out += v.validate_residence_code(instance.residence_code)
        return out

    record.addresses = clean_instances(record.addresses, PA_SPEC, validate_pa, _PA_ATTRS)
    if not record.addresses:
        issues.append(Issue(RECORD, "PA", None, "PA_NONE_VALID",
                            "Every record needs at least one valid address."))

    # TH — day normalization, uniqueness, per-entry rules, cap
    seen_months: set[str] = set()

    def validate_th(instance) -> list[Issue]:
        instance.history_date = v.normalize_history_date(instance.history_date)
        out: list[Issue] = []
        if instance.history_date in seen_months:
            out.append(Issue(
                SEGMENT, "TH", "01", "TH01_DUPLICATE_DATE",
                "This history month appears more than once for the account; each month may be reported only once."))
        elif instance.history_date:
            seen_months.add(instance.history_date)
        out += v.validate_date_format(instance.history_date, "TH", "01")
        out += v.validate_history_classification(instance.asset_classification_or_ndpd)
        out += v.validate_whole_amount(instance.amount_overdue, "TH", "03", SEGMENT)
        # TH tag 04 is a When-Available field with RECORD-level failure —
        # unusual but exactly what the spec says; do not "fix" to SEGMENT.
        out += v.validate_whole_amount(instance.high_credit, "TH", "04", RECORD)
        out += v.validate_history_limits(instance.credit_limit, instance.cash_limit, tl.account_type)
        balance = v.validate_current_balance(instance.current_balance, segment="TH", field_tag="07")
        if balance.ok:
            instance.current_balance = balance.value
        out += balance.issues
        if instance.current_balance is None:
            out.append(Issue(SEGMENT, "TH", "07", "TH07_REQUIRED", "Each history entry needs a current balance."))
        out += v.validate_date_format(instance.date_last_payment, "TH", "08")
        out += v.validate_whole_amount(instance.actual_payment_amount, "TH", "09", FIELD, reject_zero=True)
        out += cf.validate_dates({
            **base_dates,
            "TH.01": v.parse_ddmmyyyy(instance.history_date),
            "TH.08": v.parse_ddmmyyyy(instance.date_last_payment),
        })
        return out

    record.history = clean_instances(record.history, TH_SPEC, validate_th, _TH_ATTRS)

    # ---- conditional segment requirements (spec 3.3 / 3.4) --------------
    surviving_types = {i.id_type for i in record.ids}
    single_word = _name_is_single_word(name_fields)
    if single_word and not (surviving_types & ID_TYPES_FOR_SINGLE_WORD_NAME):
        issues.append(Issue(RECORD, "ID", None, "ID_REQUIRED_SINGLE_WORD_NAME",
                            "A single-word consumer name requires a PAN, passport or UID identification entry."))
    if (
        opened is not None
        and opened >= v.ID_OR_PHONE_REQUIRED_FROM
        and not record.telephones
        and not (surviving_types & ID_TYPES_REPLACING_PHONE)
    ):
        issues.append(Issue(RECORD, "ID", None, "ID_OR_PHONE_REQUIRED",
                            "Accounts opened on or after 1 June 2007 need a valid telephone or a PAN/passport/voter ID/driver's license/UID entry."))

    return ValidatedRecord(record=record, issues=issues, warnings=warnings)


def _name_is_single_word(name_fields: list[str | None]) -> bool:
    """True when the borrower's own name is one word (including the
    'AMIT S/O SUNIL' form, where the extra words are the relative's name)."""
    full = " ".join(p.strip() for p in name_fields if p and p.strip())
    if not full:
        return False
    if v._RELATIONSHIP_MARKER.search(full):
        return True
    return len(full.split()) == 1


@dataclass
class BatchResult:
    header_issues: list[Issue]
    header: Header                  # normalized (authentication method reset)
    records: list[ValidatedRecord] = field(default_factory=list)

    @property
    def file_rejected(self) -> bool:
        return bool(self.header_issues)

    def accepted_records(self) -> list[ValidatedRecord]:
        return [r for r in self.records if not r.rejected]


def assemble_batch(
    records: list[ConsumerRecord],
    header: Header,
    config: ValidationConfig = ValidationConfig(),
    today: date | None = None,
) -> BatchResult:
    header_values = {
        "reporting_member_id": header.reporting_member_id,
        "member_short_name": header.member_short_name,
        "date_reported": header.date_reported,
        "reporting_password": header.reporting_password,
        "authentication_method": header.authentication_method,
    }
    header_result = v.validate_header(header_values, today or date.today())
    normalized_header = copy.deepcopy(header)
    normalized_header.authentication_method = header_result.value
    return BatchResult(
        header_issues=header_result.issues,
        header=normalized_header,
        records=[assemble_record(r, normalized_header, config) for r in records],
    )
