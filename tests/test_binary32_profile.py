# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
from pathlib import Path
import unittest
from conformance.binary32 import convert

ROOT = Path(__file__).resolve().parents[1]


class Binary32Tests(unittest.TestCase):
    def test_vectors(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C025 (see conformance/verification_disposition.py).
        fixture = json.loads((ROOT / "test-vectors/draft-binary32-v1.json").read_text())
        self.assertEqual(fixture["status"], "REVIEW_ONLY")
        self.assertTrue(fixture["vectors"])
        for v in fixture["vectors"]:
            with self.subTest(case=v["id"]):
                self.assertEqual(convert(v["bits"]), (v["status"], v["value"]))

    def test_noninteger(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C078 (see conformance/verification_disposition.py).
        for x in (True, None, "1", 1.5):
            self.assertEqual(convert(x), ("INVALID", None))
