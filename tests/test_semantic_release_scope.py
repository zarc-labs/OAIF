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
# Owner-approved anchor regeneration for issue #204 (decision record 006): the
# branch_protection object of the admission-readiness record was refreshed to the
# measured platform state. The release-scope register keeps the historical pin, so
# the successor is admitted by declaration, and only that one object may drift.
ANCHOR_REFRESH_RECORD = ("governance/decision-records/"
                         "2026-12-18-006-branch-protection-anchor-refresh.md")
ADMISSION_BRANCH_PIN = ("governance/admission-readiness.json",
                        "3ad1c0c34bca155f97ead4cb216c41d5fdcebff5")


def json_block(text):
    match = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    assert match, "decision record carries no machine-readable JSON block"
    return json.loads(match.group(1))


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


class SemanticReleaseScopeTests(unittest.TestCase):
    # --- single product-version authority -------------------------------------
    # Release-readiness consistency for the 1.0.0 product bump. Every assertion
    # here compares a declared value against the one authority; none of them
    # touches a specification identity, an evidence register or a dependency pin.
    AUTHORITY_RE = re.compile(
        r"^\s*project\(\s*OAIFReview\s+VERSION\s+(\S+)", re.MULTILINE)
    # Product version must be a bare semantic version: no release-candidate,
    # no draft, no candidate suffix of any kind.
    PRODUCT_RE = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$")
    DISPLAY_RE = re.compile(r"OAIF interface library\b[^0-9\n]*?(\d+\.\d+\.\d+)")
    HEADING_RE = re.compile(r"^## \[([^\]]+)\]", re.MULTILINE)
    # Qualification is mandatory: a bare product number in prose is ambiguous
    # against the oaif/1.0.0 specification baseline and the 0.1.0-candidate.1
    # review candidate identity.
    QUALIFIED_DISPLAYS = ("README.md", "SECURITY.md", "SUPPORT.md", "GOVERNANCE.md")

    def authority(self):
        text = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        found = self.AUTHORITY_RE.findall(text)
        self.assertEqual(len(found), 1,
                         "CMakeLists.txt must carry exactly one project() VERSION "
                         f"declaration; found {len(found)}")
        return found[0]

    def test_single_product_version_authority(self):
        """The CMake project() VERSION is the only product-version authority."""
        authority = self.authority()
        self.assertRegex(authority, self.PRODUCT_RE)
        self.assertEqual(authority, "1.0.0")
        for suffix in ("-rc", "-candidate", "-draft", "-alpha", "-beta", ".candidate"):
            self.assertNotIn(suffix, authority,
                             f"product version carries a non-release suffix: {authority}")

        # 1. The CMake package-version template must DERIVE from the authority,
        #    never restate it: @OAIFReview_VERSION@ substitution and no literal digits.
        template = (ROOT / "cmake/OAIFReviewConfig.cmake.in").read_text(encoding="utf-8")
        self.assertIn('set(OAIFReview_VERSION "@OAIFReview_VERSION@")', template)
        for part in ("MAJOR", "MINOR", "PATCH"):
            self.assertIn(f'@OAIFReview_VERSION_{part}@', template)
        self.assertIsNone(re.search(r"\d+\.\d+\.\d+", template),
                          "cmake/OAIFReviewConfig.cmake.in hard-codes a product "
                          "version instead of deriving it from project(VERSION)")
        cmake = (ROOT / "CMakeLists.txt").read_text(encoding="utf-8")
        self.assertIn("configure_package_config_file(cmake/OAIFReviewConfig.cmake.in",
                      cmake, "no configure_package_config_file carries the authority")
        self.assertNotIn("write_basic_package_version_file", cmake,
                         "a package-version compatibility file would assert an ABI "
                         "compatibility claim this review-only tree does not make")

        # 2. Prose displays must equal the authority and must name the namespace.
        for path in self.QUALIFIED_DISPLAYS:
            text = (ROOT / path).read_text(encoding="utf-8")
            shown = self.DISPLAY_RE.findall(text)
            self.assertTrue(shown, f"{path} declares no qualified interface library version")
            self.assertEqual(set(shown), {authority},
                             f"{path} displays a product version other than the "
                             f"authority {authority}: {sorted(set(shown))}")

        # 3. The newest CHANGELOG release heading must equal the authority.
        headings = [h for h in self.HEADING_RE.findall(
            (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")) if h != "Unreleased"]
        self.assertTrue(headings, "CHANGELOG.md carries no dated release heading")
        self.assertEqual(headings[0], authority,
                         f"newest CHANGELOG heading is {headings[0]!r}, not {authority}")

        # 4. The governance release-scope records agree with the authority.
        policy = json.loads((ROOT / "governance/project-policy-decision.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(policy["policy"]["target_product_version"], authority,
                         "project-policy-decision target_product_version drifted from "
                         "the CMake authority")

    def test_specification_baseline_stays_distinct_and_unrenumbered(self):
        """A product bump must not sweep the oaif/1.0.0 normative identities.

        The contract revision shares the product version's digits by coincidence,
        so the guard is not numeric distinctness: it is that the specification
        baseline still holds its own recorded value at its own pinned blob, and
        that the frozen review candidate identity is untouched.
        """
        authority = self.authority()
        scope = json.loads((ROOT / "governance/semantic-release-scope-review.json")
                           .read_text(encoding="utf-8"))
        rows = {row["path"]: row for row in scope["artifacts"]}

        # The IDL contract revision is the specification baseline declaration.
        # Read the working tree, not only the commit, so a renumber is caught
        # before it is ever committed; the register blob pin then back-stops it.
        idl_path = "idl/draft-observation-envelope-v1.json"
        data = (ROOT / idl_path).read_bytes()
        idl = json.loads(data.decode("utf-8"))
        baseline = idl["revision"]
        self.assertEqual(baseline, "1.0.0",
                         f"specification baseline {idl_path} was renumbered away from "
                         "its recorded value")
        self.assertIn(idl_path, rows,
                      f"{idl_path} left the frozen release-scope artifact register")
        self.assertEqual(rows[idl_path]["git_blob"],
                         hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest(),
                         f"{idl_path} bytes changed since the reviewed scope register")
        self.assertEqual(rows[idl_path]["rights_clearance"], "NOT_RECORDED")
        self.assertIs(rows[idl_path]["normative_admission"], False)

        # Specification series names (v1/v2) live in the filename and stay a
        # specification namespace: no product-style x.y.z filename is admitted.
        for directory in ("idl", "schemas", "specifications", "test-vectors"):
            paths = sorted(p for p in (ROOT / directory).iterdir() if p.is_file())
            self.assertTrue(paths, f"{directory} carries no tracked specification files")
            for path in paths:
                stem = re.sub(r"\.(json|md)$", "", path.name)
                self.assertNotRegex(stem, self.PRODUCT_RE.pattern,
                                    f"{path} renames a specification with a "
                                    "product-style version")
        self.assertTrue(any(n.endswith("-v1.json") for n in (p.name for p in (ROOT / "idl").glob("*.json"))),
                        "the v1 specification series naming convention disappeared")
        for schema in sorted((ROOT / "schemas").glob("*.json")):
            self.assertRegex(schema.name, r"^draft-.+-v[12]\.json$",
                             f"{schema.name} carries a product-style version suffix")

        # The review candidate identity is its own namespace and keeps its digits.
        candidate = json.loads((ROOT / "candidates/0.1.0-candidate.1/manifest.json")
                               .read_text(encoding="utf-8"))
        self.assertEqual(candidate["version"], "0.1.0-candidate.1")
        self.assertNotEqual(candidate["version"], authority,
                            "the review candidate identity collapsed onto the product version")
        admission = json.loads((ROOT / "governance/admission-readiness.json")
                               .read_text(encoding="utf-8"))
        self.assertEqual(admission["candidate_version"], candidate["version"])
        # Recorded release obligations stay unmet; the bump does not satisfy them.
        self.assertTrue(all(row["state"] == "NOT RECORDED"
                            for row in admission["decisions"].values()),
                        "the product bump must not record admission decisions")
        self.assertIs(scope["production_publication_authorized"], False)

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
            elif (path, pin) == ADMISSION_BRANCH_PIN:
                # Owner-approved branch_protection anchor refresh, validated against
                # decision record 006: exact successor blob, and only the
                # branch_protection object may differ from the reference-commit bytes.
                refresh = json_block(git("show", f"{head}:{ANCHOR_REFRESH_RECORD}")
                                     .decode("utf-8"))["pin_refresh"]
                self.assertEqual(refresh["anchor"], path)
                self.assertEqual(refresh["field"], "branch_protection")
                self.assertEqual(refresh["reference_pin"], pin)
                self.assertEqual(refresh["reference_commit"], reference)
                self.assertEqual(blob(data), refresh["successor_blob"])
                self.assertEqual(len(data), refresh["successor_bytes"])
                old = load_object(original)
                new = load_object(data)
                self.assertEqual(sorted(old), sorted(new))
                for key in sorted(set(old) - {"branch_protection"}):
                    self.assertEqual(new[key], old[key],
                                     f"{key} drifted under the anchor refresh")
                self.assertEqual(sorted(new["branch_protection"]),
                                 refresh["admitted_key_set"])
                for name, value in sorted(refresh["admitted_values"].items()):
                    self.assertEqual(new["branch_protection"][name], value)
                self.assertIs(new["normative_admission"], False)
                self.assertTrue(all(row["state"] == "NOT RECORDED"
                                    for row in new["decisions"].values()))
            else:
                self.assertEqual(data, original)
        return load_object(data) if path in ANCHORS else None


if __name__ == "__main__":
    unittest.main()
