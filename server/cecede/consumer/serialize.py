"""TUDF byte serialization for validated consumer records (spec Sections 2 + 4).

Feeds the generic codec with the Section 3 segment specs. Serialize only
records that came out of ``assemble_record`` non-rejected — the codec pads
and frames, it does not re-validate.
"""

from __future__ import annotations

from datetime import datetime

from cecede.consumer.segments import (
    EC_SPEC,
    ES_SPEC,
    HEADER_SPEC,
    ID_SPEC,
    PA_SPEC,
    PN_SPEC,
    PT_SPEC,
    TH_SPEC,
    TL_SPEC,
    TRAILER_SPEC,
    ConsumerRecord,
    Header,
)
from cecede.core.tlv_codec import (
    SegmentSpec,
    encode_fixed_segment,
    encode_tlv_segment,
)

HEADER_VERSION = "12"


def _values(instance, spec: SegmentSpec) -> dict[str, str | None]:
    return {f.name: getattr(instance, f.name) for f in spec.fields if f.name != "segment_tag"}


def serialize_header(header: Header) -> bytes:
    return encode_fixed_segment(
        HEADER_SPEC,
        {
            "segment_tag": "TUDF",
            "version": HEADER_VERSION,
            "reporting_member_id": header.reporting_member_id,
            "member_short_name": header.member_short_name,
            "cycle_id": header.cycle_id,
            "date_reported": header.date_reported,
            "reporting_password": header.reporting_password,
            "authentication_method": header.authentication_method or "L",
            # reserved, zero-filled per spec 3.1 (P-typed, so passed explicitly)
            "future_use": header.future_use or "00000",
            "member_data": header.member_data,
        },
    )


def serialize_record(record: ConsumerRecord) -> bytes:
    """One borrower-account-role, segments in the mandatory PN..ES order."""
    out = encode_tlv_segment(PN_SPEC, _values(record.name, PN_SPEC))
    for i, instance in enumerate(record.ids, start=1):
        out += encode_tlv_segment(ID_SPEC, _values(instance, ID_SPEC), instance_index=i)
    for i, instance in enumerate(record.telephones, start=1):
        out += encode_tlv_segment(PT_SPEC, _values(instance, PT_SPEC), instance_index=i)
    for i, instance in enumerate(record.emails, start=1):
        out += encode_tlv_segment(EC_SPEC, _values(instance, EC_SPEC), instance_index=i)
    for i, instance in enumerate(record.addresses, start=1):
        out += encode_tlv_segment(PA_SPEC, _values(instance, PA_SPEC), instance_index=i)
    out += encode_tlv_segment(TL_SPEC, _values(record.account, TL_SPEC))
    for i, instance in enumerate(record.history, start=1):
        out += encode_tlv_segment(TH_SPEC, _values(instance, TH_SPEC), instance_index=i)
    out += encode_fixed_segment(ES_SPEC, {"end_segment": ES_SPEC.tag_value_literal})
    return out


def serialize_file(header: Header, records: list[ConsumerRecord]) -> bytes:
    """One complete medium: exactly one TUDF header, records, one TRLR trailer."""
    out = serialize_header(header)
    for record in records:
        out += serialize_record(record)
    out += encode_fixed_segment(TRAILER_SPEC, {"trailer_segment": "TRLR"})
    return out


def emit_filename(reporting_member_id: str, when: datetime, encrypted: bool = False) -> str:
    """Output naming convention: <REPORTING MEMBER ID>-<DDMMYYYY>-<HHMMSS>.txt
    (.gpg when encrypted; the encryption itself is out of Phase 1 scope)."""
    extension = "gpg" if encrypted else "txt"
    return f"{reporting_member_id.strip()}-{when:%d%m%Y}-{when:%H%M%S}.{extension}"
