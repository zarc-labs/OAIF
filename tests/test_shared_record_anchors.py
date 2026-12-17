# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SharedRecordAnchorTests(unittest.TestCase):
    def test_exact_record_and_candidate_scope(self):
        def read(name):
            return json.loads((ROOT / "governance" / name).read_text())
        old = read("shared-record-review-index.json")
        discovery = read("interface-discovery-2026-12-15.json")
        snapshot = read("shared-record-anchor-increment.json")
        self.assertIs(snapshot["normative_admission"], False)
        self.assertEqual({r["record_type"] for r in snapshot["records"]},
                         {r["record_type"] for r in old["records"]})
        self.assertEqual({(r["repository"],r["path"],r["blob"]) for r in snapshot["candidates"]},
                         {(name,r["path"],r["blob"]) for name,s in discovery["sources"].items() for r in s["candidates"]})
        anchors = [a for r in snapshot["records"] for a in r["anchors"]]
        self.assertEqual(len(anchors), snapshot["summary"]["anchors"])
        self.assertEqual(sum(a["disposition"] in ("RELOCATED_PATH","ALTERNATE_TEST_ANCHOR") for a in anchors),
                         snapshot["summary"]["resolved_historical_missing"])
        self.assertTrue(all(r["rights_clearance"] == "NOT_RECORDED" and not r["normative_admission"]
                            for r in snapshot["records"] + snapshot["candidates"]))
        self.assertTrue(all(a["literal_lines"] == sorted(set(a["literal_lines"]))
                            for a in anchors if a["literal_lines"] is not None))
