import json
from pathlib import Path
import tempfile
import unittest
from conformance.run_review import ROOT, inventory, read_file, run_command


class ReviewConformanceRunnerTests(unittest.TestCase):
    def test_registry_inventory(self):
        digests, contracts = inventory(ROOT)
        self.assertIn("draft.oaif.observation/1", contracts)
        self.assertEqual(len(contracts), len(set(contracts)))
        self.assertIn("registry/draft-interfaces.json", digests)
        self.assertTrue(all(len(v) == 64 for v in digests.values()))

    def test_reject_outside_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                read_file(Path(directory), "../not-allowed")

    def test_missing_tool_is_not_pass(self):
        result = run_command("missing", ["oaif-review-no-such-tool-1763"])
        self.assertEqual(result["status"], "NOT_COMPLETED")
