"""Commercial Excel ingestion: mapping configs, grouping, the RS date-gate.

The closing round-trip class is the double-duty fixture from the build
brief: a hand-constructed multi-sheet workbook whose ingested-and-flattened
output must equal the decoded golden sample in content, field for field.
The sample's dirt (shifted fields in RS/CR/GS rows, 9-character dates) is
transcribed into the workbook exactly where it decoded — described plainly,
left for the ordinary validators, never special-cased.
"""

from datetime import date
from pathlib import Path

import pytest
import yaml
from openpyxl import Workbook

from cecede.commercial import ingest
from cecede.commercial import sequencing
from cecede.commercial.ingest import (
    Borrower,
    CreditFacility,
    IngestError,
    cell_to_str,
    flatten,
    ingest_workbook,
    load_mapping_config,
    parse_target,
    validate_rs_presence,
)
from cecede.commercial.segments import SEGMENT_SPECS
from cecede.core import delimited_codec as codec
from cecede.core.severity import Severity

SAMPLE = Path(__file__).resolve().parents[4] / "fixtures" / "commercial_sample.txt"


def write_workbook(path, sheets):
    """sheets: {sheet name: (headers, [row dicts keyed by header])}."""
    book = Workbook()
    book.remove(book.active)
    for name, (headers, rows) in sheets.items():
        ws = book.create_sheet(title=name)
        ws.append(headers)
        for row in rows:
            ws.append([row.get(h) for h in headers])
    book.save(path)
    return path


def load_config(tmp_path, mapping):
    path = tmp_path / "mapping.yaml"
    path.write_text(yaml.safe_dump(mapping), encoding="utf-8")
    return load_mapping_config(path)


def ingest_sheets(tmp_path, mapping, sheets):
    config = load_config(tmp_path, mapping)
    book = write_workbook(tmp_path / "book.xlsx", sheets)
    return ingest_workbook(book, config)


class TestParseTarget:
    def test_field_numbers_are_spec_table_positions(self):
        target = parse_target("BS.04")
        assert (target.segment, target.field_number, target.name) == ("BS", 4, "borrower_name")
        assert parse_target("CR.02").name == "account_number"
        assert parse_target("GS.08").name == "full_name"
        assert parse_target("SS.02").name == "value_of_security"

    def test_date_fields_are_recognized(self):
        assert parse_target("RS.13").is_date          # date_of_birth
        assert parse_target("CR.04").is_date          # sanction_date
        assert parse_target("CD.02").is_date          # date_of_dishonour
        assert not parse_target("BS.04").is_date

    @pytest.mark.parametrize("bad", [
        "BS.01",     # field 1 is the segment identifier
        "BS.00",
        "BS.28",     # BS has 27 fields
        "BS.4",      # strict two-digit numbers
        "bs.04",
        "XX.02",
        "BS04",
        "HD.02",     # header values belong in the config's header block
        "TS.02",     # TS is computed
        "AS.15",     # future_use — reserved, must be blank
        "SS.07",     # filler — reserved, must be blank
    ])
    def test_invalid_targets_fail_fast(self, bad):
        with pytest.raises(IngestError):
            parse_target(bad)


class TestCellConversion:
    def test_numbers_do_not_grow_decimal_tails(self):
        assert cell_to_str(500000.0) == "500000"
        assert cell_to_str(123456789) == "123456789"
        assert cell_to_str(14.5) == "14.5"

    def test_dates_normalize_to_ddmmyyyy(self):
        assert cell_to_str(date(2019, 8, 5), is_date=True) == "05082019"
        assert cell_to_str("05/08/2019", is_date=True) == "05082019"
        assert cell_to_str("2019-08-05", is_date=True) == "05082019"
        assert cell_to_str("05082019", is_date=True) == "05082019"

    def test_sample_style_nine_char_dates_pass_through_verbatim(self):
        # The golden sample's dates ("010145443") are over-length dirt; they
        # must reach the validators untouched, not get "fixed" or dropped.
        assert cell_to_str("010145443", is_date=True) == "010145443"

    def test_blanks_become_none(self):
        assert cell_to_str(None) is None
        assert cell_to_str("   ") is None


def minimal_mapping(**sheets):
    return {"sheets": sheets or {
        "Borrower": {"key": "Borrower Ref", "columns": {"Legal Name": "BS.04"}},
    }}


