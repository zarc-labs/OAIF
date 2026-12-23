"""Exercise the actual candidate catalogue and deterministic documentation.

Folded into the discovery root on 2026-12-23 by owner decision F-6, recorded in
`governance/owner-decisions-2026-12-22.md`, so that the required consolidated verdict executes this
suite instead of leaving it to the collection-scoped workflow. `collection-4.0.0/authoring.py` keeps
its own location-derived `HERE`, so only the import path is prepared here and then restored: leaving
the collection directory on `sys.path` would let a bare `sdk` or `conformance` import reach the
dialect modules instead of the repository's own `sdk/` and `conformance/` trees.
"""
import tempfile
import unittest
from pathlib import Path
import json
import sys

from collection_lane import COLLECTION_DIR, COLLECTION_FORMAT, COLLECTION_SUMMARY_FORMAT

ROOT = Path(__file__).resolve().parent.parent
_PATH_BEFORE = list(sys.path)
sys.path.insert(0, str(COLLECTION_DIR))
from authoring import Collection, CollectionError, HERE
sys.path[:] = _PATH_BEFORE


class AuthoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = Collection()

    def test_summary(self):
        self.assertEqual(self.catalogue.summary(), {
            "format":COLLECTION_SUMMARY_FORMAT, "features":205, "documents":25,
            "members":410, "payload_fields":825, "standards_families":31,
            "status":"DEVELOPMENT_CANDIDATE",
        })

    def test_all_features_resolve(self):
        rows = self.catalogue.list()
        self.assertEqual(len(rows), 205)
        self.assertEqual([r["id"] for r in rows], sorted(r["id"] for r in rows))
        for row in rows:
            desc = self.catalogue.describe(row["id"])
            contract = self.catalogue.contract(row["id"])
            self.assertEqual(desc["feature"]["contract_id"], contract["id"])
            self.assertEqual(desc["property"]["type"], desc["event"]["type"])

    def test_query_and_unknown(self):
        self.assertEqual(self.catalogue.list("VD-01")[0]["id"], "VD-01")
        self.assertEqual(self.catalogue.list("zzzzzzzz no match"), [])
        with self.assertRaises(CollectionError):
            self.catalogue.describe("OTHER-00")
        with self.assertRaises(CollectionError):
            self.catalogue.contract("OTHER-00")

    def test_copy_independence(self):
        desc = self.catalogue.describe("ST-N02")
        original = desc["feature"]["title"]
        desc["feature"]["title"] = "modified"
        self.assertEqual(self.catalogue.describe("ST-N02")["feature"]["title"], original)
        contract = self.catalogue.contract("ST-N02")
        contract["types"].clear()
        self.assertTrue(self.catalogue.contract("ST-N02")["types"])

    def test_documentation_complete_and_deterministic(self):
        text = self.catalogue.documentation()
        self.assertEqual(text, self.catalogue.documentation())
        self.assertEqual(text.count("\n## "), 205)
        self.assertIn("Draft interface descriptions", text)
        filtered = self.catalogue.documentation("VD-01")
        self.assertEqual(filtered.count("\n## "), 1)

    def test_invalid_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"manifest.json").write_text('{"format":"other"}', encoding="utf-8")
            with self.assertRaises(CollectionError):
                Collection(root)
            (root/"manifest.json").write_text('{"format":"%s","format":"other"}' % COLLECTION_FORMAT,
                                                encoding="utf-8")
            with self.assertRaises(CollectionError):
                Collection(root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
