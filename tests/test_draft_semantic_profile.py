# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Executable, non-normative S01-S10 laboratory examples; no product dependencies."""
import unittest


def admit(record, purpose="observation"):
    """Illustrative major-1 receiver, not an OAIF normative implementation."""
    if purpose != "observation" or not isinstance(record, dict):
        return False
    if not record.keys() <= {"major", "unit", "status", "value", "mandatory", "optional"}:
        return False
    if "optional" in record and not isinstance(record["optional"], dict):
        return False
    if record.get("major") != 1 or type(record.get("major")) is not int:
        return False
    if record.get("unit") != "lab-unit":
        return False
    mandatory = record.get("mandatory", [])
    if not isinstance(mandatory, list) or mandatory:
        return False
    if record.get("status") == "unavailable":
        return "value" not in record
    value = record.get("value")
    return (record.get("status") == "available" and type(value) is int
            and 0 <= value <= 10)


class DraftSemanticProfileTests(unittest.TestCase):
    def setUp(self):
        self.record = {"major": 1, "unit": "lab-unit", "status": "available", "value": 5}

    def test_s01_lower_bound(self):
        self.assertTrue(admit(dict(self.record, value=0)))

    def test_s02_upper_bound(self):
        self.assertTrue(admit(dict(self.record, value=10)))

    def test_s03_out_of_range(self):
        self.assertFalse(admit(dict(self.record, value=11)))
        self.assertFalse(admit(dict(self.record, value=-1)))
        self.assertFalse(admit(dict(self.record, value=True)))

    def test_s04_unit_mismatch(self):
        self.assertFalse(admit(dict(self.record, unit="other-unit")))

    def test_s05_unavailable(self):
        record = dict(self.record, status="unavailable")
        del record["value"]
        self.assertTrue(admit(record))

    def test_s06_unavailable_with_value(self):
        self.assertFalse(admit(dict(self.record, status="unavailable")))

    def test_s07_unnegotiated_major(self):
        self.assertFalse(admit(dict(self.record, major=2)))
        self.assertFalse(admit(dict(self.record, major=True)))

    def test_s08_unknown_mandatory_feature(self):
        self.assertFalse(admit(dict(self.record, mandatory=["unknown"])))

    def test_s09_ignorable_optional_metadata(self):
        self.assertTrue(admit(self.record))
        self.assertTrue(admit(dict(self.record, optional={"note": "illustrative"})))

    def test_s08_malformed_mandatory_container(self):
        for malformed in (None, {}, "", 0, False):
            with self.subTest(malformed=malformed):
                self.assertFalse(admit(dict(self.record, mandatory=malformed)))

    def test_s09_only_explicit_optional_metadata_is_ignorable(self):
        self.assertTrue(admit(dict(self.record, optional={"unknown": 42})))
        self.assertFalse(admit(dict(self.record, unknown=42)))
        for malformed in (None, [], "", 0, False):
            with self.subTest(malformed=malformed):
                self.assertFalse(admit(dict(self.record, optional=malformed)))

    def test_malformed_record_is_refused(self):
        for malformed in (None, [], "", 0, True):
            with self.subTest(malformed=malformed):
                self.assertFalse(admit(malformed))
        for missing in ("major", "unit", "status", "value"):
            record = dict(self.record)
            del record[missing]
            self.assertFalse(admit(record))

    def test_s10_no_reverse_authority(self):
        self.assertFalse(admit(self.record, purpose="unrelated-effect"))
        self.assertTrue(admit(self.record, purpose="observation"))


if __name__ == "__main__":
    unittest.main()
