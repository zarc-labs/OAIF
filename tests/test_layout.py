"""Check the OAIF 4.0.0 source layout and explicit format/revision boundaries.

Folded into the discovery root on 2026-12-23 by owner decision F-6, recorded in
`governance/owner-decisions-2026-12-22.md`, so that the required consolidated verdict executes this
suite instead of leaving it to the collection-scoped workflow. The subject of the module is still the
collection tree, so its path anchor names that tree rather than its own directory.
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

from collection_lane import (COLLECTION_CROSSWALK_FORMAT, COLLECTION_DIR,
                             COLLECTION_ENGINEERING_MAPPING_FORMAT, COLLECTION_FORMAT,
                             COLLECTION_INDEX_FORMAT, COLLECTION_TRACE_FORMAT, DIALECT_DIR,
                             DIALECT_FORMAT, REVISION,
                             SYNTAX_CLASSES_FORMAT)
from probe_bounds import run_bounded

ROOT = Path(__file__).resolve().parent.parent
_PATH_BEFORE = list(sys.path)
sys.path.insert(0, str(DIALECT_DIR))
from model import FORMAT
sys.path[:] = _PATH_BEFORE

HERE = COLLECTION_DIR


def read(relative: str):
    return json.loads((HERE / relative).read_text(encoding="utf-8"))


class LayoutTests(unittest.TestCase):
    def test_inventory(self):
        manifest = read("manifest.json")
        index = read("dialect4/collection-index.json")
        declared = {
            "README.md", "REVIEW-2026-12-22.md", "review-census-2f2a57f.csv",
            "manifest.json", "standards-crosswalk.json", "authoring.py",
            "validate.py", "run_checks.py",
            "generate_engineering.py",
            "study/README.md", "study/contract.json", "study/example-summary.json",
            "test_fixtures/source_study/cli.py", "test_fixtures/source_study/engine.py",
            "test_fixtures/source_study/test_study.py", "test_fixtures/dialect4/behavior.py",
            "test_fixtures/dialect4/study_provider.py", "test_fixtures/study_math.py", "test_fixtures/README.md",
            "dialect4/README.md", "dialect4/collection-index.json",
            "dialect4/schema.json", "dialect4/study-contract.json",
            "dialect4/model.py", "dialect4/project.py", "dialect4/cli.py",
            "dialect4/generate_collection.py",
            "dialect4/generate_conformance.py", "dialect4/conformance.py",
            "dialect4/check_contracts.py",
            "dialect4/conformance-corpus.jsonl",
            "dialect4/syntax-classes.json",
            "dialect4/engineering-contract.json",
            "dialect4/engineering-conformance-corpus.jsonl",
            "dialect4/engineering-document-mapping.json",
            "dialect4/bindings.py", "dialect4/file_formats.py",
            "dialect4/sdk.py", "dialect4/sdk-js-runtime.mjs",
        }
        # Owner decision F-6 (2026-12-23) moved the unittest suites that this collection ran only from
        # its own harness into the discovery root, so those files are inventoried under `tests` instead;
        # `test_inventory` still sees every non-test file of the collection here. The source study
        # reference fixture `test_fixtures/source_study/test_study.py` stays in the tree because
        # `collection-4.0.0/run_checks.py` and the collection-scoped workflow load it by path with a
        # `--oaif-root` argument naming the pinned 3.0.0 source validator checkout, which the required
        # consolidated job does not provision.
        paths = manifest["contract_paths"] + manifest["trace_paths"]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual(len(index["documents"]), len(manifest["contract_paths"]))
        sources = [entry["source"] for entry in index["documents"]]
        self.assertEqual(sorted(sources), sorted(manifest["contract_paths"]))
        projections = ["dialect4/" + entry["projection"] for entry in index["documents"]]
        self.assertEqual(len(set(projections)), len(projections))
        declared.update(paths)
        declared.update(projections)
        actual = {
            path.relative_to(HERE).as_posix()
            for path in HERE.rglob("*")
            if path.is_file() and "__pycache__" not in path.relative_to(HERE).parts
        }
        self.assertEqual(declared - actual, set(), "missing collection files")
        self.assertEqual(actual - declared, set(), "unexpected collection files")
        self.assertEqual(len(actual), len({name.casefold() for name in actual}))

    def test_version_boundaries(self):
        manifest = read("manifest.json")
        index = read("dialect4/collection-index.json")
        self.assertEqual(FORMAT, DIALECT_FORMAT)
        self.assertEqual(manifest["format"], COLLECTION_FORMAT)
        self.assertEqual(manifest["contract_dialect"], "oaif/3.0.0")
        self.assertEqual(index["format"], COLLECTION_INDEX_FORMAT)
        self.assertEqual(read("standards-crosswalk.json")["format"],
                         COLLECTION_CROSSWALK_FORMAT)
        self.assertEqual(read("dialect4/schema.json")["properties"]["format"]["const"], FORMAT)
        for path in [*manifest["contract_paths"], "study/contract.json"]:
            with self.subTest(path=path):
                source = read(path)
                self.assertEqual(source["format"], manifest["contract_dialect"])
                self.assertEqual(source["version"], REVISION)
        for path in manifest["trace_paths"]:
            self.assertEqual(read(path)["format"], COLLECTION_TRACE_FORMAT)
        for entry in index["documents"]:
            projected = read("dialect4/" + entry["projection"])
            self.assertEqual(projected["format"], FORMAT)
            self.assertEqual(projected["revision"], REVISION)
            self.assertEqual(projected["identity"], entry["identity"])
            self.assertEqual(len(projected["interactions"]), entry["member_count"])
        study = read("dialect4/study-contract.json")
        self.assertEqual((study["format"], study["revision"]), (FORMAT, REVISION))
        vocabulary = read("dialect4/syntax-classes.json")
        self.assertEqual(vocabulary["format"], SYNTAX_CLASSES_FORMAT)
        self.assertEqual(vocabulary["revision"], REVISION)
        mapping = read("dialect4/engineering-document-mapping.json")
        self.assertEqual(mapping["format"], COLLECTION_ENGINEERING_MAPPING_FORMAT)
        self.assertEqual(mapping["revision"], REVISION)
        engineering = read("dialect4/engineering-contract.json")
        self.assertEqual((engineering["format"], engineering["revision"]), (FORMAT, REVISION))

    def test_cli_version(self):
        result = run_bounded(
            [sys.executable, "-B", str(HERE / "dialect4/cli.py"), "--version"],
            capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0,
                         "the dialect CLI refused to report its version: "
                         + (result.stderr or "")[-400:])
        self.assertEqual(result.stdout.strip(), FORMAT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
