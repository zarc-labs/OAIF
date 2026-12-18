# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2026 ZARC Labs
"""Gate the schema identity scheme (OAIF-S02); review-only, no registration claimed.

Two things are checked here and they are deliberately separate.

`urn:oaif` is an unregistered, repository-local token: no IANA URN namespace
registration was applied for or obtained, so it must never be presented as a
global authority. The two frozen v1 schemas still carry it because their bytes
are digest-pinned by `governance/semantic-release-scope-review.json`; they are
allowed by name, by declared `$id` and by pin, and nothing else is.

Everything new uses the canonical repository-scoped HTTPS scheme declared in
`idl/schema-identity-v1.json`. `generators/envelope.py` emits that form for its
successor artifact, and the reject vectors below prove that an undeclared,
foreign, relative, mismatched or missing `$id` is refused rather than waved
through.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import unittest
from urllib.parse import urlsplit

from generators.envelope import CANONICAL_ID_BASE, IDL, SUCCESSOR_SCHEMA, canonical_schema_id, generate

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEME = json.loads((ROOT / "idl/schema-identity-v1.json").read_text(encoding="utf-8"))
SCOPE = json.loads((ROOT / "governance/semantic-release-scope-review.json").read_text(encoding="utf-8"))
PINS = {row["path"]: row["git_blob"] for row in SCOPE["artifacts"]}
URNN = re.compile(r"^urn:oaif:")


def blob_of(data: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def legacy_allowlist():
    return {row["path"]: row for row in SCHEME["urn_namespace"]["legacy_artifacts_frozen_at_this_pin"]}


def identity_errors(path, declared):
    """Why this (artifact, $id) pair is not a declared, unambiguous identity."""
    if declared is None:
        return ["MISSING_IDENTITY"]
    allow = legacy_allowlist()
    if declared.startswith("urn:oaif"):
        # Permitted only as the frozen legacy allowance: the declared id of an
        # allowlisted v1 artifact is legal-but-unregistered, anything else is not.
        return [] if path in allow else ["UNREGISTERED_LOCAL_URN"]
    parts = urlsplit(declared)
    if not parts.scheme and not parts.netloc:
        return ["RELATIVE_IDENTITY"]
    if parts.scheme != "https":
        return ["NON_CANONICAL_SCHEME"]
    if parts.netloc != "github.com" or not parts.path.startswith("/zarc-labs/OAIF/"):
        return ["FOREIGN_AUTHORITY"]
    if not declared.startswith(CANONICAL_ID_BASE):
        return ["NON_CANONICAL_SCHEME"]
    if declared != CANONICAL_ID_BASE + path.rsplit("/", 1)[-1]:
        return ["IDENTITY_FILENAME_MISMATCH"]
    return []


class SchemaIdentityDeclarationTests(unittest.TestCase):
    def test_urn_namespace_is_declared_unregistered_and_local(self):
        urn = SCHEME["urn_namespace"]
        self.assertEqual(SCHEME["status"], "REVIEW_ONLY")
        self.assertIs(SCHEME["normative_admission"], False)
        self.assertIs(urn["registered_with_iana"], False)
        self.assertEqual(urn["registration_state"], "NOT_OBTAINED")
        self.assertEqual(urn["scope"], "LOCAL")
        self.assertIn("a global identifier authority", urn["must_not_be_treated_as"])
        self.assertIn("a dereferenceable location", urn["must_not_be_treated_as"])
        self.assertTrue(len(urn["meaning"]) > 60, "the disclaimer must say what it means")

    def test_canonical_scheme_is_repository_scoped_and_unadorned(self):
        scheme = SCHEME["canonical_scheme"]
        self.assertEqual(scheme["kind"], "HTTPS_REPOSITORY_SCOPED")
        self.assertEqual(scheme["base"], CANONICAL_ID_BASE)
        self.assertTrue(scheme["base"].startswith("https://github.com/zarc-labs/OAIF/"))
        self.assertIn("IANA", " ".join(scheme["not_claimed"]))
        self.assertIn("trademark", " ".join(scheme["not_claimed"]))
        self.assertIn("publication site", " ".join(scheme["not_claimed"]).lower())
        self.assertTrue(scheme["obligations"])

    def test_legacy_allowlist_is_exactly_the_frozen_files(self):
        allow = legacy_allowlist()
        self.assertEqual(sorted(allow),
                         ["schemas/draft-observation-envelope-v1.json",
                          "schemas/draft-observation-v1.json"])
        for path, row in allow.items():
            self.assertIn(path, PINS, path + " is not digest-pinned, so it is not frozen")
            data = (ROOT / path).read_bytes()
            self.assertEqual(blob_of(data), PINS[path], path + " bytes drifted from the pin")
            self.assertEqual(json.loads(data.decode("utf-8"))["$id"], row["declared_id"])
            self.assertTrue(URNN.match(row["declared_id"]))
            self.assertGreater(len(row["why_not_repaired_in_place"]), 60)

    def test_every_tracked_schema_declares_an_allowed_identity(self):
        for schema in sorted((ROOT / "schemas").glob("*.json")):
            rel = "schemas/" + schema.name
            with self.subTest(schema=rel):
                declared = json.loads(schema.read_text(encoding="utf-8")).get("$id")
                self.assertEqual(identity_errors(rel, declared), [],
                                 rel + " carries an undeclared or ambiguous $id: " + str(declared))
        # The v1/v2 split is the whole point: v2 successors exist and are clean.
        for rel in ("schemas/draft-observation-v2.json", SUCCESSOR_SCHEMA):
            declared = json.loads((ROOT / rel).read_text(encoding="utf-8"))["$id"]
            self.assertTrue(declared.startswith(CANONICAL_ID_BASE), rel)
            self.assertIsNone(re.match(URNN, declared), rel + " must not carry the local URN")
            self.assertNotIn(rel, PINS, rel + " must not be digest-pinned yet")

    def test_generator_emits_the_declared_scoped_form(self):
        outputs = generate(json.loads((ROOT / IDL).read_text(encoding="utf-8")))
        self.assertIn(SUCCESSOR_SCHEMA, outputs, "the generator emits no successor identity")
        emitted = json.loads(outputs[SUCCESSOR_SCHEMA])
        self.assertEqual(emitted["$id"], canonical_schema_id(SUCCESSOR_SCHEMA))
        self.assertEqual(emitted["$id"],
                         SCHEME["canonical_scheme"]["base"] + SUCCESSOR_SCHEMA.rsplit("/", 1)[-1])
        self.assertEqual(emitted["x-oaif-identity-scope"], "REPOSITORY_LOCAL")
        self.assertEqual(emitted["x-oaif-identity-registration"], "NONE")
        self.assertEqual(emitted["x-oaif-supersedes"], "schemas/draft-observation-envelope-v1.json")
        # Every JSON artifact the generator writes passes the identity rule.
        for name, text in outputs.items():
            if name.endswith(".json"):
                declared = json.loads(text).get("$id")
                self.assertEqual(identity_errors(name, declared), [], name)
        # And the frozen v1 bytes are still reproduced verbatim.
        v1 = json.loads(outputs["schemas/draft-observation-envelope-v1.json"])
        self.assertEqual(v1["$id"], "urn:oaif:review:observation-envelope:1")
        self.assertEqual(blob_of(outputs[SUCCESSOR_SCHEMA].encode("ascii")),
                         blob_of((ROOT / SUCCESSOR_SCHEMA).read_bytes()),
                         "committed successor schema is not the generator's output")

    def test_generator_output_stays_byte_reproducible(self):
        run = subprocess.run(["python", "-m", "generators.envelope", "--check"],
                             cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_canonical_id_helper_refuses_out_of_scope_paths(self):
        self.assertEqual(canonical_schema_id("schemas/x-v2.json"), CANONICAL_ID_BASE + "x-v2.json")
        for bad in ("idl/x.json", "schemas/x.md", "x.json"):
            with self.assertRaises(ValueError, msg=bad):
                canonical_schema_id(bad)

    # --- conformance vectors that reject an undeclared/ambiguous $id ----------
    def test_reject_vectors_are_refused_for_their_stated_reason(self):
        rejects = SCHEME["conformance_vectors"]["reject"]
        self.assertGreaterEqual(len(rejects), 6)
        for vector in rejects:
            with self.subTest(declared_id=vector["declared_id"]):
                errors = identity_errors(vector["file"], vector["declared_id"])
                self.assertEqual(errors, [vector["reason"]],
                                 f"{vector['file']} was not refused as {vector['reason']}")
        for vector in SCHEME["conformance_vectors"]["accept"]:
            self.assertEqual(identity_errors(vector["file"], vector["declared_id"]), [], vector["file"])
        reasons = [v["reason"] for v in rejects]
        for required in ("UNREGISTERED_LOCAL_URN", "IDENTITY_FILENAME_MISMATCH",
                         "FOREIGN_AUTHORITY", "NON_CANONICAL_SCHEME",
                         "RELATIVE_IDENTITY", "MISSING_IDENTITY"):
            self.assertIn(required, reasons, required + " is no longer exercised")

    def test_positive_control_a_bad_identity_is_caught(self):
        planted = "schemas/draft-anything-v2.json"
        for declared, reason in ((None, "MISSING_IDENTITY"),
                                 ("urn:oaif:review:anything:1", "UNREGISTERED_LOCAL_URN"),
                                 ("https://example.invalid/OAIF/schemas/draft-anything-v2.json",
                                  "FOREIGN_AUTHORITY"),
                                 ("draft-anything-v2.json", "RELATIVE_IDENTITY"),
                                 ("urn:oaif:review:frozen:1", "UNREGISTERED_LOCAL_URN"),
                                 (CANONICAL_ID_BASE + "draft-other-v2.json",
                                  "IDENTITY_FILENAME_MISMATCH")):
            self.assertEqual(identity_errors(planted, declared), [reason], str(declared))
        self.assertEqual(identity_errors(planted, CANONICAL_ID_BASE + "draft-anything-v2.json"), [])

    def test_node_identity_checker_agrees(self):
        run = subprocess.run(["node", str(ROOT / "conformance/check_namespace_authority.mjs")],
                             cwd=ROOT, check=True, capture_output=True, text=True, timeout=60)
        report = json.loads(run.stdout)
        self.assertEqual(report["identity_vectors"],
                         len(SCHEME["conformance_vectors"]["accept"])
                         + len(SCHEME["conformance_vectors"]["reject"]))


if __name__ == "__main__":
    unittest.main()
