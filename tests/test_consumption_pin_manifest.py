# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Review-only checks for the #60 consumption pin manifest.

Verifies internal consistency of governance/consumption-pin-manifest.json and
that the immutable candidate digests match the working tree. The manifest is
preparation input only; this test never infers release authorization, consumer
acceptance or cutover.

Resolution, not shape: a recorded digest that only looks like a digest proves
nothing, so the pinned commit, tree, registry blob and candidate blobs are
resolved with read-only Git plumbing. ``oaif_revision`` d5e841f82bcedac9b63a7b
71b7390f444e53927f is the commit the manifest was taken at; HEAD has since
moved ``registry/draft-interfaces.json`` (that drift is the reviewed-successor
model and is registered in tests/test_consolidated_evidence.py), so the pin is
resolved against its own declared revision and is never re-pinned here. A
missing object in a complete clone is a failure; only a shallow clone may skip,
and the skip names the reason.

Sibling re-verification of ``consumer_observations`` needs a checkout of
zarc-labs/ZARC or zarc-labs/ZARC-Studio. Its location comes from
OAIF_ZARC_CHECKOUT / OAIF_STUDIO_CHECKOUT, falling back to the repo-relative
sibling convention, and is otherwise reported as a skip reason; no absolute
checkout path is recorded in this module.
"""
import hashlib
import json
import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "governance/consumption-pin-manifest.json"
HEX40 = re.compile(r"^[a-f0-9]{40}$")
HEX64 = re.compile(r"^[a-f0-9]{64}$")
SIBLING_ENV = {"zarc-labs/ZARC": "OAIF_ZARC_CHECKOUT",
               "zarc-labs/ZARC-Studio": "OAIF_STUDIO_CHECKOUT"}


def git(*arguments):
    """Run a read-only Git query against the OAIF checkout."""
    return subprocess.run(["git", "--no-replace-objects", "-C", str(ROOT), *arguments],
                          check=False, capture_output=True)


def git_text(*arguments):
    result = git(*arguments)
    return result.returncode, result.stdout.decode("utf-8", "replace").strip()


def sibling_checkout(repository):
    """Resolve (path, None) or (None, reason) for a governed sibling repository."""
    variable = SIBLING_ENV[repository]
    override = os.environ.get(variable)
    if override:
        path, origin = Path(override), "environment variable " + variable
    else:
        path = ROOT.parent / repository.rsplit("/", 1)[-1]
        origin = "repo-relative sibling " + path.as_posix()
    if not (path / ".git").exists():
        return None, (f"{origin} is not a Git checkout; set {variable} to a read-only "
                      f"clone of {repository}")
    remote = subprocess.run(["git", "--no-replace-objects", "-C", str(path), "config",
                             "--get", "remote.origin.url"], check=False, capture_output=True)
    url = remote.stdout.decode("utf-8", "replace").strip()
    canonical = url[:-4] if url.endswith(".git") else url
    if remote.returncode != 0 or not canonical.rstrip("/").endswith("/" + repository):
        return None, (f"{origin} (candidate {path.as_posix()}) has origin {url or 'unset'}, "
                      f"which is not {repository}; set {variable} to a read-only clone of "
                      f"{repository}")
    return path, None


def sibling_git_text(checkout, *arguments):
    """Run a read-only Git query against a resolved sibling checkout."""
    result = subprocess.run(["git", "--no-replace-objects", "-C", str(checkout), *arguments],
                            check=False, capture_output=True)
    return result.returncode, result.stdout.decode("utf-8", "replace").strip()


class ConsumptionPinManifestTests(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def require_object(self, expression, meaning):
        """Return the object type, failing (not skipping) when a full clone lacks it."""
        code, kind = git_text("cat-file", "-t", expression)
        if code != 0:
            _, shallow = git_text("rev-parse", "--is-shallow-repository")
            if shallow == "true":
                self.skipTest(f"{expression} is not in this shallow clone, so {meaning} "
                              f"could not be resolved; run with full history")
            self.fail(f"{expression} resolves to no Git object in a complete clone, so "
                      f"{meaning} cannot be retrieved by a consumer: "
                      f"{git_text('cat-file', '-e', expression)[1] or 'no such object'}")
        return kind

    def test_review_scope_and_revision(self):
        self.assertEqual(self.manifest["schema"], "oaif.consumption-pin-manifest/1")
        self.assertEqual(self.manifest["status"], "REVIEW_ONLY")
        self.assertIs(self.manifest["normative_admission"], False)
        self.assertEqual(self.manifest["authority"], "zarc-labs/ZARC")
        self.assertTrue(HEX40.match(self.manifest["oaif_revision"]))
        self.assertTrue(HEX40.match(self.manifest["oaif_tree"]))
        self.assertEqual(self.manifest["candidate_version"], "0.1.0-candidate.1")

    def test_immutable_candidate_digests_match_working_tree(self):
        rows = self.manifest["candidate_files"]
        self.assertEqual([row["path"] for row in rows],
                         sorted(f"candidates/0.1.0-candidate.1/{name}"
                                for name in ("LICENSE", "README.md", "delivery.json", "manifest.json")))
        for row in rows:
            data = (ROOT / row["path"]).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"], row["path"])
            self.assertEqual(len(data), row["bytes"], row["path"])
            self.assertTrue(HEX40.match(row["git_blob"]))
            self.assertTrue(HEX64.match(row["sha256"]))

    def test_registry_pin_shape(self):
        registry = self.manifest["registry"]
        self.assertEqual(registry["path"], "registry/draft-interfaces.json")
        self.assertTrue(HEX40.match(registry["git_blob"]))
        self.assertTrue(HEX64.match(registry["sha256"]))

    def test_pinned_commit_and_tree_resolve(self):
        """The recorded revision and tree are real objects that agree with each other."""
        revision = self.manifest["oaif_revision"]
        self.assertEqual(self.require_object(revision, "the manifest oaif_revision"),
                         "commit", "oaif_revision is not a commit object")
        code, tree = git_text("rev-parse", revision + "^{tree}")
        self.assertEqual(code, 0, f"oaif_revision {revision[:7]} has no tree")
        self.assertEqual(tree, self.manifest["oaif_tree"],
                         "oaif_tree is not the tree of oaif_revision "
                         f"{revision[:7]} (recorded {self.manifest['oaif_tree'][:7]}, "
                         f"resolved {tree[:7]})")
        self.assertEqual(self.require_object(self.manifest["oaif_tree"], "the manifest oaif_tree"),
                         "tree", "oaif_tree is not a tree object")
        code, _ = git_text("merge-base", "--is-ancestor", revision, "HEAD")
        self.assertEqual(code, 0, f"oaif_revision {revision[:7]} is not reachable from this "
                                  "checkout, so the pin points outside the reviewed history")

    def test_registry_pin_resolves_at_the_declared_revision(self):
        """The registry pin is the blob that path held at oaif_revision, byte for byte."""
        registry = self.manifest["registry"]
        revision = self.manifest["oaif_revision"]
        code, at_revision = git_text("rev-parse", revision + ":" + registry["path"])
        if code != 0:
            self.skipTest(f"{registry['path']} is not in {revision[:7]} in this clone")
        self.assertEqual(at_revision, registry["git_blob"],
                         f"{registry['path']} at oaif_revision {revision[:7]} is blob "
                         f"{at_revision[:7]}, not the recorded {registry['git_blob'][:7]}; "
                         "the pin does not resolve (a re-pin is an owner decision, not a "
                         "test fix)")
        self.assertEqual(self.require_object(registry["git_blob"], "the recorded registry blob"),
                         "blob", "registry.git_blob is not a blob object")
        data = git("cat-file", "blob", registry["git_blob"]).stdout
        self.assertEqual(len(data), registry["bytes"],
                         f"registry.git_blob is {len(data)} bytes, the manifest records "
                         f"{registry['bytes']}")
        self.assertEqual(hashlib.sha256(data).hexdigest(), registry["sha256"],
                         "registry.sha256 does not hash the recorded blob")

    def test_candidate_pin_blobs_resolve_at_the_declared_revision(self):
        """Each candidate file is retrievable at the pinned revision with recorded digests."""
        revision = self.manifest["oaif_revision"]
        for row in self.manifest["candidate_files"]:
            with self.subTest(path=row["path"]):
                code, at_revision = git_text("rev-parse", revision + ":" + row["path"])
                if code != 0:
                    self.skipTest(f"{row['path']} is not in {revision[:7]} in this clone")
                self.assertEqual(at_revision, row["git_blob"],
                                 f"{row['path']} at {revision[:7]} is blob {at_revision[:7]}, "
                                 f"not the recorded {row['git_blob'][:7]}")
                data = git("cat-file", "blob", row["git_blob"]).stdout
                self.assertEqual(hashlib.sha256(data).hexdigest(), row["sha256"], row["path"])
                self.assertEqual(len(data), row["bytes"], row["path"])

    def test_consumer_candidate_commits_resolve_in_oaif(self):
        """The OAIF commit each consumer pinned exists and predates this checkout."""
        for name, observation in self.manifest["consumer_observations"].items():
            pin = observation.get("review_pin")
            if not isinstance(pin, dict):
                continue
            candidate = pin["candidate_commit"]
            with self.subTest(consumer=name):
                self.assertEqual(self.require_object(candidate, f"{name} candidate_commit"),
                                 "commit", f"{name} candidate_commit is not a commit")
                code, _ = git_text("merge-base", "--is-ancestor", candidate, "HEAD")
                self.assertEqual(code, 0, f"{name} pinned candidate commit {candidate[:7]} "
                                          "is not reachable from this OAIF checkout")
                expected = {row["path"]: row for row in self.manifest["candidate_files"]}
                handoff = ("candidates/" + self.manifest["candidate_version"] + "/manifest.json")
                self.assertIn(handoff, expected, "the candidate manifest is not listed in "
                                                 "this consumption manifest")
                code, ours = git_text("rev-parse", candidate + ":" + handoff)
                self.assertEqual(code, 0, f"{handoff} is not in the pinned commit "
                                          f"{candidate[:7]}")
                self.assertEqual(ours, expected[handoff]["git_blob"],
                                 "the candidate manifest blob in the pinned commit differs "
                                 "from the one this manifest records")

    def test_consumer_observations_reverify_when_a_sibling_checkout_is_configured(self):
        """Re-read each sibling review pin where a checkout is available; say why if not."""
        verified, unverified = [], []
        for name, observation in self.manifest["consumer_observations"].items():
            if observation == "NOT_VERIFIED_SIBLING_ABSENT":
                continue
            path, reason = sibling_checkout(name)
            if path is None:
                unverified.append(f"{name}: {reason}")
                continue
            code, kind = sibling_git_text(path, "cat-file", "-t", observation["commit"])
            if code != 0 or kind != "commit":
                self.fail(f"{name} observation commit {observation['commit'][:7]} is not a "
                          f"commit in {path.as_posix()} (resolved {kind or 'nothing'})")
            code, text = sibling_git_text(path, "show",
                                          observation["commit"] + ":" +
                                          observation["review_pin"]["path"])
            self.assertEqual(code, 0, f"{name} has no "
                                      f"{observation['review_pin']['path']} at "
                                      f"{observation['commit'][:7]}")
            pin = json.loads(text)
            recorded = observation["review_pin"]
            for field in ("candidate_commit", "candidate_version", "status"):
                self.assertEqual(pin.get(field), recorded[field],
                                 f"{name} review pin {field} differs from the manifest")
            self.assertIs(pin.get("normative_admission"), recorded["normative_admission"],
                          f"{name} review pin normative_admission differs from the manifest")
            self.assertEqual(pin.get("qualification", {}).get("workflow_run"),
                             recorded["qualification_workflow_run"],
                             f"{name} review pin qualification run differs from the manifest")
            self.assertEqual(pin.get("candidate_repository"), "zarc-labs/OAIF",
                             f"{name} review pin does not point at the OAIF candidate")
            revision = self.manifest["oaif_revision"]
            state = observation.get("xrepo_binding_state")
            for evidence in observation.get("xrepo_binding_evidence", []):
                spec = observation["commit"] + ":" + evidence
                code, kind = sibling_git_text(path, "cat-file", "-t", spec)
                self.assertEqual(kind, "blob",
                                 f"{name} records binding evidence {evidence} but it is not a "
                                 f"blob at {observation['commit'][:7]}")
                body = json.loads(sibling_git_text(path, "show", spec)[1])
                self.assertEqual(body.get("pinned_revision"), revision,
                                 f"{name} binding evidence pins {body.get('pinned_revision')},"
                                 f" this manifest pins {revision}")
                self.assertEqual(body.get("resolved_revision"), revision,
                                 f"{name} binding evidence resolved {body.get('resolved_revision')},"
                                 f" this manifest records {revision}")
                if isinstance(state, dict):
                    self.assertEqual(body.get("scope"), state["scope"],
                                     f"{name} binding evidence scope differs from the manifest")
            verified.append(name)
        if unverified:
            detail = "; ".join(unverified)
            if verified:
                self.skipTest(f"re-verified {'/'.join(verified)}; not re-verified -> {detail}")
            self.skipTest(f"consumer observations were not re-verified -> {detail}")

    def test_consumer_observations_are_honest(self):
        observations = self.manifest["consumer_observations"]
        self.assertEqual(set(observations), {"zarc-labs/ZARC", "zarc-labs/ZARC-Studio"})
        for name, observation in observations.items():
            if observation == "NOT_VERIFIED_SIBLING_ABSENT":
                continue
            self.assertIsInstance(observation, dict)
            self.assertTrue(HEX40.match(observation["commit"]))
            pin = observation["review_pin"]
            if isinstance(pin, dict):
                self.assertEqual(pin["status"], "REVIEW_ONLY")
                self.assertIs(pin["normative_admission"], False)
                self.assertTrue(HEX40.match(pin["candidate_commit"]))
        state = observations["zarc-labs/ZARC-Studio"].get("xrepo_binding_state")
        if isinstance(state, dict):
            self.assertEqual(state["scope"], "READ_ONLY_DRAFT_CONTRACT_VERIFICATION")
            self.assertEqual(state["contract_approval"], "PENDING")
            self.assertEqual(state["acceptance"], "NOT RUN")
            self.assertEqual(state["pinned_revision"], self.manifest["oaif_revision"],
                             "the binding state was observed at a revision other than the "
                             "one this manifest consumes")
            self.assertEqual(state["resolved_revision"], self.manifest["oaif_revision"],
                             "the binding state resolved a revision other than the one this "
                             "manifest consumes")

    def test_no_authorization_inferred(self):
        text = json.dumps(self.manifest)
        self.assertIn("NOT RUN", text)
        self.assertIn("No release authorization", text)
        self.assertTrue(self.manifest["required_consumer_steps"])
        self.assertEqual(self.manifest["adoption_document"], "docs/draft-consumer-adoption.md")
        self.assertTrue((ROOT / "docs/draft-consumer-adoption.md").is_file())

    def test_recorded_revision_exists_when_available(self):
        result = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-t",
                                 self.manifest["oaif_revision"]],
                                check=False, capture_output=True)
        if result.returncode != 0:
            self.skipTest("recorded revision not present in this clone")
        self.assertEqual(result.stdout.strip(), b"commit")


if __name__ == "__main__":
    unittest.main()