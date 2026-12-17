# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
from pathlib import Path
import unittest
from conformance.envelope_json import encode, decode

FIXTURE = json.loads((Path(__file__).resolve().parents[1] / "test-vectors/draft-envelope-json-v1.json").read_text())


class EnvelopeJsonTests(unittest.TestCase):
    def test_canonical_vectors(self):
        for v in FIXTURE["vectors"]:
            raw = v["canonical"].encode("ascii")
            self.assertEqual(encode(v["record"]), raw, v["id"])
            self.assertEqual(decode(raw), v["record"])

    def test_rejected_vectors(self):
        for raw in FIXTURE["rejected"]:
            with self.assertRaises(ValueError):
                decode(raw.encode("ascii"))

    def test_non_ascii_and_size(self):
        for raw in (b"", b"x" * 4097, bytes([255])):
            with self.assertRaises(ValueError):
                decode(raw)
