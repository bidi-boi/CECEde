"""Unit tests for catalogue 8.10's hybrid enum + 1nnn DPD encoding."""

import pytest

from cecede.commercial import dpd_encoding


class TestEnumArm:
    def test_named_asset_classes_parse(self):
        parsed = dpd_encoding.parse("0001")
        assert parsed.asset_class == "Standard"
        assert parsed.dpd_days is None

    def test_sources_gaps_stay_invalid(self):
        # 8.10's table has no 0003 or 0005; they are not DPD values either.
        assert dpd_encoding.parse("0003") is None
        assert dpd_encoding.parse("0005") is None


class TestDpdArm:
    @pytest.mark.parametrize("value,days", [("1000", 0), ("1001", 1), ("1214", 214), ("1999", 999)])
    def test_1nnn_parses_to_days(self, value, days):
        parsed = dpd_encoding.parse(value)
        assert parsed.dpd_days == days
        assert parsed.asset_class is None


class TestInvalid:
    @pytest.mark.parametrize(
        "value",
        [None, "", "1", "100", "10000", "2000", "0000", "1abc", "abcd", "9999"],
    )
    def test_everything_else_is_invalid(self, value):
        assert dpd_encoding.parse(value) is None
        assert not dpd_encoding.is_valid(value)

    def test_is_valid_mirrors_parse(self):
        assert dpd_encoding.is_valid("0012")
        assert dpd_encoding.is_valid("1030")
