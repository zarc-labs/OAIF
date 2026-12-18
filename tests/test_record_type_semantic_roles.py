# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-input checks for the record-type semantic caller roles artifact (OAIF #56).

Validates the internal consistency of
``governance/record-type-semantic-roles-2026-12-18.json`` against the literal census
it consumes and the shared-record review index whose 27-vs-23 ``"record_type"`` key
discrepancy the artifact reconciles. Every role judgment must rest on verified code
lines at the bound commits; the generator ``governance/semantic_caller_roles.py``
re-verifies each quoted line against the bound sibling trees and fails closed, so this
test stays hermetic: it checks structure, completeness, the anchor pin and the
reconciliation arithmetic without any sibling checkout.

Roles are review input only. This test never infers normative admission, producer
behaviour guarantees or rights clearance.
"""
import json
import re
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from governance import semantic_caller_roles as generator

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "governance/record-type-semantic-roles-2026-12-18.json"
ANCHOR = ROOT / "governance/record-type-semantic-role-anchor-2026-12-18.json"
CENSUS = ROOT / "governance/record-type-caller-evidence-2026-12-17.json"
INDEX = ROOT / "governance/shared-record-review-index.json"
GENERATOR = ROOT / "governance/semantic_caller_roles.py"
HEX40 = re.compile(r"^[a-f0-9]{40}$")
PROVENANCE = "DELEGATED_AGENT_EXECUTED_2026-12-18"
ROLE_VOCABULARY = {"PRODUCER", "VALIDATOR", "CONSUMER", "TRANSFORMER", "TEST", "FIXTURE",
                   "DOCUMENTATION", "SCHEMA_DEFINITION", "REGISTRY_METADATA",
                   "EXECUTION_EVIDENCE", "UNDETERMINED"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def git_hash_object(path):
    result = subprocess.run(["git", "-C", str(ROOT), "hash-object", str(path)],
                            check=True, capture_output=True)
    return result.stdout.decode("ascii").strip()


class RecordTypeSemanticRolesTests(unittest.TestCase):
    def setUp(self):
        self.report = read(ARTIFACT)
        self.anchor = read(ANCHOR)
        self.census = read(CENSUS)
        self.index = read(INDEX)

    def test_review_scope_and_identity(self):
        self.assertEqual(self.report["schema"], "oaif.record-type-semantic-roles/1")
        self.assertEqual(self.report["status"], "REVIEW_INPUT_ONLY")
        self.assertIs(self.report["normative_admission"], False)
        self.assertEqual(self.report["provenance"], PROVENANCE)
        self.assertEqual(self.report["census_input"],
                         "governance/record-type-caller-evidence-2026-12-17.json")
        self.assertEqual(set(self.report["sources"]), set(self.census["sources"]))
        for name, row in self.report["sources"].items():
            self.assertEqual(row["commit"], self.census["sources"][name]["commit"])
        self.assertTrue(self.report["limitations"])

    def test_generator_exists_and_declares_the_same_scope(self):
        self.assertTrue(GENERATOR.is_file(), "semantic role generator is missing")
        source = GENERATOR.read_text(encoding="utf-8")
        self.assertIn(PROVENANCE, source)
        self.assertIn("oaif.record-type-semantic-roles/1", source)

    def test_every_census_pair_has_exactly_one_role_row(self):
        census_pairs = set()
        for record in self.census["records"]:
            for repository, rows in record["repositories"].items():
                for row in rows:
                    census_pairs.add((record["record_type"], repository, row["path"]))
        reported = {(row["record_type"], row["repository"], row["path"])
                    for row in self.report["records"]}
        self.assertEqual(len(reported), len(self.report["records"]),
                         "duplicate (record_type, repository, path) rows")
        self.assertEqual(reported, census_pairs,
                         "artifact rows and census pairs must agree exactly")
        self.assertEqual(self.report["summary"]["caller_pairs"], len(census_pairs))

    def test_every_role_row_is_evidence_backed_or_explicitly_undetermined(self):
        for row in self.report["records"]:
            self.assertTrue(HEX40.match(row["git_blob"]), row["path"])
            if row["role"] == "UNDETERMINED":
                self.assertTrue(row.get("missing_evidence"),
                                f"UNDETERMINED without a reason: {row['path']}")
                self.assertNotIn("lines", row)
                continue
            for part in row["role"].split("+"):
                self.assertIn(part, ROLE_VOCABULARY, f"role outside vocabulary: {part}")
            self.assertTrue(row.get("basis"), f"role without basis: {row['path']}")
            lines = row.get("lines")
            self.assertTrue(lines, f"determined role without evidence lines: {row['path']}")
            for evidence in lines:
                self.assertGreater(evidence["line"], 0)
                self.assertIn(evidence["role"], ROLE_VOCABULARY)
                self.assertTrue(evidence["quote"].strip())
            cited = {e["line"] for e in lines}
            self.assertTrue(cited, row["path"])

    def test_sdk_mirror_rows_inherit_a_recorded_root_module(self):
        for row in self.report["records"]:
            if row["path"].startswith("sdk/"):
                self.assertTrue(row["sdk_mirror"], row["path"])
                self.assertIn("mirror_of", row, row["path"])
                self.assertFalse(row["mirror_of"].startswith("sdk/"), row["path"])
            else:
                self.assertFalse(row.get("sdk_mirror"), row["path"])

    def test_summary_counts_match_the_rows(self):
        summary = self.report["summary"]
        determined = sum(1 for r in self.report["records"] if r["role"] != "UNDETERMINED")
        self.assertEqual(summary["roles_determined"], determined)
        self.assertEqual(summary["roles_undetermined"],
                         len(self.report["records"]) - determined)
        counts = {}
        for row in self.report["records"]:
            if row["role"] == "UNDETERMINED":
                continue
            for part in row["role"].split("+"):
                counts[part] = counts.get(part, 0) + 1
        self.assertEqual(summary["role_counts"], dict(sorted(counts.items())))
        for repository, totals in summary["per_repository"].items():
            rows = [r for r in self.report["records"] if r["repository"] == repository]
            self.assertEqual(totals["pairs"], len(rows))
            self.assertEqual(totals["determined"] + totals["undetermined"], len(rows))

    def test_count_reconciliation_arithmetic_matches_the_inputs(self):
        reconciliation = self.report["count_reconciliation"]

        def count_keys(node):
            total = 0
            if isinstance(node, dict):
                for key, value in node.items():
                    total += (key == "record_type") + count_keys(value)
            elif isinstance(node, list):
                total += sum(count_keys(value) for value in node)
            return total

        occurrences = count_keys(self.index)
        self.assertEqual(reconciliation["index_record_type_key_occurrences"], occurrences)
        self.assertEqual(reconciliation["index_record_entries"], len(self.index["records"]))
        self.assertEqual(reconciliation["index_absent_anchor_references"],
                         len(self.index["absent_anchor_references"]))
        self.assertEqual(reconciliation["census_record_types"], len(self.census["records"]))
        self.assertEqual(occurrences,
                         reconciliation["index_record_entries"]
                         + reconciliation["index_absent_anchor_references"])
        self.assertEqual(reconciliation["census_record_types"],
                         reconciliation["index_record_entries"])
        self.assertEqual(len(reconciliation["absent_anchor_findings"]),
                         len(self.index["absent_anchor_references"]))
        for finding in reconciliation["absent_anchor_findings"]:
            self.assertTrue(finding["finding"])
        verification = reconciliation["bound_commit_verification"]
        self.assertEqual(set(verification), set(self.census["sources"]))
        for name, row in verification.items():
            self.assertTrue(row["commit_exists"])
            self.assertTrue(row["ancestor_of_origin_main"])
            self.assertEqual(row["bound_commit"], self.census["sources"][name]["commit"])
            self.assertTrue(HEX40.match(row["origin_main_head"]))

    def test_anchor_register_pins_the_current_artifact_content(self):
        self.assertEqual(self.anchor["schema"], "oaif.record-type-semantic-role-anchor/1")
        self.assertIs(self.anchor["normative_admission"], False)
        self.assertEqual(self.anchor["provenance"], PROVENANCE)
        pins = {row["path"]: row["git_blob"] for row in self.anchor["anchors"]}
        self.assertIn(ARTIFACT.relative_to(ROOT).as_posix(), pins)
        self.assertEqual(pins[ARTIFACT.relative_to(ROOT).as_posix()],
                         git_hash_object(ARTIFACT),
                         "anchor register no longer pins the committed artifact content")

    def test_artifact_declares_no_absolute_sibling_paths(self):
        """The artifact must stay portable: no machine-specific checkout paths."""
        text = ARTIFACT.read_text(encoding="utf-8")
        for pattern in (r'"[A-Za-z]:[\\/]', r'"/home/', r'"/Users/'):
            self.assertNotRegex(text, pattern,
                                "absolute filesystem path recorded in the artifact")


class ReconcileCountsTests(unittest.TestCase):
    """Exercise live reconciliation using real inputs and hermetic Git boundaries."""

    ALTERNATE = "tests/zarc-contract-package.test.mjs"

    def setUp(self):
        self.index = read(INDEX)
        self.census = read(CENSUS)
        self.checkouts = {name: str(ROOT / "unused-checkouts" / name)
                          for name in self.census["sources"]}
        self.objects = {}
        for row in self.index["absent_anchor_references"]:
            repo = self.checkouts[row["repo"]]
            source = self.index["source_revisions"][
                "ZARC" if row["repo"] == generator.REPO_ZARC else "ZARC-Studio"]
            commit = self.census["sources"][row["repo"]]["commit"]
            for revision in (source, commit):
                self.objects[repo, f"{revision}:{row['path']}"] = False
                if row["repo"] == generator.REPO_ZARC:
                    self.objects[repo, f"{revision}:simulation/{row['path']}"] = True
        self.studio_row = next(row for row in self.index["absent_anchor_references"]
                               if row["repo"] == generator.REPO_STUDIO)
        self.studio_record = next(record for record in self.census["records"]
                                  if record["record_type"] == self.studio_row["record_type"])
        self.alternate_entry = next(entry for entry in
                                    self.studio_record["repositories"][generator.REPO_STUDIO]
                                    if entry["path"] == self.ALTERNATE)
        studio = self.checkouts[generator.REPO_STUDIO]
        commit = self.census["sources"][generator.REPO_STUDIO]["commit"]
        self.objects[studio, f"{commit}:{self.ALTERNATE}"] = True
        self.history_query = (studio, "log", "--oneline", commit, "--",
                              self.studio_row["path"])
        self.git_outputs = {self.history_query: ""}
        self.ancestor_commands = []
        for name, repo in self.checkouts.items():
            commit = self.census["sources"][name]["commit"]
            self.objects[repo, f"{commit}^{{commit}}"] = True
            self.git_outputs[repo, "rev-parse", "origin/main"] = commit + "\n"
            self.ancestor_commands.append(["git", "-C", repo, "merge-base",
                                           "--is-ancestor", commit, "origin/main"])
        self.exists = self.enterContext(mock.patch.object(
            generator, "object_exists", side_effect=lambda *key: self.objects[key]))
        self.enterContext(mock.patch.object(
            generator, "git", side_effect=lambda *key: self.git_outputs[key]))
        self.enterContext(mock.patch.object(
            generator.subprocess, "run", side_effect=self.run_ancestor_check))

    def run_ancestor_check(self, command, **kwargs):
        self.assertIn(command, self.ancestor_commands)
        self.assertEqual(kwargs, {"capture_output": True})
        return subprocess.CompletedProcess(command, 0)

    def reconcile(self):
        return generator.reconcile_counts(self.index, self.census, self.checkouts)

    def assert_zarc_predicate_refused(self, prefixed, at_source):
        for row in self.index["absent_anchor_references"]:
            if row["repo"] != generator.REPO_ZARC:
                continue
            with self.subTest(record_type=row["record_type"], path=row["path"]):
                revision = (self.index["source_revisions"]["ZARC"] if at_source else
                            self.census["sources"][generator.REPO_ZARC]["commit"])
                path = f"simulation/{row['path']}" if prefixed else row["path"]
                key = self.checkouts[generator.REPO_ZARC], f"{revision}:{path}"
                message = (f"prefixed path unexpectedly absent at {revision}: {path}"
                           if prefixed else
                           f"bare path unexpectedly present at {revision}: {path}")
                with mock.patch.dict(self.objects, {key: not prefixed}):
                    with self.assertRaisesRegex(RuntimeError, re.escape(message)):
                        self.reconcile()

    def test_prefixed_path_must_exist_at_index_source(self):
        self.assert_zarc_predicate_refused(prefixed=True, at_source=True)

    def test_prefixed_path_must_exist_at_census_commit(self):
        self.assert_zarc_predicate_refused(prefixed=True, at_source=False)

    def test_bare_path_must_be_absent_at_index_source(self):
        self.assert_zarc_predicate_refused(prefixed=False, at_source=True)

    def test_bare_path_must_be_absent_at_census_commit(self):
        self.assert_zarc_predicate_refused(prefixed=False, at_source=False)

    def test_current_index_resolves_exactly_four_diagnostics_without_output_changes(self):
        expected = [
            ("zarc.p01-demand/1", generator.REPO_ZARC,
             "virtual-lab/models/vehicle-plant/p01_thermal.py",
             "simulation/virtual-lab/models/vehicle-plant/p01_thermal.py"),
            ("zarc.p01-grant-host-timing/1", generator.REPO_ZARC,
             "renode/p01_plant.py", "simulation/renode/p01_plant.py"),
            ("zarc.p01-sustained-demand/1", generator.REPO_ZARC,
             "virtual-lab/models/vehicle-plant/p01_thermal.py",
             "simulation/virtual-lab/models/vehicle-plant/p01_thermal.py"),
            ("synthetic.one-to-many-delivery", generator.REPO_STUDIO,
             "tests/zarc-contract-consumption.test.mjs", self.ALTERNATE),
        ]
        self.assertEqual([(row["record_type"], row["repo"], row["path"])
                          for row in self.index["absent_anchor_references"]],
                         [row[:3] for row in expected])
        result = self.reconcile()
        self.assertEqual(result["absent_anchor_findings"],
                         read(ARTIFACT)["count_reconciliation"]["absent_anchor_findings"])
        for finding, (record_type, name, path, alternate) in zip(
                result["absent_anchor_findings"], expected):
            self.assertEqual((finding["record_type"], finding["repository"],
                              finding["recorded_path"]), (record_type, name, path))
            self.assertIn(alternate, finding["finding"])
        # Every configured predicate must actually be checked, not merely assumed.
        for key in self.objects:
            self.exists.assert_any_call(*key)
        source = self.index["source_revisions"]["ZARC-Studio"]
        self.assertNotIn(mock.call(self.checkouts[generator.REPO_STUDIO],
                                   f"{source}:{self.ALTERNATE}"), self.exists.call_args_list)

    def test_missing_alternate_census_entry_is_refused(self):
        self.studio_record["repositories"][generator.REPO_STUDIO].remove(self.alternate_entry)
        with self.assertRaisesRegex(RuntimeError, "alternative consumer test absent from census"):
            self.reconcile()

    def test_alternate_census_entry_for_another_record_type_is_refused(self):
        self.studio_record["record_type"] = "unrelated.record/1"
        with self.assertRaisesRegex(RuntimeError, "alternative consumer test absent from census"):
            self.reconcile()

    def test_alternate_census_entry_without_actual_occurrences_is_refused(self):
        for change in ({"lines": []}, {"match_count": 0}):
            with self.subTest(change=change), mock.patch.dict(self.alternate_entry, change):
                with self.assertRaisesRegex(RuntimeError,
                                            "alternative consumer test absent from census"):
                    self.reconcile()

    def test_missing_alternate_file_at_census_commit_is_refused(self):
        repo = self.checkouts[generator.REPO_STUDIO]
        commit = self.census["sources"][generator.REPO_STUDIO]["commit"]
        self.objects[repo, f"{commit}:{self.ALTERNATE}"] = False
        with self.assertRaisesRegex(RuntimeError,
                                    "alternative consumer test unexpectedly absent at"):
            self.reconcile()

    def test_present_phantom_path_is_refused_at_either_revision(self):
        repo = self.checkouts[generator.REPO_STUDIO]
        revisions = (self.index["source_revisions"]["ZARC-Studio"],
                     self.census["sources"][generator.REPO_STUDIO]["commit"])
        for revision in revisions:
            with self.subTest(revision=revision):
                key = repo, f"{revision}:{self.studio_row['path']}"
                with mock.patch.dict(self.objects, {key: True}):
                    with self.assertRaisesRegex(RuntimeError, "phantom path unexpectedly present"):
                        self.reconcile()

    def test_phantom_path_with_history_is_not_reidentified_as_the_alternate(self):
        self.git_outputs[self.history_query] = "abc123 historical phantom path\n"
        with self.assertRaisesRegex(RuntimeError, "phantom path has history"):
            self.reconcile()


if __name__ == "__main__":
    unittest.main()