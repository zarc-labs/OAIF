"""Canonical digest index: determinism, coverage, tamper and ordering."""
import json
import pathlib
import shutil
import tempfile
import unittest

from jsonschema import Draft202012Validator
from oaif.catalog import entries
from oaif.contract import ROOT, InvalidContract, digest, load, structural
from oaif.digest_index import (ARTIFACT_SET, CATALOG_ARTIFACT, FORMAT, NOT_CANONICAL,
                               artifact_id, artifact_pins, baseline_agreement, build,
                               canonical_bytes, catalog_sha256, discover, index_sha256,
                               qualification_artifacts, summary, verify)
from oaif.qualification import template


def mirror(root):
    """Copy only the declared artifacts into an isolated tree, keeping relative paths."""
    for rel in ARTIFACT_SET:
        source = ROOT.joinpath(*rel.split("/"))
        target = pathlib.Path(root).joinpath(*rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    return pathlib.Path(root)


class DigestIndexChecks(unittest.TestCase):
    def setUp(self):
        self.index = build()

    def test_discovery_is_repository_relative(self):
        found = list(discover(ROOT))
        self.assertEqual(found, sorted(found))
        self.assertEqual(len(found), len(ARTIFACT_SET))
        for path in found:
            with self.subTest(artifact=path):
                self.assertNotIn(":", path)
                self.assertNotIn("\\", path)
                self.assertFalse(path.startswith("/"))
                self.assertNotIn("..", path.split("/"))
                self.assertTrue(path.startswith(("specification/", "schemas/", "bindings/")))

    def test_agrees_with_the_frozen_repository_inventory(self):
        outcome = baseline_agreement(self.index)
        self.assertEqual(outcome["status"], "AGREE")
        self.assertEqual(outcome["compared"], len(ARTIFACT_SET))
        self.assertEqual(outcome["diverged_paths"], [])
        self.assertEqual(outcome["unfrozen_paths"], [])
        self.assertEqual(outcome["approval"], "NOT_ASSESSED")

    def test_index_is_deterministic_across_two_builds(self):
        first, second = build(), build()
        self.assertEqual(canonical_bytes(first), canonical_bytes(second))
        self.assertEqual(first["index_sha256"], second["index_sha256"])
        self.assertEqual(len(first["index_sha256"]), 64)
        self.assertEqual(first["format"], FORMAT)
        self.assertEqual(verify(first)["status"], "MATCH")

    def test_declared_set_covers_every_normative_artifact(self):
        self.assertEqual(len(ARTIFACT_SET), 25)
        self.assertEqual(len(set(ARTIFACT_SET)), len(ARTIFACT_SET))
        self.assertEqual(sorted(ARTIFACT_SET), list(discover(ROOT)))
        self.assertEqual(sorted(self.index["artifacts"]), sorted(ARTIFACT_SET))
        self.assertEqual(self.index["artifact_count"], len(ARTIFACT_SET))
        self.assertEqual(verify(self.index)["unindexed_paths"], [])
        for rel in ARTIFACT_SET:
            with self.subTest(artifact=rel):
                self.assertTrue(ROOT.joinpath(*rel.split("/")).is_file())
        self.assertEqual(summary(self.index)["groups"],
                         {"bindings": 1, "schemas": 14, "specification": 10})

    def test_tampered_artifact_changes_the_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = mirror(directory)
            base = build(root=root)
            self.assertEqual(verify(base, root=root)["status"], "MATCH")
            victim = root / "specification" / "core.md"
            victim.write_bytes(victim.read_bytes() + b"\nappended\n")
            moved = build(root=root)
            self.assertNotEqual(moved["artifacts"]["specification/core.md"]["sha256"],
                                base["artifacts"]["specification/core.md"]["sha256"])
            result = verify(base, root=root)
            self.assertEqual(result["status"], "MISMATCH")
            self.assertEqual(result["changed_artifact_paths"], ["specification/core.md"])
            self.assertEqual(result["record_problems"], [])
            # A single changed byte of a schema must not survive as the same identity.
            schema = root / "schemas" / "profiles.json"
            schema.write_bytes(schema.read_bytes().replace(b'"profiles"', b'"profilex"'))
            self.assertEqual(verify(base, root=root)["changed_artifact_paths"],
                             ["schemas/profiles.json", "specification/core.md"])

    def test_hand_edited_record_breaks_the_index_digest(self):
        tampered = json.loads(json.dumps(self.index))
        tampered["artifacts"][CATALOG_ARTIFACT]["sha256"] = "0" * 64
        result = verify(tampered)
        self.assertEqual(result["status"], "MISMATCH")
        self.assertEqual(result["changed_artifact_paths"], [CATALOG_ARTIFACT])
        self.assertEqual(result["record_problems"], ["index_sha256"])
        self.assertNotEqual(result["recorded_index_sha256"], result["recomputed_index_sha256"])

    def test_ordering_is_independent_of_filesystem_order(self):
        shuffled = list(reversed(ARTIFACT_SET))
        shuffled = shuffled[7:] + shuffled[:7]
        moved = build(artifacts=shuffled)
        self.assertEqual(list(moved["artifacts"]), sorted(ARTIFACT_SET))
        self.assertEqual(canonical_bytes(moved), canonical_bytes(self.index))
        self.assertEqual(moved["index_sha256"], self.index["index_sha256"])
        self.assertEqual(verify(moved)["status"], "MATCH")

    def test_entries_are_exact_specification_artifact_pins(self):
        ref = load(ROOT / "schemas" / "interface.schema.json")["$defs"]["artifactRef"]
        checker = Draft202012Validator(ref)
        pins = artifact_pins(self.index)
        self.assertEqual(sorted(pins), sorted(ARTIFACT_SET))
        for rel, pin in pins.items():
            with self.subTest(artifact=rel):
                checker.validate(pin)
                self.assertEqual(set(pin), {"uri", "version", "sha256"})
                self.assertEqual(pin["sha256"], self.index["artifacts"][rel]["sha256"])
                self.assertNotIn(" ", pin["uri"])

    def test_canonical_rule_reuses_reference_helpers(self):
        for rel, entry in self.index["artifacts"].items():
            with self.subTest(artifact=rel):
                self.assertEqual(len(entry["sha256"]), 64)
                if rel.endswith(".md"):
                    self.assertEqual(entry["canonical_sha256"], NOT_CANONICAL)
                    self.assertEqual(entry["media_type"], "text/markdown")
                else:
                    self.assertEqual(entry["canonical_sha256"], digest(load(ROOT.joinpath(*rel.split("/")))))
                    self.assertEqual(entry["media_type"], "application/json")
                self.assertGreater(entry["size"], 0)
                self.assertEqual(entry["uri"], "oaif:artifact/" + rel)

    def test_canonical_form_has_one_final_lf_excluded_from_digest(self):
        body = canonical_bytes(self.index)
        self.assertTrue(body.endswith(b"\n"))
        self.assertFalse(body.endswith(b"\n\n"))
        self.assertEqual(json.loads(body)["index_sha256"], self.index["index_sha256"])
        self.assertEqual(digest({k: v for k, v in self.index.items() if k != "index_sha256"}),
                         self.index["index_sha256"])
        self.assertEqual(index_sha256(self.index), self.index["index_sha256"])

    def test_reconciles_with_existing_qualification_report_fields(self):
        report = template(entries()[0]["id"])
        # The pre-existing catalog_sha256 is the index's canonical digest of the same file.
        self.assertEqual(report["catalog_sha256"], catalog_sha256(self.index))
        projected = qualification_artifacts(self.index)
        self.assertEqual(len(projected), len(ARTIFACT_SET))
        self.assertLessEqual(len(projected), 64)
        for rel in ARTIFACT_SET:
            key = artifact_id(rel)
            self.assertNotIn("/", key)
            self.assertEqual(projected[key], {"sha256": self.index["artifacts"][rel]["sha256"],
                                             "size": self.index["artifacts"][rel]["size"]})
        filled = json.loads(json.dumps(report))
        self.assertEqual(filled["artifacts"], {})
        filled["artifacts"].update(projected)
        structural(filled, "qualification.schema.json")

    def test_refusal_paths_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = mirror(directory)
            with self.assertRaises(InvalidContract):
                build(artifacts=["../outside.md"], root=root)
            with self.assertRaises(InvalidContract):
                build(artifacts=[CATALOG_ARTIFACT, CATALOG_ARTIFACT], root=root)
            with self.assertRaises(InvalidContract):
                build(artifacts=["specification/core.txt"], root=root)
            (root / "specification" / "extra.txt").write_bytes(b"x")
            with self.assertRaises(InvalidContract):
                build(artifacts=["specification/extra.txt"], root=root)
            (root / "schemas" / "qualification.schema.json").unlink()
            missing = verify(build(), root=root)
            self.assertEqual(missing["status"], "MISMATCH")
            self.assertEqual(missing["unreadable_artifact_paths"],
                             ["schemas/qualification.schema.json"])


if __name__ == "__main__":
    unittest.main()
