# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
from pathlib import Path
import unittest
from jsonschema import Draft202012Validator
from generators.envelope import generate, IDL

ROOT = Path(__file__).resolve().parents[1]


class GeneratedEnvelopeTests(unittest.TestCase):
    def test_exact_generation(self):
        definition = json.loads((ROOT / IDL).read_text())
        for name, expected in generate(definition).items():
            self.assertEqual((ROOT / name).read_bytes(), expected.encode("ascii"), name)

    def test_schema_parity(self):
        schema = json.loads((ROOT / "schemas/draft-observation-envelope-v1.json").read_text())
        Draft202012Validator.check_schema(schema)
        validator = Draft202012Validator(schema)
        fixture = json.loads((ROOT / "test-vectors/draft-observation-envelope-v1.json").read_text())
        for v in fixture["vectors"]:
            self.assertEqual(validator.is_valid(v["record"]), v["expected"], v["id"])