class TestConfigLoad:
    def test_happy_path(self, tmp_path):
        config = load_config(tmp_path, {
            "header": {"member_id": "NBFC00001", "information_type": "01"},
            "sheets": {
                "Borrower": {"key": "Borrower Ref", "columns": {"Legal Name": "BS.04"}},
                "Loans": {"key": "Borrower Ref",
                          "columns": {"Loan Account No": "CR.02"}},
                "Guarantors": {"key": "Loan Account No",
                               "columns": {"Guarantor Name": "GS.08"}},
            },
        })
        assert set(config.by_segment) == {"BS", "CR", "GS"}
        assert config.by_segment["GS"].name == "Guarantors"
        assert config.header == {"member_id": "NBFC00001", "information_type": "01"}

    def test_header_dates_coerce_to_ddmmyyyy(self, tmp_path):
        config = load_config(tmp_path, {
            "header": {"date_of_creation_and_certification": date(2026, 3, 28)},
            "sheets": {"Borrower": {"key": "Ref", "columns": {"Name": "BS.04"}}},
        })
        assert config.header["date_of_creation_and_certification"] == "28032026"

    @pytest.mark.parametrize("mapping,fragment", [
        ({}, "sheets"),
        ({"sheets": {"Borrower": {"columns": {"Name": "BS.04"}}}}, "key"),
        ({"sheets": {"Borrower": {"key": "Ref"}}}, "columns"),
        ({"sheets": {"Borrower": {"key": "Ref",
                                  "columns": {"Name": "BS.04", "Addr": "AS.04"}}}},
         "multiple segments"),
        ({"sheets": {"B1": {"key": "Ref", "columns": {"Name": "BS.04"}},
                     "B2": {"key": "Ref", "columns": {"Short": "BS.05"}}}},
         "one sheet per segment"),
        ({"sheets": {"Address": {"key": "Ref", "columns": {"Addr": "AS.04"}}}},
         "Borrower (BS) sheet is required"),
        ({"sheets": {"Borrower": {"key": "Ref", "columns": {"Name": "BS.04"}},
                     "Guarantor": {"key": "Loan", "columns": {"Name2": "GS.08"}}}},
         "Credit Facility (CR) sheet"),
        ({"sheets": {"Borrower": {"key": "Ref", "columns": {"Name": "BS.04"}},
                     "Loans": {"key": "Ref", "columns": {"Sanction": "CR.04"}},
                     "Guarantor": {"key": "Loan", "columns": {"Name2": "GS.08"}}}},
         "CR.02"),
        ({"header": {"nonsense_field": "x"},
          "sheets": {"Borrower": {"key": "Ref", "columns": {"Name": "BS.04"}}}},
         "nonsense_field"),
        ({"header": {"segment_identifier": "HD"},
          "sheets": {"Borrower": {"key": "Ref", "columns": {"Name": "BS.04"}}}},
         "segment_identifier"),
    ])
    def test_bad_configs_fail_fast(self, tmp_path, mapping, fragment):
        with pytest.raises(IngestError, match=None) as exc:
            load_config(tmp_path, mapping)
        assert fragment in str(exc.value).replace("\n", " ")

    def test_workbook_missing_sheet_or_column(self, tmp_path):
        config = load_config(tmp_path, minimal_mapping())
        book = write_workbook(tmp_path / "a.xlsx", {
            "Wrong Name": (["Borrower Ref", "Legal Name"], []),
        })
        with pytest.raises(IngestError, match="not found in the workbook"):
            ingest_workbook(book, config)
        book = write_workbook(tmp_path / "b.xlsx", {
            "Borrower": (["Borrower Ref", "Wrong Column"], []),
        })
        with pytest.raises(IngestError, match="missing mapped column"):
            ingest_workbook(book, config)


FULL_MAPPING = {
    "header": {"member_id": "NBFC00001", "information_type": "01"},
    "sheets": {
        "Borrower": {"key": "Borrower Ref", "columns": {"Legal Name": "BS.04"}},
        "Address": {"key": "Borrower Ref", "columns": {"Address": "AS.04"}},
        "Relationship": {"key": "Borrower Ref", "columns": {"Name": "RS.09"}},
        "Facility": {"key": "Borrower Ref", "columns": {
            "Loan Account No": "CR.02", "Sanctioned On": "CR.04", "Product": "CR.07"}},
        "Guarantor": {"key": "Loan Account No", "columns": {"Guarantor Name": "GS.08"}},
        "Security": {"key": "Loan Account No", "columns": {"Value": "SS.02"}},
        "Dishonour": {"key": "Loan Account No", "columns": {
            "Dishonoured On": "CD.02", "Cheque Amount": "CD.03", "Cheque No": "CD.04"}},
    },
}

