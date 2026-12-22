"""Check the OAIF 4.0.0 source layout and explicit format/revision boundaries."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import unittest

from dialect4.model import FORMAT

HERE = Path(__file__).resolve().parent
REVISION = "4.0.0"


def read(relative: str):
    return json.loads((HERE / relative).read_text(encoding="utf-8"))


class LayoutTests(unittest.TestCase):
    def test_inventory(self):
        manifest = read("manifest.json")
        index = read("dialect4/collection-index.json")
        declared = {
            "README.md", "REVIEW-2026-12-22.md", "review-census-2f2a57f.csv",
            "manifest.json", "standards-crosswalk.json", "authoring.py",
            "validate.py", "test_authoring.py", "run_checks.py", "test_layout.py",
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
            "dialect4/test_engineering.py",
            "dialect4/bindings.py", "dialect4/file_formats.py",
            "dialect4/sdk.py", "dialect4/sdk-js-runtime.mjs",
            "dialect4/test_dialect4.py",
            "dialect4/test_behavior.py",
        }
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
        self.assertEqual(FORMAT, "oaif/4.0.0")
        self.assertEqual(manifest["format"], "oaif.collection/4.0.0")
        self.assertEqual(manifest["contract_dialect"], "oaif/3.0.0")
        self.assertEqual(index["format"], "oaif.collection-index/4.0.0")
        self.assertEqual(read("standards-crosswalk.json")["format"],
                         "oaif.collection.standards-crosswalk/4.0.0")
        self.assertEqual(read("dialect4/schema.json")["properties"]["format"]["const"], FORMAT)
        for path in [*manifest["contract_paths"], "study/contract.json"]:
            with self.subTest(path=path):
                source = read(path)
                self.assertEqual(source["format"], manifest["contract_dialect"])
                self.assertEqual(source["version"], REVISION)
        for path in manifest["trace_paths"]:
            self.assertEqual(read(path)["format"], "oaif.collection.trace/4.0.0")
        for entry in index["documents"]:
            projected = read("dialect4/" + entry["projection"])
            self.assertEqual(projected["format"], FORMAT)
            self.assertEqual(projected["revision"], REVISION)
            self.assertEqual(projected["identity"], entry["identity"])
            self.assertEqual(len(projected["interactions"]), entry["member_count"])
        study = read("dialect4/study-contract.json")
        self.assertEqual((study["format"], study["revision"]), (FORMAT, REVISION))
        vocabulary = read("dialect4/syntax-classes.json")
        self.assertEqual(vocabulary["format"], "oaif.syntax-classes/4.0.0")
        self.assertEqual(vocabulary["revision"], REVISION)
        mapping = read("dialect4/engineering-document-mapping.json")
        self.assertEqual(mapping["format"], "oaif.collection.engineering-document-mapping/4.0.0")
        self.assertEqual(mapping["revision"], REVISION)
        engineering = read("dialect4/engineering-contract.json")
        self.assertEqual((engineering["format"], engineering["revision"]), (FORMAT, REVISION))

    def test_cli_version(self):
        result = subprocess.run(
            [sys.executable, "-B", str(HERE / "dialect4/cli.py"), "--version"],
            check=True, capture_output=True, text=True,
        )
        self.assertEqual(result.stdout.strip(), FORMAT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
