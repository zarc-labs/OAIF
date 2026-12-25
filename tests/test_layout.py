"""Check the OAIF 4.0.0 source layout and explicit format/revision boundaries.

Folded into the discovery root on 2026-12-23 by owner decision F-6, recorded in
`governance/owner-decisions-2026-12-22.md`, so that the required consolidated verdict executes this
suite instead of leaving it to the collection-scoped workflow. The subject of the module is still the
collection tree, so its path anchor names that tree rather than its own directory.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import sys
import unittest

from collection_lane import (COLLECTION_CROSSWALK_FORMAT, COLLECTION_DIR,
                             COLLECTION_ENGINEERING_MAPPING_FORMAT, COLLECTION_FORMAT,
                             COLLECTION_INDEX_FORMAT, COLLECTION_TRACE_FORMAT, COMPAT_FORMAT,
                             DIALECT_DIR, DIALECT_FORMAT, REVISION,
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
        # The independent normative CI route must not check out any external repository,
        # install the verification SDK set, or execute an external provider campaign.
        import yaml
        workflow = yaml.safe_load((ROOT / ".github/workflows/verify-collection-4.yml").read_text(encoding="utf-8"))
        steps = workflow["jobs"]["contract-only"]["steps"]
        checkouts = [step for step in steps if str(step.get("uses", "")).startswith("actions/checkout@")]
        self.assertEqual(len(checkouts), 1)
        self.assertNotIn("repository", checkouts[0].get("with", {}))
        self.assertEqual([line for step in steps if "run" in step
                          for line in step["run"].splitlines() if line.strip()], [
            "python -m pip install -r requirements.txt",
            "python -m pip check",
            "python -B tools/version_sync.py --check",
            "python -B collection/dialect4/check_contracts.py",
            "python -B collection/dialect4/generate_collection.py --check",
            "python -B collection/dialect4/generate_conformance.py --check",
            "python -B -m unittest discover -s tests -p test_dialect4.py -k test_collection_projection_and_schema",
        ])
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
        # `collection/run_checks.py` and the collection-scoped workflow load it by path with a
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
        # Cardinality pins added by owner decision G-2's relocation on 2026-12-23. Every comparison above
        # is declared-against-actual, so a tree that emptied and a set of expectations that emptied agree
        # silently. These three numbers are read off the tree, not from the expectations, and they fail if
        # the census loses the lane it exists to measure.
        self.assertEqual(len(actual), 102, "the collection tree holds 102 files; a relocation that "
                         "re-points HERE without re-pointing this census measures an empty lane")
        self.assertEqual(len(manifest["contract_paths"]), 25,
                         "the manifest no longer indexes the 25 compatibility contract records")
        self.assertEqual(len(manifest["trace_paths"]), 13,
                         "the manifest no longer indexes the 13 generated trace files")

    def test_version_boundaries(self):
        manifest = read("manifest.json")
        index = read("dialect4/collection-index.json")
        self.assertEqual(FORMAT, DIALECT_FORMAT)
        self.assertEqual(manifest["format"], COLLECTION_FORMAT)
        self.assertEqual(manifest["contract_dialect"], COMPAT_FORMAT)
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

    def test_harness_selected_suites_run_by_path(self):
        """Every suite the collection harness invokes by path must load that way.

        `collection/run_checks.py` spawns each suite as `python <path>`, which puts `tests/` on
        ``sys.path[0]`` instead of the repository root, while `unittest discover` puts the root there.
        A module-scope package import that only satisfies the second passes the consolidated job and
        fails the collection workflow -- which is scoped to the `4.0.0` branch, so it is not among the
        required checks. That is how owner decision F-6's fold broke it on 2026-12-23. Reading the
        harness's own check table rather than keeping a list here means a suite added to the harness is
        covered by this leg automatically, and running it where the harness runs it moves the failure
        into the required job.
        """
        source = (HERE / "run_checks.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        selected = None
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                    isinstance(t, ast.Name) and t.id == "CHECKS" for t in node.targets):
                selected = [e for e in node.value.elts
                            if isinstance(e, ast.Tuple) and len(e.elts) > 1
                            and isinstance(e.elts[1], ast.Constant)
                            and str(e.elts[1].value).startswith("tests/")]
        self.assertTrue(selected, "the harness no longer names a suite under the discovery root, so "
                        "this leg measures nothing; owner decision F-6 folded five of them there")
        probe = ROOT / "tests" / "path_import_probe.py"
        for entry in selected:
            relative = entry.elts[1].value
            with self.subTest(suite=relative):
                self.assertTrue((ROOT / relative).is_file(),
                                f"the harness invokes {relative}, which is not in the tree")
                result = run_bounded([sys.executable, "-B", str(probe), str(ROOT / relative)],
                                     capture_output=True, text=True, cwd=str(ROOT))
                self.assertEqual(result.returncode, 0,
                                 f"{relative} cannot be imported the way the harness reaches it "
                                 f"(exit {result.returncode}): " + (result.stderr or "")[-600:])


if __name__ == "__main__":
    unittest.main(verbosity=2)
