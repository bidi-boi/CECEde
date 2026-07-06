"""Step 1: appendix CSVs load correctly and match the spec's stated contents."""

from cecede import reference_data as rd


class TestStateCodes:
    def test_has_all_37_entries(self):
        assert len(rd.state_codes()) == 37

    def test_spot_values(self):
        codes = rd.state_codes()
        assert codes["01"] == "Jammu & Kashmir"
        assert codes["07"] == "Delhi"
        assert codes["36"] == "Telangana"
        assert codes["99"] == "APO Address"

    def test_codes_are_two_digit_strings(self):
        assert all(len(c) == 2 and c.isdigit() for c in rd.state_codes())


class TestPincodeRanges:
    def test_every_state_has_a_range_and_vice_versa(self):
        assert set(rd.pincode_ranges()) == set(rd.state_codes())

    def test_spot_values(self):
        ranges = rd.pincode_ranges()
        assert ranges["09"] == (20, 28)  # Uttar Pradesh
        assert ranges["27"] == (40, 44)  # Maharashtra
        assert ranges["99"] == (90, 90)  # APO
        assert ranges["16"] == (72, 79)  # Tripura

    def test_min_never_exceeds_max(self):
        assert all(lo <= hi for lo, hi in rd.pincode_ranges().values())


class TestNameCharacterRules:
    def test_slashes_are_conditional(self):
        rules = rd.name_character_rules()
        assert rules.conditional == {"/", "\\"}

    def test_allowed_and_disallowed_spot_checks(self):
        rules = rd.name_character_rules()
        assert {".", "'", "-", '"', "`", "(", ")"} <= rules.allowed
        assert {"~", "@", ",", "&", "*", "+"} <= rules.disallowed

    def test_lists_are_disjoint_after_extracting_conditionals(self):
        rules = rd.name_character_rules()
        assert not rules.allowed & rules.disallowed
        assert not rules.allowed & rules.conditional
        assert not rules.disallowed & rules.conditional

    def test_appendix_counts(self):
        # Appendix A: 18 allowed entries, 16 disallowed entries, of which the
        # two slashes appear on both lists.
        rules = rd.name_character_rules()
        assert len(rules.allowed) == 16
        assert len(rules.disallowed) == 14
        assert len(rules.conditional) == 2


class TestAccountTypes:
    def test_has_all_55_entries(self):
        assert len(rd.account_types()) == 55

    def test_spot_values(self):
        types = rd.account_types()
        assert types["10"].description == "Credit Card"
        assert types["00"].description == "Other"
        assert types["39"].description == "Mudra Loans – Shishu/Kishor/Tarun"

    def test_future_use_codes_are_exactly_18_19_20(self):
        future = {c for c, t in rd.account_types().items() if t.future_use}
        assert future == {"18", "19", "20"}

    def test_published_gaps_stay_absent(self):
        types = rd.account_types()
        for absent in ("22", "48", "49", "60", "62", "63", "64", "65", "66", "67", "68"):
            assert absent not in types
