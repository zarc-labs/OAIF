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
# Owner-recorded codename cutover (governance/codename-cutover-decision-2026-12-18.json,
# DELEGATED_AGENT provenance, owner directive 2026-12-18): three byte-frozen
# specifications were renamed; their content is byte-identical across the rename,
# so the reference-commit blob of the OLD path pins the HEAD bytes of the NEW path.
SPEC_RENAME_PINS = {
    ("specifications/draft-numeric-semantics.md",
     "08244c4d1866445f89f4fd1c69901be3ee915502"):
        "specifications/draft-d03-numeric-semantics.md",
    ("specifications/draft-observation-envelope-extension.md",
     "0c26184687347973c020cb3565c21831c1fd598d"):
        "specifications/draft-d04-observation-envelope-extension.md",
    ("specifications/draft-observation-stream.md",
     "190b64da2fe5e2a829815b05ac2dee25f371c759"):
        "specifications/draft-d04-observation-stream.md",
}
CUTOVER_DECISION = "governance/codename-cutover-decision-2026-12-18.json"
CUTOVER_LABELS = {"py-d03-numeric": "py-numeric-semantics",
                  "py-d04-epoch-stream": "py-observation-stream-epoch",
                  "py-d04-envelope-extension": "py-observation-envelope-extension"}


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
        decision = load_object(git("show", f"{head}:{CUTOVER_DECISION}"))
        registry_successor = decision["pin_refresh"]["anchor_successors"][
            "registry/draft-interfaces.json"]["successor_blob"]
        self.assertEqual(index["registry"]["blob"], registry_successor)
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
        blob = lambda value: hashlib.sha1(b"blob " + str(len(value)).encode() + b"\0" + value).hexdigest()
        decision = None
        if (path, pin) in SPEC_RENAME_PINS:
            # Owner-recorded codename cutover refresh: the frozen specification was
            # renamed; validate the rename against the decision record and require
            # the reference-commit bytes of the OLD path to equal the HEAD bytes of
            # the NEW path (content-identical rename, same git_blob).
            decision = load_object(git("show", f"{head}:{CUTOVER_DECISION}"))
            successors = decision["pin_refresh"]["specification_successors"]
            entry = next(s for s in successors if s["to"] == path)
            self.assertEqual(entry["from"], SPEC_RENAME_PINS[(path, pin)])
            self.assertEqual(entry["git_blob"], pin)
            original = git("show", f"{reference}:{entry['from']}")
            self.assertEqual(blob(original), pin)
            self.assertEqual(blob(data), pin)
        else:
            original = git("show", f"{reference}:{path}")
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
            elif (path, pin) in {
                ("registry/draft-interfaces.json",
                 "505840b247405bc75c2423abfa4e35ded2a945da"),
                ("governance/semantic-metamodel-index-review.json",
                 "67bf6ce30ebac443b59b43aeb16d284e921da407"),
            }:
                # Owner-recorded codename cutover successors, validated against the
                # decision record: exact successor blob, entry identities preserved,
                # and only the recorded label/path/registry-blob fields may differ.
                decision = load_object(git("show", f"{head}:{CUTOVER_DECISION}"))
                successor = decision["pin_refresh"]["anchor_successors"][path]
                self.assertEqual(successor["reference_pin"], pin)
                self.assertEqual(blob(data), successor["successor_blob"])
                old = load_object(original)
                new = load_object(data)
                if path == "registry/draft-interfaces.json":
                    self.assertEqual([e["id"] for e in old["entries"]],
                                     [e["id"] for e in new["entries"]])
                    allowed = {s["from"]: s["to"]
                               for s in decision["pin_refresh"]["specification_successors"]}
                    for old_e, new_e in zip(old["entries"], new["entries"]):
                        self.assertEqual(
                            {k: v for k, v in old_e.items()
                             if k not in ("specification", "review_checks")},
                            {k: v for k, v in new_e.items()
                             if k not in ("specification", "review_checks")})
                        if "specification" in old_e:
                            self.assertEqual(new_e["specification"],
                                             allowed.get(old_e["specification"],
                                                         old_e["specification"]))
                        self.assertEqual(new_e.get("review_checks"),
                                         [CUTOVER_LABELS.get(c, c)
                                          for c in old_e.get("review_checks", [])])
                else:
                    old["registry"] = new["registry"]
                    self.assertEqual(new, old)
                    self.assertEqual(
                        new["registry"]["blob"],
                        decision["pin_refresh"]["anchor_successors"][
                            "registry/draft-interfaces.json"]["successor_blob"])
            else:
                self.assertEqual(data, original)
        return load_object(data) if path in ANCHORS else None


if __name__ == "__main__":
    unittest.main()