FULL_SHEETS = {
    "Borrower": (["Borrower Ref", "Legal Name"],
                 [{"Borrower Ref": "B1", "Legal Name": "ALPHA TRADERS"},
                  {"Borrower Ref": "B2", "Legal Name": "BETA MILLS"}]),
    "Address": (["Borrower Ref", "Address"],
                [{"Borrower Ref": "B1", "Address": "1 MG ROAD"},
                 {"Borrower Ref": "B2", "Address": "9 MILL LANE"}]),
    "Relationship": (["Borrower Ref", "Name"],
                     [{"Borrower Ref": "B1", "Name": "ANITA"},
                      {"Borrower Ref": "B2", "Name": "BALAN"}]),
    "Facility": (["Borrower Ref", "Loan Account No", "Sanctioned On", "Product"],
                 [{"Borrower Ref": "B1", "Loan Account No": "ACC1",
                   "Sanctioned On": "05082019", "Product": "9002"},
                  {"Borrower Ref": "B1", "Loan Account No": "ACC2",
                   "Sanctioned On": "10012020", "Product": "9002"},
                  {"Borrower Ref": "B2", "Loan Account No": "ACC3",
                   "Sanctioned On": "01032017", "Product": "9002"}]),
    "Guarantor": (["Loan Account No", "Guarantor Name"],
                  [{"Loan Account No": "ACC1", "Guarantor Name": "GURU ONE"},
                   {"Loan Account No": "ACC2", "Guarantor Name": "GURU TWO"},
                   {"Loan Account No": "ACC2", "Guarantor Name": "GURU THREE"}]),
    "Security": (["Loan Account No", "Value"],
                 [{"Loan Account No": "ACC1", "Value": "500000"}]),
    "Dishonour": (["Loan Account No", "Dishonoured On", "Cheque Amount", "Cheque No"],
                  [{"Loan Account No": "ACC2", "Dishonoured On": "15052024",
                    "Cheque Amount": "25000", "Cheque No": "77001"}]),
}


def deep_copy_sheets(sheets):
    return {name: (list(headers), [dict(r) for r in rows])
            for name, (headers, rows) in sheets.items()}


