# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only boundaries of the consumer compatibility matrix tooling."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid

from governance.compatibility_matrix import (
    COMPATIBILITY_RULES, CONSUMERS, CONSUMER_ORDER, KNOWN_LIMITATIONS, PREREQUISITES,
    RELEASE_APPROVAL, ROLLBACK_NOTES, SCHEMA, STATUS, build_matrix, canonical_bytes,
    evaluate_pairing, structural_refusals, verify_matrix, main,
)
from governance.release_sync_manifest import SCHEMA as MANIFEST_SCHEMA

ROOT = Path(__file__).resolve().parents[1]

NEVER_TRUE_KEYS = (
    "normative_admission", "release_approved", "compatibility_approved",
    "production_publication_authorized", "cutover_authorized", "performed_by_track",
)


def head_revision():
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT,
                                   text=True).strip()


def never_true_violations(record, path="$"):
    found = []
    if isinstance(record, dict):
        for key, value in record.items():
            if key in NEVER_TRUE_KEYS and value is True:
                found.append(f"{path}.{key}")
            found.extend(never_true_violations(value, f"{path}.{key}"))
    elif isinstance(record, list):
        for index, value in enumerate(record):
            found.extend(never_true_violations(value, f"{path}[{index}]"))
    return found


def make_sibling_repository(root, version="0.0.0-track-test"):
    """Create a throwaway Git repository standing in for a read-only sibling."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "package.json").write_text(
        json.dumps({"name": "track-test-sibling", "version": version}) + "\n",
        encoding="utf-8", newline="")

    def git(*arguments):
        subprocess.run(["git", "-C", str(root), "-c", "core.autocrlf=false",
                        "-c", "user.email=track-test@invalid.example",
                        "-c", "user.name=release-engineering Track Test",
                        "-c", "commit.gpgsign=false", *arguments],
                       check=True, capture_output=True, timeout=120)

    git("init", "-q")
    git("add", "--", "package.json")
    git("commit", "-q", "-m", "track test sibling fixture")
    return root


def absent_environment():
    workspace = Path(tempfile.gettempdir()) / f"release-engineering-matrix-absent-{os.getpid()}-{uuid.uuid4().hex}"
    environment = dict(os.environ)
    environment["ZARC_ROOT"] = str(workspace / "zarc-absent")
    environment["STUDIO_ROOT"] = str(workspace / "studio-absent")
    return environment


class CompatibilityMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()
        cls.temp = tempfile.TemporaryDirectory(prefix="release-engineering-matrix-")
        cls.environment = absent_environment()
        cls.matrix = build_matrix(cls.revision, cls.environment)
        cls.raw = canonical_bytes(cls.matrix)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_build_is_deterministic_and_round_trips(self):
        self.assertEqual(canonical_bytes(build_matrix(self.revision, self.environment)), self.raw)
        self.assertNotIn(b"\r", self.raw)
        self.assertTrue(self.raw.endswith(b"\n"))
        result = verify_matrix(self.raw, self.revision, self.environment)
        self.assertEqual(result["integrity"], "PASS")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["matrix_sha256"], result["expected_sha256"])
        self.assertEqual(result["compatibility_approved"], False)
        self.assertEqual(result["physical_qualification"], "OUTSTANDING")
        self.assertEqual(result["source_authentication"], "NOT VERIFIED")

    def test_no_compatibility_is_approved_or_accepted(self):
        self.assertEqual(self.matrix["schema"], SCHEMA)
        self.assertEqual(self.matrix["status"], STATUS)
        self.assertEqual(self.matrix["scope"], "REVIEW_ONLY_COMPATIBILITY_RECORD")
        self.assertIs(self.matrix["normative_admission"], False)
        self.assertIs(self.matrix["compatibility_approved"], False)
        self.assertEqual(self.matrix["consumer_acceptance"], "NOT_RECORDED")
        self.assertEqual(self.matrix["release_approval"], dict(RELEASE_APPROVAL))
        self.assertEqual(self.matrix["release_approval"]["physical_qualification"], "OUTSTANDING")
        self.assertEqual(self.matrix["summary"]["approved_compatibilities"], 0)
        self.assertEqual(self.matrix["summary"]["normative_admitted"], 0)
        self.assertEqual(never_true_violations(self.matrix), [])
        self.assertEqual(structural_refusals(self.matrix), [])
        for row in self.matrix["consumers"]:
            self.assertEqual(row["compatibility_state"], "NOT_ESTABLISHED")
            self.assertEqual(row["migration_state"]["state"], "PENDING_MERGED_CONSUMER_INCREMENT")
            self.assertEqual(row["migration_state"]["consumer_acceptance"], "NOT_RECORDED")
            self.assertIs(row["migration_state"]["cutover_authorized"], False)
            self.assertEqual(row["rollback"]["state"], "NOT_DEFINED_PENDING_RELEASE")
            self.assertIs(row["release_approved"], False)
            self.assertIs(row["normative_admission"], False)
            for candidate in row["contract_candidates"]:
                self.assertEqual(candidate["compatibility"], "REVIEW_CANDIDATE_ONLY")
                self.assertIs(candidate["normative_admission"], False)

    def test_consumer_set_and_rules_are_recorded(self):
        self.assertEqual([row["consumer"] for row in self.matrix["consumers"]], list(CONSUMER_ORDER))
        self.assertEqual(sorted(CONSUMERS), ["zarc-runtime", "zarc-studio"])
        self.assertEqual(self.matrix["compatibility_rules"], list(COMPATIBILITY_RULES))
        self.assertTrue(any("physical qualification" in rule for rule in COMPATIBILITY_RULES))
        self.assertTrue(any("rollback" in note.lower() for note in ROLLBACK_NOTES))
        self.assertEqual(self.matrix["rollback_notes"], list(ROLLBACK_NOTES))
        self.assertEqual(self.matrix["known_limitations"], list(KNOWN_LIMITATIONS))
        self.assertEqual(self.matrix["prerequisites"], list(PREREQUISITES))
        joined = " ".join(PREREQUISITES)
        self.assertIn("#1347", joined)
        self.assertIn("#632", joined)
        for row in self.matrix["consumers"]:
            self.assertEqual(row["repository"], CONSUMERS[row["consumer"]]["repository"])
            self.assertTrue(row["migration_state"]["recorded_consumer_prs"])

    def test_absent_siblings_are_skipped_with_an_explicit_reason(self):
        for row in self.matrix["consumers"]:
            observation = row["observation"]
            self.assertEqual(observation["state"], "SKIPPED")
            self.assertIn("sibling checkout absent", observation["reason"])
            self.assertIsNone(observation["commit"])
            self.assertIn(observation["root_source"], ("ZARC_ROOT", "STUDIO_ROOT"))
        self.assertEqual(self.matrix["summary"]["consumers_observed"], 0)
        self.assertEqual(self.matrix["summary"]["consumers_skipped"], 2)
        self.assertEqual(self.matrix["oaif_source"]["commit"], self.revision)
        self.assertEqual(self.matrix["oaif_source"]["current_contract_authority"], "zarc-labs/ZARC")

    def test_contract_candidates_mirror_the_pinned_registry(self):
        candidates = self.matrix["consumers"][0]["contract_candidates"]
        self.assertTrue(candidates)
        self.assertEqual(candidates, sorted(candidates, key=lambda row: row["contract"]))
        identifiers = {row["contract"] for row in candidates}
        self.assertIn("draft.oaif.observation/1", identifiers)
        for row in candidates:
            self.assertEqual(row["status"], "DRAFT")
            self.assertEqual(row["rights_clearance"], "NOT_RECORDED")
            self.assertTrue(row["version_identity"].endswith("@1.0.0"))
            self.assertTrue(row["artifacts"])
            for artifact in row["artifacts"]:
                if artifact["state"] == "OBSERVED":
                    self.assertEqual(len(artifact["sha256"]), 64)
                    self.assertEqual(len(artifact["git_blob"]), 40)

    def test_historical_evidence_pins_are_reported_honestly(self):
        for row in self.matrix["consumers"]:
            self.assertTrue(row["historical_evidence"])
            for record in row["historical_evidence"]:
                self.assertEqual(record["state"], "OBSERVED")
                for pin in record["pins"]:
                    self.assertIn(pin["sibling_presence"], (
                        "PRESENT_AS_COMMIT", "ABSENT_IN_SIBLING", "NOT_APPLICABLE_OAIF_SIDE",
                        "NOT_RECORDED", "NOT_CHECKED"))

    def test_observed_sibling_state_is_reported(self):
        with tempfile.TemporaryDirectory(dir=self.temp.name) as workspace:
            zarc = make_sibling_repository(Path(workspace) / "zarc")
            studio = make_sibling_repository(Path(workspace) / "studio")
            environment = dict(os.environ)
            environment["ZARC_ROOT"] = str(zarc)
            environment["STUDIO_ROOT"] = str(studio)
            matrix = build_matrix(self.revision, environment)
            states = {row["consumer"]: row["observation"]["state"] for row in matrix["consumers"]}
            self.assertEqual(states, {"zarc-runtime": "OBSERVED", "zarc-studio": "OBSERVED"})
            for row in matrix["consumers"]:
                self.assertRegex(row["observation"]["commit"], r"^[0-9a-f]{40}$")
                self.assertEqual(row["compatibility_state"], "NOT_ESTABLISHED")
            self.assertEqual(verify_matrix(canonical_bytes(matrix), self.revision,
                                           environment)["integrity"], "PASS")

    def test_pairing_evaluation_never_claims_compatibility(self):
        report = evaluate_pairing(self.matrix, "zarc-runtime", "draft.oaif.observation/1")
        self.assertIs(report["compatible"], False)
        self.assertEqual(report["evaluation"], "NOT_COMPATIBLE_REVIEW_ONLY")
        self.assertEqual(report["physical_qualification"], "OUTSTANDING")
        self.assertTrue(any("DRAFT" in finding for finding in report["findings"]))
        self.assertTrue(any("physical qualification" in finding for finding in report["findings"]))
        unknown = evaluate_pairing(self.matrix, "zarc-studio", "draft.oaif.not-registered/1")
        self.assertIs(unknown["compatible"], False)
        self.assertTrue(any("not a registered OAIF draft identity" in finding
                            for finding in unknown["findings"]))
        with self.assertRaises(ValueError):
            evaluate_pairing(self.matrix, "unknown-consumer", "draft.oaif.observation/1")

    def test_tampered_matrix_and_boundary_violations_are_refused(self):
        tampered = json.loads(self.raw.decode("utf-8"))
        tampered["summary"]["approved_compatibilities"] = 1
        result = verify_matrix(canonical_bytes(tampered), self.revision, self.environment)
        self.assertEqual(result["integrity"], "FAIL")
        self.assertIn("section differs: summary", result["errors"])
        for key, value in (("compatibility_approved", True), ("normative_admission", True)):
            record = json.loads(self.raw.decode("utf-8"))
            record[key] = value
            self.assertTrue(structural_refusals(record), key)
        record = json.loads(self.raw.decode("utf-8"))
        record["consumers"][0]["compatibility_state"] = "APPROVED_COMPATIBLE"
        self.assertTrue(any("separately reviewed admission transition" in error
                            for error in structural_refusals(record)))
        record = json.loads(self.raw.decode("utf-8"))
        record["release_approval"]["physical_qualification"] = "COMPLETE"
        self.assertTrue(any("physical qualification OUTSTANDING" in error
                            for error in structural_refusals(record)))
        record = json.loads(self.raw.decode("utf-8"))
        record["consumers"] = record["consumers"][:1]
        self.assertTrue(any("consumer set" in error for error in structural_refusals(record)))
        record = json.loads(self.raw.decode("utf-8"))
        record["schema"] = MANIFEST_SCHEMA
        with self.assertRaises(ValueError):
            verify_matrix(canonical_bytes(record), self.revision, self.environment)

    def test_invalid_commit_is_refused(self):
        for bad in ("0" * 39, "Z" * 40, "", None):
            with self.assertRaises((ValueError, TypeError)):
                build_matrix(bad, self.environment)

    def test_cli_exit_codes(self):
        # The CLI resolves sibling roots from the ambient environment.
        ambient = canonical_bytes(build_matrix(self.revision))
        with tempfile.TemporaryDirectory(dir=self.temp.name) as workspace:
            path = Path(workspace) / "matrix.json"
            self.assertEqual(main(["build", "--commit", self.revision, "--output", str(path)]), 0)
            self.assertEqual(path.read_bytes(), ambient)
            self.assertEqual(main(["verify", "--commit", self.revision, "--manifest", str(path)]), 0)
            tampered = json.loads(path.read_bytes().decode("utf-8"))
            tampered["status"] = "COMPATIBILITY_APPROVED"
            path.write_bytes(canonical_bytes(tampered))
            self.assertEqual(main(["verify", "--commit", self.revision, "--manifest", str(path)]), 1)
            self.assertEqual(main(["check", "--commit", self.revision,
                                   "--consumer", "zarc-runtime",
                                   "--contract", "draft.oaif.observation/1"]), 3)
            with self.assertRaises(SystemExit) as exited:
                main(["check", "--commit", self.revision, "--consumer", "nope",
                      "--contract", "draft.oaif.observation/1"])
            self.assertEqual(exited.exception.code, 2)
            with self.assertRaises(SystemExit) as exited:
                main(["build", "--commit", "short", "--output", str(path)])
            self.assertEqual(exited.exception.code, 1)


if __name__ == "__main__":
    unittest.main()
