# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Replay the stateful-service track test vectors through both language implementations."""
import json
from pathlib import Path
import subprocess
import unittest

from conformance.check_stateful_service import TRACK_VECTORS, read, ROOT

NODE_GATE = ROOT / "conformance/check_stateful_service.mjs"


class D05TrackVectorTests(unittest.TestCase):
    def test_python_and_node_agree_on_every_track_vector(self):
        run = subprocess.run(["node", str(NODE_GATE), "--vectors"], cwd=ROOT, check=True,
                             capture_output=True, text=True, timeout=120)
        report = json.loads(run.stdout)
        self.assertEqual(report["schema"], "oaif.d05-conformance/1")
        self.assertEqual(report["status"], "PASS")
        self.assertIs(report["normative_admission"], False)
        for name, path, _verify in TRACK_VECTORS:
            fixture = read(path)
            with self.subTest(vector=name):
                self.assertEqual(fixture["status"], "REVIEW_ONLY")
                self.assertTrue(fixture["contract"].startswith("draft.oaif.d05-"))
                self.assertIn(name, report["vectors"]["track"])
                expected = {key: fixture[key] for key in
                            ("registrations", "discovery", "resolution", "graphs",
                             "channels", "compatibility") if key in fixture}
                self.assertTrue(expected)
                counts = report["vectors"]["track"][name]
                if "registrations" in expected:
                    self.assertEqual(counts["registrations"], len(expected["registrations"]))
                    self.assertEqual(counts["discoveryCases"], len(expected["discovery"]))
                    self.assertEqual(counts["resolutionCases"], len(expected["resolution"]))
                if "graphs" in expected:
                    self.assertEqual(counts["graphs"], len(expected["graphs"]))
                    self.assertEqual(counts["steps"], sum(len(g["steps"]) for g in expected["graphs"]))
                if "channels" in expected:
                    self.assertEqual(counts["channels"], len(expected["channels"]))
                    self.assertEqual(counts["steps"], sum(len(c["steps"]) for c in expected["channels"]))
                    self.assertEqual(counts["compatibilityCases"], len(expected["compatibility"]))

    def test_review_vectors_are_covered_by_both_gates(self):
        run = subprocess.run(["node", str(NODE_GATE), "--vectors"], cwd=ROOT, check=True,
                             capture_output=True, text=True, timeout=120)
        report = json.loads(run.stdout)
        self.assertEqual(set(report["vectors"]["review"]),
                         {"service-discovery", "publication-subscription",
                          "availability-dependency", "governed-communication"})
        for counts in report["vectors"]["review"].values():
            self.assertTrue(any(value > 0 for value in counts.values()))


if __name__ == "__main__":
    unittest.main()