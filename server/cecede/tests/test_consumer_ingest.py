"""Step 9: Polars Excel ingestion through per-lender YAML mapping configs."""

from datetime import date, datetime

import pytest
import yaml
from openpyxl import Workbook

from cecede.consumer import ingest
from cecede.consumer.assemble import assemble_batch
from cecede.consumer.ingest import (
    IngestError,
    MappingConfig,
    build_source_records,
    cell_to_str,
    header_from_config,
    ingest_excel,
    load_mapping_config,
    parse_target,
)


def write_workbook(path, headers, rows):
    book = Workbook()
    sheet = book.active
    sheet.append(headers)
    for row in rows:
        sheet.append(row)
    book.save(path)
    return path


def write_config(path, mapping: dict):
    path.write_text(yaml.safe_dump(mapping), encoding="utf-8")
    return path


class TestParseTarget:
    def test_plain_and_suffixed_targets(self):
        target = parse_target("TL.03")
        assert (target.segment, target.attr, target.instance) == ("TL", "account_number", 1)
        assert parse_target("PT.01#2").instance == 2
        assert parse_target("PA.07").attr == "pin_code"

    def test_date_fields_are_recognized(self):
        assert parse_target("PN.07").is_date
        assert not parse_target("PN.01").is_date

    def test_co_applicant_targets(self):
        target = parse_target("CO1.PN.01")
        assert target.co_applicant == 1 and target.attr == "name_field1"
        role = parse_target("CO2.ROLE")
        assert role.co_applicant == 2 and role.segment is None

    def test_invalid_targets_fail_fast(self):
        for bad in ("XX.01", "PN.06", "TL.23", "ROLE", "CO1.TL.03", "CO1.TH.01", "PN01"):
            with pytest.raises(IngestError):
                parse_target(bad)


class TestCellConversion:
    def test_numbers_do_not_grow_decimal_tails(self):
        assert cell_to_str(500000.0) == "500000"
        assert cell_to_str(123456789) == "123456789"
        assert cell_to_str(14.5) == "14.5"

    def test_dates_normalize_to_ddmmyyyy(self):
        assert cell_to_str(datetime(1990, 5, 15), is_date=True) == "15051990"
        assert cell_to_str(date(1990, 5, 15), is_date=True) == "15051990"
        assert cell_to_str("15/05/1990", is_date=True) == "15051990"
        assert cell_to_str("1990-05-15", is_date=True) == "15051990"
        assert cell_to_str("15051990", is_date=True) == "15051990"

    def test_unparseable_date_passes_through_for_validators(self):
        assert cell_to_str("sometime in May", is_date=True) == "sometime in May"

    def test_blanks_become_none(self):
        assert cell_to_str(None) is None
        assert cell_to_str("   ") is None


class TestConfigLoading:
    def test_load_full_config(self, tmp_path):
        path = write_config(tmp_path / "lender.yaml", {
            "header": {"reporting_member_id": "NBFC00001"},
            "needs_explosion": True,
            "columns": {"Borrower Full Name": "PN.01"},
        })
        config = load_mapping_config(path)
        assert config.needs_explosion
        assert config.header == {"reporting_member_id": "NBFC00001"}
        assert config.columns["Borrower Full Name"].attr == "name_field1"

    def test_config_without_columns_is_rejected(self, tmp_path):
        path = write_config(tmp_path / "empty.yaml", {"needs_explosion": False})
        with pytest.raises(IngestError):
            load_mapping_config(path)

    def test_header_from_config(self):
        config = MappingConfig(columns={}, header={"reporting_member_id": "NBFC00001"})
        header = header_from_config(config, date_reported="30062026")
        assert header.reporting_member_id == "NBFC00001"
        assert header.date_reported == "30062026"

    def test_header_with_unknown_field_is_rejected(self):
        config = MappingConfig(columns={}, header={"password": "oops"})
        with pytest.raises(IngestError):
            header_from_config(config)


FULL_COLUMNS = {
    "Borrower Name": "PN.01", "DOB": "PN.07", "Gender": "PN.08",
    "PAN Type": "ID.01", "PAN": "ID.02",
    "Mobile": "PT.01", "Phone Type": "PT.03",
    "Email": "EC.01",
    "Address 1": "PA.01", "City": "PA.02", "State": "PA.06", "PIN": "PA.07",
    "Member Code": "TL.01", "Member Name": "TL.02", "Loan No": "TL.03",
    "Product": "TL.04", "Ownership": "TL.05", "Disbursed On": "TL.08",
    "Reported On": "TL.11", "Sanctioned": "TL.12", "Balance": "TL.13",
    "DPD": "TL.15", "EMI": "TL.40",
}

