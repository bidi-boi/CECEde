"""Step 7: record/file-level TUDF serialization on top of the generic codec."""

from datetime import datetime

from cecede.consumer import serialize as ser
from cecede.consumer.assemble import assemble_record
from cecede.consumer.segments import ES_END_CHARACTERS
from cecede.tests.test_consumer_record_assembly import make_header, make_record


def cleaned_record():
    result = assemble_record(make_record(), make_header())
    assert not result.rejected
    return result.record


class TestRecordSerialization:
    def test_segments_appear_in_mandatory_order(self):
        data = ser.serialize_record(cleaned_record())
        text = data.decode("ascii")
        markers = ["PN03N01", "ID03I01", "PT03T01", "EC03C01", "PA03A01", "TL04T001", "TH03H01", "ES02"]
        positions = [text.find(m) for m in markers]
        assert all(p >= 0 for p in positions), dict(zip(markers, positions))
        assert positions == sorted(positions)

    def test_record_ends_with_es_segment(self):
        data = ser.serialize_record(cleaned_record())
        assert data.endswith(("ES02" + ES_END_CHARACTERS).encode())

    def test_repeated_segments_get_sequential_tags(self):
        record = cleaned_record()
        record.addresses = record.addresses * 2
        text = ser.serialize_record(record).decode("ascii")
        assert "PA03A01" in text and "PA03A02" in text

    def test_normalized_balance_serializes_with_trailing_sign(self):
        text = ser.serialize_record(cleaned_record()).decode("ascii")
        assert "1307250000+" in text  # tag 13, length 07, value 250000+


class TestFileEnvelope:
    def test_header_at_start_trailer_at_end(self):
        record = cleaned_record()
        data = ser.serialize_file(make_header(), [record, record])
        assert data.startswith(b"TUDF12")
        assert data.endswith(b"TRLR")

    def test_header_is_exactly_146_bytes(self):
        assert len(ser.serialize_header(make_header())) == 146

    def test_header_layout_spot_check(self):
        header = ser.serialize_header(make_header()).decode("ascii")
        assert header[0:4] == "TUDF"
        assert header[4:6] == "12"
        assert header[6:36] == "MEMBER01".ljust(30)
        assert header[36:52] == "TESTBANK".ljust(16)
        assert header[54:62] == "30062026"
        assert header[92] == "L"
        assert header[93:98] == "00000"

    def test_empty_batch_is_header_plus_trailer(self):
        data = ser.serialize_file(make_header(), [])
        assert len(data) == 146 + 4


class TestEmitFilename:
    def test_naming_convention(self):
        when = datetime(2026, 7, 6, 15, 30, 45)
        assert ser.emit_filename("MEMBER01", when) == "MEMBER01-06072026-153045.txt"

    def test_encrypted_extension(self):
        when = datetime(2026, 7, 6, 15, 30, 45)
        assert ser.emit_filename(" MEMBER01 ", when, encrypted=True) == "MEMBER01-06072026-153045.gpg"
