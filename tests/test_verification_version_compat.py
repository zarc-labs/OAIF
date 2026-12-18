# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""verification-bundle version-compatibility harness tests."""
import json
import unittest

from conformance.verification_version_compat import (FIXTURE_INVENTORY, ENVELOPE_PROBES,
                                            NEGOTIATION_PROBES, OBSERVATION_PROBES,
                                            run_all)


class VersionCompatMatrixTests(unittest.TestCase):
    def test_all_probes_match_declared_matrix(self):
        report = run_all()
        self.assertEqual(report["findings"], 0)
        self.assertEqual(report["status_summary"], "PASS")
        self.assertIs(report["normative_admission"], False)
        self.assertEqual(report["probes_total"],
                         len(OBSERVATION_PROBES) + len(ENVELOPE_PROBES)
                         + len(NEGOTIATION_PROBES) + len(FIXTURE_INVENTORY))

    def test_report_is_deterministic(self):
        first = run_all()
        second = run_all()
        self.assertEqual(json.dumps(first, sort_keys=True),
                         json.dumps(second, sort_keys=True))

    def test_declared_expectations_are_explicit(self):
        # Every probe carries an explicit expected outcome (no implicit truth).
        for probe, _major, _minor, expected in OBSERVATION_PROBES:
            self.assertIsInstance(expected, bool)
        for probe, _revision, expected in ENVELOPE_PROBES:
            self.assertIsInstance(expected, bool)
        for probe, _left, _right, expected in NEGOTIATION_PROBES:
            self.assertIsInstance(expected, list)
            self.assertEqual(len(expected), 2)

    def test_observation_pins_major_one_minor_zero(self):
        rows = {row["probe"]: row for row in run_all()["rows"]
                if row["family"] == "observation"}
        self.assertTrue(rows["supported-major-1-minor-0"]["match"])
        self.assertTrue(rows["unsupported-minor-7-draft-pins-minor-0"]["match"])
        self.assertTrue(rows["unsupported-major-0"]["match"])

    def test_envelope_pins_exact_revision(self):
        rows = {row["probe"]: row for row in run_all()["rows"]
                if row["family"] == "envelope"}
        self.assertTrue(rows["pinned-revision-1.0.0"]["match"])
        for probe in ("patch-drift-1.0.1", "minor-drift-1.1.0", "future-major-2.0.0"):
            self.assertTrue(rows[probe]["match"])
            self.assertFalse(rows[probe]["actual"])

    def test_fixture_inventory_covers_pinned_vectors(self):
        from pathlib import Path
        directory = Path(__file__).resolve().parents[1] / "test-vectors"
        found = sorted(p.name for p in directory.glob("draft-*.json"))
        self.assertEqual(found, sorted(FIXTURE_INVENTORY))


if __name__ == "__main__":
    unittest.main()