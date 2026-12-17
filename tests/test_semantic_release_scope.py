# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Pin the current review scope without modifying the release preflight."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import unittest

from governance.release_readiness import build_report, load_object

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("specification", "schema", "idl", "vectors")
ANCHORS = {
    "registry/draft-interfaces.json",
    "governance/semantic-metamodel-index-review.json",
    "governance/project-policy-decision.json",
    "governance/admission-readiness.json",
}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


class SemanticReleaseScopeTests(unittest.TestCase):
    def test_exact_scope_and_preserved_release_block(self):
        head = git("rev-parse", "HEAD").decode().strip()
        manifest = load_object(git("show", f"{head}:governance/semantic-release-scope-review.json"))
        self.assertEqual(set(manifest), {"schema", "reference_commit", "target_product_version",
                                        "status", "authority", "normative_admission",
                                        "production_publication_authorized", "anchors", "artifacts"})
        self.assertEqual(manifest["schema"], "oaif.semantic-release-scope-review/1")
        self.assertEqual(manifest["status"], "REVIEW_ONLY_BLOCKED")
        self.assertEqual(manifest["authority"], "zarc-labs/ZARC")
        self.assertEqual(manifest["target_product_version"], "1.0.0")
        self.assertIs(manifest["normative_admission"], False)
        self.assertIs(manifest["production_publication_authorized"], False)
        reference = manifest["reference_commit"]
        self.assertRegex(reference, r"^[a-f0-9]{40}$")
        subprocess.run(["git", "merge-base", "--is-ancestor", reference, head],
                       cwd=ROOT, check=True)
        self.assertEqual(set(manifest["anchors"]), ANCHORS)
        anchors = {}
        for path, pin in manifest["anchors"].items():
            anchors[path] = self.check_pin(path, pin, head, reference)
        registry = anchors["registry/draft-interfaces.json"]
        index = anchors["governance/semantic-metamodel-index-review.json"]
        policy = anchors["governance/project-policy-decision.json"]
        self.assertEqual(index["registry"]["blob"],
                         manifest["anchors"]["registry/draft-interfaces.json"])
        self.assertEqual(policy["policy"]["target_product_version"], manifest["target_product_version"])
        self.assertEqual(registry["status"], "REVIEW_ONLY")
        self.assertIs(registry["normative_admission"], False)
        self.assertEqual(index["status"], "REVIEW_ONLY")
        self.assertIs(index["normative_admission"], False)
        expected = {}
        for entry in registry["entries"]:
            self.assertEqual(entry["rights_clearance"], "NOT_RECORDED")
            for field in FIELDS:
                if field in entry:
                    row = expected.setdefault(entry[field], ("REGISTERED_DRAFT_INPUT", set(), None))
                    row[1].add(entry["id"])
        for model in index["models"]:
            self.assertNotIn(model["path"], expected)
            expected[model["path"]] = ("UNREGISTERED_REVIEW_MODEL", set(), model["blob"])
        rows = manifest["artifacts"]
        self.assertEqual([r["path"] for r in rows], sorted(expected))
        for row in rows:
            self.assertEqual(set(row), {"path", "git_blob", "role", "profiles",
                                        "license_concluded", "rights_clearance", "normative_admission"})
            role, profiles, model_pin = expected[row["path"]]
            self.assertEqual(row["role"], role)
            self.assertEqual(row["profiles"], sorted(profiles))
            self.assertEqual(row["license_concluded"], "NOASSERTION")
            self.assertEqual(row["rights_clearance"], "NOT_RECORDED")
            self.assertIs(row["normative_admission"], False)
            if model_pin is not None:
                self.assertEqual(row["git_blob"], model_pin)
            self.check_pin(row["path"], row["git_blob"], head, reference)
        report = build_report(ROOT, head)
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIs(report["production_publication_authorized"], False)
        self.assertEqual(report["summary"]["normative_admitted"], 0)

    def check_pin(self, path, pin, head, reference):
        self.assertTrue(re.fullmatch(r"(registry|governance|idl|schemas|specifications|test-vectors)/[A-Za-z0-9._-]+\.(json|md)", path))
        self.assertRegex(pin, r"^[a-f0-9]{40}$")
        data = git("show", f"{head}:{path}")
        original = git("show", f"{reference}:{path}")
        blob = lambda value: hashlib.sha1(b"blob " + str(len(value)).encode() + b"\0" + value).hexdigest()
        self.assertEqual(blob(original), pin)
        # Keep the historical release-scope anchor unchanged. Only the exact
        # owner-approved licensing-policy successor is admitted as current.
        if (path, pin) == (
            "governance/project-policy-decision.json",
            "d45b55dd4ebaacda23e9d80978368f9eef213882",
        ):
            self.assertEqual(blob(data), "ef17a66aea4815f6237a904bb613822241308108")
            policy = load_object(data)
            self.assertEqual(policy["licensing_amendment"]["prior_decision_blob"], pin)
            self.assertEqual(policy["policy"]["licensing"]["eligible_new_code"], "Apache-2.0")
            self.assertEqual(policy["policy"]["licensing"]["eligible_new_specifications"], "Apache-2.0")
            self.assertFalse(policy["execution"]["normative_admission"])
            self.assertFalse(policy["execution"]["publication_authorized_for_specific_revision"])
        else:
            self.assertEqual(data, original)
        return load_object(data) if path in ANCHORS else None


if __name__ == "__main__":
    unittest.main()
