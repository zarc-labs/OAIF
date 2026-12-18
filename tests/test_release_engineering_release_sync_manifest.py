# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only boundaries of the synchronized-release manifest tooling."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from governance.release_sync_manifest import (
    ARTIFACT_CLASSES, ARTIFACT_NAMES, ARTIFACT_STATES, BASE_LIMITATIONS,
    IMMUTABLE_IDENTITY_SCHEME, PREREQUISITES, REPOSITORY_ORDER, RELEASE_APPROVAL,
    SCHEMA, SIBLING_SOURCES, build_manifest, canonical_bytes, load_record,
    observe_repository, sibling_reference, sibling_source, structural_refusals,
    verify_manifest, main,
)

ROOT = Path(__file__).resolve().parents[1]

# Keys that must never be true in a track-built record: no admission, approval,
# publication authorization, performed release or consumer cutover is claimed.
NEVER_TRUE_KEYS = (
    "normative_admission", "release_approved", "compatibility_approved",
    "production_publication_authorized", "cutover_authorized", "performed_by_track",
    "release_performed",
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


def make_sibling_repository(root, version="0.0.0-track-test", dependency="requirements\n"):
    """Create a throwaway Git repository standing in for a read-only sibling."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "package.json").write_text(
        json.dumps({"name": "track-test-sibling", "version": version}) + "\n",
        encoding="utf-8", newline="")
    (root / "requirements.txt").write_text(dependency, encoding="utf-8", newline="")

    def git(*arguments):
        subprocess.run(["git", "-C", str(root), "-c", "core.autocrlf=false",
                        "-c", "user.email=track-test@invalid.example",
                        "-c", "user.name=release-engineering Track Test",
                        "-c", "commit.gpgsign=false", *arguments],
                       check=True, capture_output=True, timeout=120)

    git("init", "-q")
    git("add", "--", "package.json", "requirements.txt")
    git("commit", "-q", "-m", "track test sibling fixture")
    return root


def absent_environment(**overrides):
    """Environment pointing both siblings at paths that cannot exist."""
    environment = dict(os.environ)
    environment.update(overrides)
    return environment


class ReleaseSyncManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = head_revision()
        cls.temp = tempfile.TemporaryDirectory(prefix="release-engineering-manifest-")
        cls.added = tempfile.mkdtemp(dir=cls.temp.name, prefix="missing-")
        cls.environment = absent_environment(
            ZARC_ROOT=str(Path(cls.added) / "zarc-absent"),
            STUDIO_ROOT=str(Path(cls.added) / "studio-absent"))
        cls.manifest = build_manifest(cls.revision, cls.environment)
        cls.raw = canonical_bytes(cls.manifest)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_build_is_deterministic_and_round_trips(self):
        again = canonical_bytes(build_manifest(self.revision, self.environment))
        self.assertEqual(again, self.raw)
        self.assertFalse(self.raw.endswith(b"\r\n") or b"\r" in self.raw)
        self.assertTrue(self.raw.endswith(b"\n"))
        self.assertEqual(load_record(self.raw)["schema"], SCHEMA)
        result = verify_manifest(self.raw, self.revision, self.environment)
        self.assertEqual(result["integrity"], "PASS")
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["manifest_sha256"], result["expected_sha256"])
        self.assertEqual(result["physical_qualification"], "OUTSTANDING")
        self.assertEqual(result["source_authentication"], "NOT VERIFIED")

    def test_review_only_boundaries_are_always_stated(self):
        self.assertEqual(self.manifest["schema"], SCHEMA)
        self.assertEqual(self.manifest["status"], "MANIFEST_PREPARED_REVIEW_ONLY")
        self.assertEqual(self.manifest["scope"], "REVIEW_ONLY_MANIFEST_PREPARATION")
        self.assertIs(self.manifest["release_performed"], False)
        self.assertIs(self.manifest["production_publication_authorized"], False)
        self.assertIs(self.manifest["normative_admission"], False)
        self.assertEqual(self.manifest["release_approval"]["state"], "NOT_AUTHORIZED")
        self.assertEqual(self.manifest["release_approval"]["physical_qualification"], "OUTSTANDING")
        self.assertIs(self.manifest["release_approval"]["performed_by_track"], False)
        self.assertIn("physical qualification is outstanding",
                      self.manifest["release_approval"]["required_statement"].lower())
        self.assertEqual(self.manifest["summary"]["releases_approved"], 0)
        self.assertEqual(self.manifest["summary"]["normative_admitted"], 0)
        self.assertEqual(never_true_violations(self.manifest), [])
        self.assertEqual(structural_refusals(self.manifest), [])
        self.assertEqual(self.manifest["release_approval"], dict(RELEASE_APPROVAL))

    def test_absent_siblings_are_skipped_with_an_explicit_reason(self):
        for name in ("zarc", "zarc-studio"):
            row = self.manifest["source_revisions"][name]
            self.assertEqual(row["state"], "SKIPPED")
            self.assertIn(SIBLING_SOURCES[name][0], row["reason"])
            self.assertIsNone(row["commit"])
            self.assertEqual(self.manifest["version_identities"][name]["state"], "SKIPPED")
            self.assertEqual(self.manifest["dependency_manifests"][name]["state"], "SKIPPED")
            self.assertTrue(any(row["reason"] in limitation
                                for limitation in self.manifest["known_limitations"]))
        self.assertEqual(self.manifest["summary"]["repositories_observed"], 1)
        self.assertEqual(self.manifest["summary"]["repositories_skipped"], 2)
        self.assertEqual(self.manifest["source_revisions"]["oaif"]["state"], "OBSERVED")
        self.assertEqual(self.manifest["source_revisions"]["oaif"]["commit"], self.revision)

    def test_observed_sibling_reports_version_and_dependency_identities(self):
        with tempfile.TemporaryDirectory(dir=self.temp.name) as workspace:
            zarc = make_sibling_repository(Path(workspace) / "zarc", version="9.9.9-test")
            studio = make_sibling_repository(Path(workspace) / "studio", version="8.8.8-test")
            environment = absent_environment(ZARC_ROOT=str(zarc), STUDIO_ROOT=str(studio))
            manifest = build_manifest(self.revision, environment)
            self.assertEqual(manifest["source_revisions"]["zarc"]["state"], "OBSERVED")
            self.assertEqual(manifest["version_identities"]["zarc"]["declared_version"], "9.9.9-test")
            self.assertEqual(manifest["version_identities"]["zarc"]["source"], "package.json")
            self.assertEqual(manifest["version_identities"]["zarc-studio"]["declared_version"],
                             "8.8.8-test")
            row = manifest["dependency_manifests"]["zarc"]["manifests"][0]
            self.assertEqual(row["path"], "requirements.txt")
            self.assertEqual(row["state"], "OBSERVED")
            self.assertEqual(row["bytes"], len(b"requirements\n"))
            self.assertEqual(row["sha256"], hashlib.sha256(b"requirements\n").hexdigest())
            self.assertEqual(manifest["summary"]["repositories_skipped"], 0)
            self.assertEqual(verify_manifest(canonical_bytes(manifest), self.revision,
                                             environment)["integrity"], "PASS")

    def test_oaif_version_identity_is_a_target_not_an_approval(self):
        version = self.manifest["version_identities"]["oaif"]
        self.assertEqual(version["state"], "OBSERVED_TARGET_NOT_APPROVED")
        self.assertEqual(version["source"], "governance/project-policy-decision.json")
        self.assertEqual(version["declared_version"], "1.0.0")
        self.assertEqual(version["versioning"], "SemVer 2.0.0")
        self.assertIn("owner act", version["interpretation"])

    def test_artifact_classes_cover_the_plan_scope_without_claiming_builds(self):
        self.assertEqual(len(ARTIFACT_NAMES), len(set(ARTIFACT_NAMES)))
        for name in ("SOURCE_RELEASE", "SDK_PACKAGE", "NATIVE_BINARY", "STUDIO_INSTALLER",
                     "DOCUMENTATION", "DEPENDENCY_MANIFEST", "SBOM", "PROVENANCE_AND_SIGNATURE",
                     "TEST_RESULTS", "COMPATIBILITY_MATRIX", "KNOWN_LIMITATIONS",
                     "RELEASE_NOTES"):
            self.assertIn(name, ARTIFACT_NAMES)
        for row in self.manifest["artifact_classes"]:
            self.assertIn(row["state"], ARTIFACT_STATES)
            self.assertTrue(row["producer"] and row["limitation"])
            if row["state"] == "PENDING_PREREQUISITE":
                self.assertTrue(row["prerequisite"])
            self.assertNotIn(row["state"], ("BUILT", "PUBLISHED", "APPROVED"))
        producers = {row["artifact"]: row["producer"] for row in ARTIFACT_CLASSES}
        self.assertIn("publication-infrastructure", producers["SBOM"])
        self.assertIn("publication-infrastructure", producers["PROVENANCE_AND_SIGNATURE"])
        self.assertEqual(self.manifest["immutable_identity_scheme"],
                         dict(IMMUTABLE_IDENTITY_SCHEME))
        self.assertEqual(IMMUTABLE_IDENTITY_SCHEME["algorithm"], "sha256")
        self.assertEqual(IMMUTABLE_IDENTITY_SCHEME["signing"], "NOT_PERFORMED")
        self.assertEqual(self.manifest["summary"]["artifact_classes"], len(ARTIFACT_NAMES))

    def test_prerequisites_and_known_limitations_are_recorded(self):
        joined = " ".join(PREREQUISITES)
        self.assertIn("publication-infrastructure", joined)
        self.assertIn("#1347", joined)
        self.assertIn("#632", joined)
        self.assertIn("physical qualification", " ".join(BASE_LIMITATIONS).lower())
        self.assertTrue(self.manifest["prerequisites"])
        self.assertTrue(all(row for row in self.manifest["known_limitations"]))
        self.assertEqual(self.manifest["synchronized_release_group"]["state"], "NOT_FORMED")

    def test_observed_identities_areImmutableDigestReferences(self):
        contracts = self.manifest["observed_identities"]["registered_draft_contracts"]
        self.assertTrue(contracts)
        self.assertEqual(contracts, sorted(contracts, key=lambda row: (row["contract"], row["role"], row["path"])))
        for row in contracts:
            self.assertEqual(len(row["version_identity"].split("@")), 2)
            if row["state"] == "OBSERVED":
                self.assertEqual(len(row["sha256"]), 64)
                self.assertEqual(len(row["git_blob"]), 40)
                self.assertGreater(row["bytes"], 0)
            else:
                self.assertIsNone(row["sha256"])
        candidate = self.manifest["observed_identities"]["review_candidate"]
        self.assertEqual(candidate["state"], "EXPERIMENTAL_REVIEW_ONLY")
        self.assertIs(candidate["normative_admission"], False)
        self.assertIs(candidate["production_qualification"], False)

    def test_tampered_manifest_is_refused(self):
        tampered = json.loads(self.raw.decode("utf-8"))
        tampered["summary"]["releases_approved"] = 1
        raw = canonical_bytes(tampered)
        result = verify_manifest(raw, self.revision, self.environment)
        self.assertEqual(result["integrity"], "FAIL")
        self.assertIn("section differs: summary", result["errors"])
        self.assertNotEqual(result["manifest_sha256"], result["expected_sha256"])
        dropped = {key: value for key, value in tampered.items() if key != "prerequisites"}
        self.assertIn("top-level field set differs from a freshly derived manifest",
                      verify_manifest(canonical_bytes(dropped), self.revision,
                                      self.environment)["errors"])

    def test_boundary_violations_are_refused(self):
        for key, value in (("release_performed", True),
                           ("production_publication_authorized", True),
                           ("normative_admission", True)):
            record = json.loads(self.raw.decode("utf-8"))
            record[key] = value
            self.assertTrue(structural_refusals(record), key)
            self.assertEqual(verify_manifest(canonical_bytes(record), self.revision,
                                             self.environment)["integrity"], "FAIL")
        record = json.loads(self.raw.decode("utf-8"))
        record["release_approval"]["physical_qualification"] = "COMPLETE"
        errors = structural_refusals(record)
        self.assertTrue(any("physical qualification OUTSTANDING" in error for error in errors))
        record = json.loads(self.raw.decode("utf-8"))
        record["release_approval"]["state"] = "APPROVED"
        self.assertTrue(any("NOT_AUTHORIZED" in error for error in structural_refusals(record)))
        record = json.loads(self.raw.decode("utf-8"))
        record["artifact_classes"][0]["state"] = "BUILT"
        self.assertTrue(any("invalid artifact state" in error
                            for error in structural_refusals(record)))
        record = json.loads(self.raw.decode("utf-8"))
        record["artifact_classes"][0]["artifact"] = "NOT_AN_ARTIFACT"
        self.assertTrue(any("unknown artifact class" in error
                            for error in structural_refusals(record)))
        self.assertNotIn("APPROVED", {row["state"] for row in self.manifest["artifact_classes"]})

    def test_invalid_commit_is_refused(self):
        for bad in ("0" * 39, "0" * 41, "Z" * 40, "", None, 8 * "0"):
            with self.assertRaises((ValueError, TypeError)):
                build_manifest(bad, self.environment)
        with self.assertRaises(ValueError):
            verify_manifest(self.raw, "0" * 40, self.environment)

    def test_sibling_reference_resolution_and_source_labels(self):
        self.assertEqual(sibling_reference("zarc", {}), ("ZARC_ROOT", "../../ZARC"))
        self.assertEqual(sibling_reference("zarc-studio", {}), ("STUDIO_ROOT", "../../ZARC-Studio"))
        self.assertEqual(sibling_reference("zarc", {"ZARC_ROOT": "  /tmp/elsewhere  "}),
                         ("ZARC_ROOT", "/tmp/elsewhere"))
        self.assertEqual(sibling_reference("zarc", {"ZARC_ROOT": "   "}),
                         ("ZARC_ROOT", "../../ZARC"))
        self.assertEqual(sibling_source("zarc", {}), "default-relative-path")
        self.assertEqual(sibling_source("zarc", {"ZARC_ROOT": "/tmp/x"}), "ZARC_ROOT")

    def test_cli_build_verify_and_check_exit_codes(self):
        # The CLI resolves sibling roots from the ambient environment, so compare
        # against an ambient-environment build rather than the fixture manifest.
        ambient = canonical_bytes(build_manifest(self.revision))
        with tempfile.TemporaryDirectory(dir=self.temp.name) as workspace:
            path = Path(workspace) / "manifest.json"
            self.assertEqual(main(["build", "--commit", self.revision, "--output", str(path)]), 0)
            self.assertEqual(path.read_bytes(), ambient)
            self.assertEqual(main(["verify", "--commit", self.revision, "--manifest", str(path)]), 0)
            tampered = json.loads(path.read_bytes().decode("utf-8"))
            tampered["status"] = "RELEASE_APPROVED"
            path.write_bytes(canonical_bytes(tampered))
            self.assertEqual(main(["verify", "--commit", self.revision, "--manifest", str(path)]), 1)
            with self.assertRaises(SystemExit) as exited:
                main(["build", "--commit", "nope", "--output", str(Path(workspace) / "x.json")])
            self.assertEqual(exited.exception.code, 1)

    def test_repository_order_is_stable(self):
        self.assertEqual(tuple(REPOSITORY_ORDER), ("oaif", "zarc", "zarc-studio"))
        self.assertEqual(tuple(self.manifest["source_revisions"]), REPOSITORY_ORDER)
        observation = observe_repository("oaif", self.revision, self.environment)
        self.assertEqual(observation["state"], "OBSERVED")
        self.assertEqual(observation["identity_basis"],
                         "COMMITTED_GIT_OBJECTS_AT_EXACT_REVISION")


if __name__ == "__main__":
    unittest.main()