class TestGrouping:
    def test_corrected_nesting(self, tmp_path):
        sub = ingest_sheets(tmp_path, FULL_MAPPING, FULL_SHEETS)
        assert sub.issues == []
        assert [b.values["borrower_name"] for b in sub.borrowers] == [
            "ALPHA TRADERS", "BETA MILLS"]
        b1, b2 = sub.borrowers
        assert [a["address_line1"] for a in b1.addresses] == ["1 MG ROAD"]
        assert [r["full_name"] for r in b1.relationships] == ["ANITA"]
        assert [f.values["account_number"] for f in b1.facilities] == ["ACC1", "ACC2"]
        assert [f.values["account_number"] for f in b2.facilities] == ["ACC3"]

    def test_guarantors_scope_to_the_facility_not_the_borrower(self, tmp_path):
        # The corrected structural model: GS/SS/CD nest under CR. Both
        # facilities belong to the same borrower, so a borrower-scoped join
        # would pool these rows; the facility-scoped join must not.
        sub = ingest_sheets(tmp_path, FULL_MAPPING, FULL_SHEETS)
        acc1, acc2 = sub.borrowers[0].facilities
        assert [g["full_name"] for g in acc1.guarantors] == ["GURU ONE"]
        assert [g["full_name"] for g in acc2.guarantors] == ["GURU TWO", "GURU THREE"]
        assert [s["value_of_security"] for s in acc1.securities] == ["500000"]
        assert acc2.securities == []

    def test_dishonour_rows_ingest(self, tmp_path):
        # CD has zero coverage in the golden sample; this path is built and
        # exercised from the spec text alone.
        sub = ingest_sheets(tmp_path, FULL_MAPPING, FULL_SHEETS)
        acc1, acc2 = sub.borrowers[0].facilities
        assert acc1.dishonours == []
        (cd,) = acc2.dishonours
        assert cd["segment_identifier"] == "CD"
        assert cd["date_of_dishonour"] == "15052024"
        assert cd["amount"] == "25000"
        assert cd["instrument_cheque_number"] == "77001"
        assert cd["reason_for_dishonour"] is None

    def test_unmapped_fields_default_to_none(self, tmp_path):
        sub = ingest_sheets(tmp_path, FULL_MAPPING, FULL_SHEETS)
        bs = sub.borrowers[0].values
        assert set(bs) == {f.name for f in SEGMENT_SPECS["BS"].fields}
        assert bs["segment_identifier"] == "BS"
        assert bs["member_branch_code"] is None

    def test_fully_blank_rows_are_skipped_silently(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Borrower"][1].append({"Borrower Ref": None, "Legal Name": None})
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        assert len(sub.borrowers) == 2
        assert sub.issues == []


class TestGroupingIntegrity:
    def test_duplicate_borrower_ref_keeps_both_and_flags(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Borrower"][1].append({"Borrower Ref": "B1", "Legal Name": "ALPHA COPY"})
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        assert [b.values["borrower_name"] for b in sub.borrowers] == [
            "ALPHA TRADERS", "BETA MILLS", "ALPHA COPY"]
        # children joined to the first occurrence, never the duplicate
        assert len(sub.borrowers[0].facilities) == 2
        assert sub.borrowers[2].facilities == []
        (issue,) = [i for i in sub.issues if i.code == "BS_DUPLICATE_REF"]
        assert issue.severity is Severity.RECORD
        assert "'B1'" in issue.message

    def test_duplicate_account_number_keeps_both_and_flags(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Facility"][1][1]["Loan Account No"] = "ACC1"   # ACC2 -> ACC1 clash
        for row in sheets["Guarantor"][1]:
            row["Loan Account No"] = "ACC1"
        sheets["Dishonour"][1][0]["Loan Account No"] = "ACC1"
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        b1 = sub.borrowers[0]
        assert len(b1.facilities) == 2                          # both rows kept
        first, second = b1.facilities
        # every ACC1 child lands on the first occurrence, deterministically
        assert [g["full_name"] for g in first.guarantors] == [
            "GURU ONE", "GURU TWO", "GURU THREE"]
        assert second.guarantors == []
        assert len(first.dishonours) == 1
        (issue,) = [i for i in sub.issues if i.code == "CR_DUPLICATE_ACCOUNT_NUMBER"]
        assert issue.severity is Severity.RECORD

    def test_orphan_and_blank_child_rows_drop_loudly(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Address"][1].append({"Borrower Ref": "B9", "Address": "NOWHERE"})
        sheets["Address"][1].append({"Borrower Ref": None, "Address": "NO REF"})
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        assert len(sub.borrowers[0].addresses) == 1
        assert len(sub.borrowers[1].addresses) == 1
        codes = [i.code for i in sub.issues]
        assert codes.count("AS_ORPHAN_ROW") == 1
        assert codes.count("AS_ROW_WITHOUT_REF") == 1
        assert all(i.severity is Severity.SEGMENT for i in sub.issues)

    def test_borrower_row_without_ref_is_kept_and_flagged(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Borrower"][1].append({"Borrower Ref": None, "Legal Name": "NAMELESS"})
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        assert sub.borrowers[2].values["borrower_name"] == "NAMELESS"
        (issue,) = [i for i in sub.issues if i.code == "BS_ROW_WITHOUT_REF"]
        assert issue.severity is Severity.RECORD

    def test_orphan_facility_row_drops_and_orphans_its_children(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Facility"][1][0]["Borrower Ref"] = "B9"         # ACC1 orphaned
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        assert [f.values["account_number"] for f in sub.borrowers[0].facilities] == ["ACC2"]
        codes = [i.code for i in sub.issues]
        assert "CR_ORPHAN_ROW" in codes
        # ACC1's guarantor and security can no longer attach — loud, not lost
        assert "GS_ORPHAN_ROW" in codes
        assert "SS_ORPHAN_ROW" in codes

    def test_facility_without_account_number_flags_when_children_exist(self, tmp_path):
        sheets = deep_copy_sheets(FULL_SHEETS)
        sheets["Facility"][1][2]["Loan Account No"] = None      # ACC3, childless
        sub = ingest_sheets(tmp_path, FULL_MAPPING, sheets)
        assert len(sub.borrowers[1].facilities) == 1            # still attached
        codes = [i.code for i in sub.issues]
        assert "CR_ROW_WITHOUT_ACCOUNT_NUMBER" in codes


def facility(account, sanctioned, credit_type="9002"):
    return CreditFacility(values={
        "account_number": account,
        "sanction_date": sanctioned,
        "credit_type": credit_type,
    })


def borrower(facilities, relationships=()):
    return Borrower(
        values={"segment_identifier": "BS", "borrower_name": "TESTCO"},
        relationships=[dict(r) for r in relationships],
        facilities=list(facilities),
    )


class TestRsDateGate:
    def test_post_mandate_facility_without_rs_is_a_record_issue(self):
        (issue,) = validate_rs_presence([borrower([facility("A1", "05082019")])])
        assert issue.severity is Severity.RECORD
        assert issue.code == "RS_REQUIRED_MISSING"
        assert "'A1'" in issue.message

    def test_mandate_starts_on_1_july_2018_inclusive(self):
        # RBI Master Directions 16(6): mandatory for accounts opened ON or
        # after July 01, 2018 — the boundary day itself triggers.
        assert len(validate_rs_presence([borrower([facility("A1", "01072018")])])) == 1
        assert validate_rs_presence([borrower([facility("A1", "30062018")])]) == []

    def test_credit_type_9026_is_exempt(self):
        assert validate_rs_presence(
            [borrower([facility("A1", "05082019", credit_type="9026")])]
        ) == []
        # ...but a 9026 trade does not shield the borrower's other facilities
        issues = validate_rs_presence([borrower([
            facility("A1", "05082019", credit_type="9026"),
            facility("A2", "05082019"),
        ])])
        assert len(issues) == 1
        assert "'A2'" in issues[0].message

    def test_unparseable_sanction_date_cannot_trigger_the_gate(self):
        # The sample's 9-char dates: the malformed date is its own finding
        # elsewhere — no speculative RS-missing issue stacked on top.
        assert validate_rs_presence([borrower([facility("A1", "010145443")])]) == []
        assert validate_rs_presence([borrower([facility("A1", None)])]) == []
        assert validate_rs_presence([borrower([facility("A1", "32072018")])]) == []

    def test_present_rs_satisfies_the_gate(self):
        assert validate_rs_presence([borrower(
            [facility("A1", "05082019")],
            relationships=[{"full_name": "ANITA"}],
        )]) == []

    def test_one_issue_per_borrower_even_with_many_triggers(self):
        issues = validate_rs_presence([borrower([
            facility("A1", "05082019"), facility("A2", "06082019"),
        ])])
        assert len(issues) == 1


class TestFlatten:
    def test_full_file_stream_in_table_2_order(self, tmp_path):
        sub = ingest_sheets(tmp_path, FULL_MAPPING, FULL_SHEETS)
        stream = flatten(sub)
        identifiers = [identifier for identifier, _ in stream]
        assert identifiers == [
            "HD",
            "BS", "AS", "RS", "CR", "GS", "SS", "CR", "GS", "GS", "CD",
            "BS", "AS", "RS", "CR",
            "TS",
        ]
        hd = stream[0][1]
        assert hd["member_id"] == "NBFC00001"
        assert hd["information_type"] == "01"
        assert hd["previous_member_id"] is None
        ts = stream[-1][1]
        assert ts["number_of_borrower_segments"] == "2"
        assert ts["number_of_credit_facility_segments"] == "3"

    def test_stream_passes_the_envelope_preflight(self, tmp_path):
        sub = ingest_sheets(tmp_path, FULL_MAPPING, FULL_SHEETS)
        stream = flatten(sub)
        assert sequencing.validate_sequence([i for i, _ in stream]) == []
        assert sequencing.validate_ts_counts(stream) == []


# --- The double-duty round-trip fixture -----------------------------------
#
# A hand-constructed multi-sheet workbook carrying the golden sample's two
# borrower blocks under lender-flavoured headers. Ingested and flattened, it
# must reproduce the decoded sample exactly — same segments, same order,
# same field values (including the dirt: shifted RS/CR/GS fields and
# 9-character dates land in whichever canonical field they decoded into).

SAMPLE_MAPPING = {
    "header": {
        "member_id": "MemberID",
        "date_of_creation_and_certification": "28032026",
        "reporting_cycle_date": "28022026",
        "information_type": "01",
    },
    "sheets": {
        "Borrower": {"key": "Borrower Ref", "columns": {
            "Branch": "BS.02", "Legal Name": "BS.04", "PAN": "BS.08",
            "CIN": "BS.09", "Service Tax No": "BS.11", "Constitution": "BS.13",
            "Category": "BS.14", "Industry": "BS.15", "Activity 1": "BS.16",
            "Activity 2": "BS.17", "Activity 3": "BS.18",
        }},
        "Address": {"key": "Borrower Ref", "columns": {
            "Location Type": "AS.02", "DUNS": "AS.03", "Addr 1": "AS.04",
            "Addr 2": "AS.05", "Addr 3": "AS.06", "City": "AS.07",
            "District": "AS.08", "State": "AS.09", "PIN": "AS.10",
            "Country": "AS.11", "Mobile": "AS.12",
        }},
        "Relationship": {"key": "Borrower Ref", "columns": {
            "DUNS": "RS.02", "Related Type": "RS.03", "Relation": "RS.04",
            "Prefix": "RS.08", "Full Name": "RS.09", "Gender": "RS.10",
            "Date of Birth": "RS.13", "PAN": "RS.14", "Voter ID": "RS.15",
            "UID": "RS.18", "Ration Card": "RS.19", "CIN": "RS.20",
            "DIN": "RS.21", "TIN": "RS.22", "Service Tax No": "RS.23",
            "CKYC": "RS.24", "Pct Control": "RS.25", "Addr 1": "RS.26",
            "Addr 2": "RS.27", "Addr 3": "RS.28", "City": "RS.29",
            "District": "RS.30", "State": "RS.31", "PIN": "RS.32",
            "Country": "RS.33", "Mobile": "RS.34",
        }},
        "Credit Facility": {"key": "Borrower Ref", "columns": {
            "Loan Account No": "CR.02", "Sanction Date": "CR.04",
            "Sanctioned Amount": "CR.05", "Currency": "CR.06",
            "Credit Type": "CR.07", "Tenure": "CR.08", "Repay Freq": "CR.09",
            "Drawing Power": "CR.10", "Outstanding Balance": "CR.11",
            "Expiry Date": "CR.13", "Asset Class": "CR.15",
            "Amount Overdue": "CR.17", "Bucket 1-30": "CR.18",
            "Bucket 31-60": "CR.19", "Bucket 61-90": "CR.20",
            "Bucket 91-180": "CR.21", "Bucket 180 Plus": "CR.22",
            "High Credit": "CR.23", "EMI": "CR.24", "Last Paid": "CR.25",
            "Account Status": "CR.26", "Status Date": "CR.27",
            "Written Off": "CR.28", "Restructure Reason": "CR.30",
            "Security Coverage": "CR.32", "Guarantee Coverage": "CR.33",
            "Wilful Default": "CR.35", "Suit Filed": "CR.37",
        }},
        "Guarantor": {"key": "Credit Facility Ref", "columns": {
            "DUNS": "GS.02", "Guarantor Type": "GS.03", "Prefix": "GS.07",
            "Full Name": "GS.08", "Gender": "GS.09", "Date of Birth": "GS.12",
            "PAN": "GS.13", "Voter ID": "GS.14", "UID": "GS.17",
            "Addr 1": "GS.24", "Addr 2": "GS.25", "Addr 3": "GS.26",
            "City": "GS.27", "District": "GS.28", "State": "GS.29",
            "PIN": "GS.30", "Country": "GS.31", "Mobile": "GS.32",
            "Phone Area": "GS.33",
        }},
        "Security": {"key": "Credit Facility Ref", "columns": {
            "Security Value": "SS.02", "Currency": "SS.03",
            "Security Type": "SS.04", "Classification": "SS.05",
            "Valuation Date": "SS.06",
        }},
    },
}

SAMPLE_SHEETS = {
    "Borrower": (
        ["Borrower Ref", "Branch", "Legal Name", "PAN", "CIN", "Service Tax No",
         "Constitution", "Category", "Industry", "Activity 1", "Activity 2",
         "Activity 3"],
        [
            {"Borrower Ref": "B1", "Branch": "Guruvayur", "Legal Name": "New Hotel",
             "PAN": "AABBCCDDEE", "Service Tax No": "AAB8CCDDEE",
             "Constitution": "40", "Category": "07", "Industry": "11",
             "Activity 1": "1", "Activity 2": "1", "Activity 3": "1"},
            {"Borrower Ref": "B2", "Branch": "Guruvayur", "Legal Name": "Noble Company",
             "PAN": "AAB8CCDDEE", "CIN": "U85110KL2013PTC035786",
             "Service Tax No": "AABBCCDDEE", "Constitution": "11",
             "Category": "07", "Industry": "11", "Activity 1": "1",
             "Activity 2": "1", "Activity 3": "1"},
        ],
    ),
    "Address": (
        ["Borrower Ref", "Location Type", "DUNS", "Addr 1", "Addr 2", "Addr 3",
         "City", "District", "State", "PIN", "Country", "Mobile"],
        [
            {"Borrower Ref": "B1", "Location Type": "01", "DUNS": "999999999",
             "Addr 1": "EAST NADA, GURUVAYUR", "City": "GURUVAYUR",
             "District": "THRISSUR", "State": "17", "PIN": "680101",
             "Country": "079", "Mobile": "9847036687"},
            {"Borrower Ref": "B2", "Location Type": "01", "DUNS": "999999999",
             "Addr 1": "2ND FLOOR, CHAVAKKAD", "Addr 2": "CHAVAKKAD",
             "Addr 3": "KUNNAMKULAM ROAD", "City": "GURUVAYUR",
             "District": "THRISSUR", "State": "17", "PIN": "680506",
             "Country": "079", "Mobile": "9567022925"},
        ],
    ),
    "Relationship": (
        ["Borrower Ref", "DUNS", "Related Type", "Relation", "Prefix",
         "Full Name", "Gender", "Date of Birth", "PAN", "Voter ID", "UID",
         "Ration Card", "CIN", "DIN", "TIN", "Service Tax No", "CKYC",
         "Pct Control", "Addr 1", "Addr 2", "Addr 3", "City", "District",
         "State", "PIN", "Country", "Mobile"],
        [
            {"Borrower Ref": "B1", "DUNS": "999999999", "Related Type": "2",
             "Relation": "30", "Prefix": "Mr", "Full Name": "RAJU",
             "Gender": "01", "Date of Birth": "010123446", "PAN": "AADPH8049Q",
             "Voter ID": "KL/09/065/0128", "UID": "863961514350",
             "Addr 1": "GURUVAYUR", "Addr 2": "GURUVAYUR-1",
             "Addr 3": "GURUVAYUR-2", "City": "GURUVAYUR",
             "District": "THRISSUR", "State": "17", "PIN": "680101",
             "Country": "079", "Mobile": "99999999"},
            # The sample's shifted RS row: address text decoded into the
            # ration-card/CIN/DIN/... fields. Transcribed where it decoded.
            {"Borrower Ref": "B1", "DUNS": "999999999", "Related Type": "2",
             "Relation": "30", "Prefix": "Mr", "Full Name": "GOPI",
             "Gender": "01", "Date of Birth": "010117944", "PAN": "ACCPG7701B",
             "Voter ID": "KL/09/065/0365", "UID": "434056968690",
             "Ration Card": "IIIG NIVAS", "CIN": "CHAKKI", "DIN": "NORTH NADA",
             "TIN": "GURUVAYUR", "Service Tax No": "THRISSUR", "CKYC": "17",
             "Pct Control": "680101", "Addr 1": "079", "Addr 2": "9947783278"},
            {"Borrower Ref": "B2", "DUNS": "999999999", "Related Type": "2",
             "Relation": "53", "Prefix": "Mr", "Full Name": "SATHI",
             "Gender": "01", "Date of Birth": "010127539", "PAN": "BEDPS2732F",
             "UID": "494301674757", "Addr 1": "CHAVAKKAD",
             "Addr 2": "CHAVAKKAD-1", "Addr 3": "CHAVAKKAD-2",
             "City": "GURUVAYUR", "District": "THRISSUR", "State": "17",
             "PIN": "679561", "Country": "079", "Mobile": "99999999"},
            {"Borrower Ref": "B2", "DUNS": "999999999", "Related Type": "2",
             "Relation": "53", "Prefix": "Mrs", "Full Name": "RUBI",
             "Gender": "02", "Date of Birth": "010129736", "PAN": "ADQPR0841F",
             "UID": "215504455466", "Addr 1": "Thekka House", "Addr 2": "PUNNA",
             "City": "GURUVAYUR", "District": "THRISSUR", "State": "17",
             "PIN": "679561", "Country": "079", "Mobile": "9400332487"},
        ],
    ),
    "Credit Facility": (
        ["Borrower Ref", "Loan Account No", "Sanction Date", "Sanctioned Amount",
         "Currency", "Credit Type", "Tenure", "Repay Freq", "Drawing Power",
         "Outstanding Balance", "Expiry Date", "Asset Class", "Amount Overdue",
         "Bucket 1-30", "Bucket 31-60", "Bucket 61-90", "Bucket 91-180",
         "Bucket 180 Plus", "High Credit", "EMI", "Last Paid", "Account Status",
         "Status Date", "Written Off", "Restructure Reason", "Security Coverage",
         "Guarantee Coverage", "Wilful Default", "Suit Filed"],
        [
            # The sample's shifted CR row: bucket/status values slid one
            # field; 9-char dates sit where they decoded.
            {"Borrower Ref": "B1", "Loan Account No": "001358",
             "Sanction Date": "010145443", "Sanctioned Amount": "5000000",
             "Currency": "INR", "Credit Type": "9002", "Tenure": "12",
             "Repay Freq": "01", "Drawing Power": "5000000",
             "Outstanding Balance": "586690", "Expiry Date": "010146170",
             "Asset Class": "0001", "Amount Overdue": "0",
             "Bucket 1-30": "2558400", "Bucket 31-60": "245180",
             "Bucket 61-90": "101663", "Bucket 91-180": "01",
             "Bucket 180 Plus": "010145731", "Status Date": "01",
             "Written Off": "01", "Restructure Reason": "0",
             "Security Coverage": "00"},
            {"Borrower Ref": "B2", "Loan Account No": "001117",
             "Sanction Date": "010145378", "Sanctioned Amount": "2000000",
             "Currency": "INR", "Credit Type": "9002", "Tenure": "12",
             "Repay Freq": "01", "Drawing Power": "2500000",
             "Outstanding Balance": "83761", "Expiry Date": "010146839",
             "Asset Class": "0001", "Amount Overdue": "0",
             "High Credit": "900000", "EMI": "85500", "Last Paid": "85500",
             "Account Status": "01", "Status Date": "010145731",
             "Security Coverage": "01", "Guarantee Coverage": "01",
             "Wilful Default": "0", "Suit Filed": "00"},
        ],
    ),
    "Guarantor": (
        ["Credit Facility Ref", "DUNS", "Guarantor Type", "Prefix", "Full Name",
         "Gender", "Date of Birth", "PAN", "Voter ID", "UID", "Addr 1",
         "Addr 2", "Addr 3", "City", "District", "State", "PIN", "Country",
         "Mobile", "Phone Area"],
        [
            # The sample's shifted GS row: the address block slid one field.
            {"Credit Facility Ref": "001358", "DUNS": "999999999",
             "Guarantor Type": "2", "Prefix": "Mr", "Full Name": "RAJU",
             "Gender": "01", "Date of Birth": "010123446", "PAN": "AADPH8049Q",
             "Voter ID": "KL/09/065/0128", "UID": "863961514350",
             "Addr 2": "GURUVAYUR", "Addr 3": "GURUVAYUR-1",
             "City": "GURUVAYUR-2", "District": "GURUVAYUR",
             "State": "THRISSUR", "PIN": "17", "Country": "680101",
             "Mobile": "079", "Phone Area": "9847065387"},
            {"Credit Facility Ref": "001358", "DUNS": "999999999",
             "Guarantor Type": "2", "Prefix": "Mr", "Full Name": "GD",
             "Gender": "01", "Date of Birth": "010120500", "PAN": "ACDDG7701B",
             "Voter ID": "KL/09/065/01", "UID": "434566788690",
             "Addr 1": "GOPI NIVAS", "Addr 2": "DD PARAMBU",
             "Addr 3": "NORTH NADA", "City": "GURUVAYUR",
             "District": "THRISSUR", "State": "17", "PIN": "680101",
             "Country": "079", "Mobile": "8747033278"},
            {"Credit Facility Ref": "001117", "DUNS": "999999999",
             "Guarantor Type": "2", "Prefix": "Mr", "Full Name": "SATHI",
             "Gender": "01", "Date of Birth": "010127539", "PAN": "BEDPS2732F",
             "UID": "494301674757", "Addr 1": "CHAVAKKAD",
             "Addr 2": "CHAVAKKAD-1", "Addr 3": "CHAVAKKAD-2",
             "City": "GURUVAYUR", "District": "THRISSUR", "State": "17",
             "PIN": "679561", "Country": "079", "Mobile": "9567078825"},
            {"Credit Facility Ref": "001117", "DUNS": "999999999",
             "Guarantor Type": "2", "Prefix": "Mrs", "Full Name": "Maju",
             "Gender": "02", "Date of Birth": "010131197", "PAN": "BCQPD0841F",
             "UID": "215503505466", "Addr 1": "Thek House", "Addr 2": "KKM",
             "City": "GURUVAYUR", "District": "THRISSUR", "State": "17",
             "PIN": "679561", "Country": "079", "Mobile": "9494322435"},
            {"Credit Facility Ref": "001117", "DUNS": "999999999",
             "Guarantor Type": "2", "Prefix": "MRs", "Full Name": "Noor",
             "Gender": "02", "Date of Birth": "010118552", "PAN": "ANAPN7141D",
             "UID": "415553834419", "Addr 1": "SRU House", "Addr 2": "KKM",
             "City": "THRISSUR", "District": "THRISSUR", "State": "17",
             "PIN": "679561", "Country": "079"},
        ],
    ),
    "Security": (
        ["Credit Facility Ref", "Security Value", "Currency", "Security Type",
         "Classification", "Valuation Date"],
        [
            {"Credit Facility Ref": "001358", "Security Value": "15000000",
             "Currency": "INR", "Security Type": "007", "Classification": "01",
             "Valuation Date": "010145422"},
            {"Credit Facility Ref": "001117", "Security Value": "10000000",
             "Currency": "INR", "Security Type": "007", "Classification": "01",
             "Valuation Date": "010145361"},
        ],
    ),
}


class TestSampleRoundTrip:
    def test_ingested_workbook_reproduces_the_decoded_golden_sample(self, tmp_path):
        sub = ingest_sheets(tmp_path, SAMPLE_MAPPING, SAMPLE_SHEETS)
        assert sub.issues == []
        expected = codec.decode_file(SAMPLE.read_bytes(), SEGMENT_SPECS)
        assert flatten(sub) == expected