FULL_ROW = [
    "AMIT KUMAR", datetime(1990, 5, 15), "2",
    "01", "ABCPX1234F",
    "9822098220", "01",
    "AMIT@EXAMPLE.COM",
    "12 MG ROAD", "PUNE", "27", 411001,
    "NBFC00001", "TESTBANK", 123456789,
    "05", "1", "10/01/2020",
    "29/06/2026", 500000.0, 250000,
    "0", 12000,
]


def full_config(**overrides) -> MappingConfig:
    raw = {"columns": dict(FULL_COLUMNS)}
    raw.update(overrides)
    return MappingConfig(
        columns={k: parse_target(v) for k, v in raw["columns"].items()},
        needs_explosion=raw.get("needs_explosion", False),
        header=raw.get("header", {}),
    )


class TestRowMapping:
    def test_row_lands_on_the_right_model_fields(self, tmp_path):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        (source,) = build_source_records(ingest.read_excel(book), full_config())
        record = source.record
        assert record.name.name_field1 == "AMIT KUMAR"
        assert record.name.date_of_birth == "15051990"
        assert record.ids[0].id_number == "ABCPX1234F"
        assert record.telephones[0].telephone_number == "9822098220"
        assert record.addresses[0].state_code == "27"
        assert record.addresses[0].pin_code == "411001"
        assert record.account.account_number == "123456789"
        assert record.account.high_credit == "500000"
        assert record.account.date_opened == "10012020"

    def test_multiple_instances_via_suffix(self, tmp_path):
        columns = {"Name": "PN.01", "Mobile": "PT.01", "Office": "PT.01#2"}
        book = write_workbook(tmp_path / "loans.xlsx", list(columns),
                              [["AMIT KUMAR", "9822098220", "04422334455"]])
        config = MappingConfig(columns={k: parse_target(v) for k, v in columns.items()})
        (source,) = build_source_records(ingest.read_excel(book), config)
        numbers = [t.telephone_number for t in source.record.telephones]
        assert numbers == ["9822098220", "04422334455"]

    def test_missing_mapped_column_is_reported(self, tmp_path):
        book = write_workbook(tmp_path / "loans.xlsx", ["Name Col"], [["AMIT KUMAR"]])
        config = MappingConfig(columns={"Borrower": parse_target("PN.01")})
        with pytest.raises(IngestError, match="Borrower"):
            build_source_records(ingest.read_excel(book), config)


class TestExplosionThroughIngestion:
    COLUMNS = {
        "Name": "PN.01", "Loan No": "TL.03", "Ownership": "TL.05",
        "Co-applicant": "CO1.PN.01", "Co-applicant Role": "CO1.ROLE",
    }

    def make_book(self, tmp_path, rows):
        return write_workbook(tmp_path / "loans.xlsx", list(self.COLUMNS), rows)

    def config(self, needs_explosion):
        return MappingConfig(
            columns={k: parse_target(v) for k, v in self.COLUMNS.items()},
            needs_explosion=needs_explosion,
        )

    def test_joint_row_explodes_into_two_records(self, tmp_path):
        book = self.make_book(tmp_path, [["ATUL PATEL", "LOAN123456", "1", "VEENA PATEL", "4"]])
        atul, veena = ingest_excel(book, self.config(needs_explosion=True))
        assert atul.name.name_field1 == "ATUL PATEL"
        assert veena.name.name_field1 == "VEENA PATEL"
        assert atul.account.ownership_indicator == "4" == veena.account.ownership_indicator
        assert veena.account.account_number == "LOAN123456"

    def test_blank_co_applicant_stays_single(self, tmp_path):
        book = self.make_book(tmp_path, [["ATUL PATEL", "LOAN123456", "1", None, None]])
        records = ingest_excel(book, self.config(needs_explosion=True))
        assert len(records) == 1

    def test_flag_off_never_explodes(self, tmp_path):
        book = self.make_book(tmp_path, [["ATUL PATEL", "LOAN123456", "1", "VEENA PATEL", "4"]])
        records = ingest_excel(book, self.config(needs_explosion=False))
        assert len(records) == 1
        assert records[0].account.ownership_indicator == "1"


class TestEndToEnd:
    def test_ingested_workbook_validates_cleanly(self, tmp_path):
        book = write_workbook(tmp_path / "loans.xlsx", list(FULL_COLUMNS), [FULL_ROW])
        records = ingest_excel(book, full_config())
        from cecede.consumer.segments import Header

        header = Header(
            reporting_member_id="NBFC00001", member_short_name="TESTBANK",
            date_reported="30062026", reporting_password="secret",
            authentication_method="L",
        )
        batch = assemble_batch(records, header, today=date(2026, 7, 7))
        assert not batch.file_rejected
        (validated,) = batch.records
        assert not validated.rejected, [i.code for i in validated.issues]
