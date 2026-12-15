"""End-to-end validation pipeline for a commercial submission, to date.

Composes what Phase 2 has built so far, in pre-flight -> per-segment order:

1. framing: split/decode via the delimited codec — a framing error (bad
   terminator, unknown identifier, more fields than the schema) rejects the
   file outright and short-circuits everything else;
2. envelope pre-flight: Table 2 sequencing + the TS count cross-check;
3. per-segment field rules: the DDMMYYYY date rule over every Date-typed
   field, the confirmed catalogues (8.2-8.7, 8.9-8.12), PAN format;
4. clusters: wilful default, suit filed, Annexure B, Annexure D (the
   borrower's Legal Constitution carried across to its RS sub-segments),
   the RS/GS Entity-vs-Individual requirement branch and the six-way ID
   mutual-requirement clusters.

Validators for unread catalogues are NotImplementedError stubs and are
deliberately NOT wired here: for those fields, no finding means "not
checked yet", never "valid". Still deferred: unconditional
missing-Required enforcement, so a sparse file can pass with no findings
(the Annex VI score in dqi.py is what shows it up). The CLI drives this
module for both .txt submissions and ingested workbooks.
"""

from __future__ import annotations

from cecede.commercial import clusters, sequencing
from cecede.commercial import validators as v
from cecede.commercial.segments import GS_SPEC, RS_SPEC, SEGMENT_SPECS
from cecede.core import delimited_codec as codec
from cecede.core.severity import Issue, Severity


def validate_file(data: bytes | str) -> list[Issue]:
    """Validate one whole submission; issues in file order, envelope first."""
    try:
        decoded = codec.decode_file(data, SEGMENT_SPECS)
    except codec.DelimitedCodecError as exc:
        return [Issue(Severity.RECORD, "FILE", None, "FILE_UNPARSEABLE", str(exc))]
    return validate_stream(decoded)


def validate_stream(decoded: list[tuple[str, dict[str, str | None]]]) -> list[Issue]:
    """Steps 2-4 over an already-decoded (identifier, values) stream: the
    shape ``decode_file`` yields and ``ingest.flatten`` builds, so a
    workbook is validated directly rather than through an encode that would
    refuse the very over-length values the date rule exists to report."""
    issues = sequencing.validate_sequence([identifier for identifier, _ in decoded])
    issues += sequencing.validate_ts_counts(decoded)

    legal_constitution: str | None = None
    for identifier, values in decoded:
        spec = SEGMENT_SPECS[identifier]
        issues += v.validate_segment_dates(spec, values)
        if identifier == "BS":
            legal_constitution = values["legal_constitution"]
            issues += v.validate_legal_constitution(values["legal_constitution"])
            issues += v.validate_business_category(values["business_category"])
            issues += v.validate_industry_type(values["business_industry_type"])
            issues += v.validate_pan(values["pan"])
        elif identifier == "AS":
            issues += v.validate_location_type(values["location_type"])
            issues += v.validate_state_ut(values["state_ut"])
        elif identifier == "RS":
            issues += v.validate_relationship_type(values["relationship"])
            issues += v.validate_business_category(
                values["business_category"], "RS", RS_SPEC.field_number("business_category")
            )
            issues += v.validate_industry_type(
                values["business_industry_type"], "RS", RS_SPEC.field_number("business_industry_type")
            )
            issues += v.validate_pan(values["pan"], "RS", RS_SPEC.field_number("pan"))
            issues += v.validate_state_ut(
                values["state_ut"], "RS", RS_SPEC.field_number("state_ut")
            )
            issues += clusters.validate_annexure_d(
                legal_constitution, values["relationship"]
            )
            issues += clusters.validate_rs_type_branch(values)
            issues += clusters.validate_rs_id_cluster(values)
        elif identifier == "GS":
            issues += v.validate_business_category(
                values["business_category"], "GS", GS_SPEC.field_number("business_category")
            )
            issues += v.validate_industry_type(
                values["business_industry_type"], "GS", GS_SPEC.field_number("business_industry_type")
            )
            issues += v.validate_pan(values["pan"], "GS", GS_SPEC.field_number("pan"))
            issues += v.validate_state_ut(
                values["state_ut"], "GS", GS_SPEC.field_number("state_ut")
            )
            issues += clusters.validate_gs_type_branch(values)
            issues += clusters.validate_gs_id_cluster(values)
        elif identifier == "CR":
            issues += v.validate_credit_type(values["credit_type"])
            issues += v.validate_asset_classification_dpd(
                values["asset_classification_dpd"]
            )
            issues += v.validate_account_status(values["account_status"])
            issues += v.validate_suit_filed_status(values["suit_filed_status"])
            issues += clusters.validate_wilful_default_cluster(values)
            issues += clusters.validate_suit_filed_cluster(values)
            issues += clusters.validate_annexure_b(values)
    return issues
