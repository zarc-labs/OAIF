"""Exercise the actual candidate catalogue and deterministic documentation."""
import tempfile
import unittest
from pathlib import Path
import json
from authoring import Collection, CollectionError, HERE


class AuthoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = Collection()

    def test_summary(self):
        self.assertEqual(self.catalogue.summary(), {
            "format":"oaif.collection.summary/4.0.0", "features":205, "documents":25,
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
            (root/"manifest.json").write_text('{"format":"oaif.collection/4.0.0","format":"other"}', encoding="utf-8")
            with self.assertRaises(CollectionError):
                Collection(root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
