"""Positive and negative review metamodel metadata checks."""
import re
import subprocess
import unittest

from metamodel.validate_review import BASE, ROOT, read, validate, validate_types

HEX40 = re.compile(r"[a-f0-9]{40}")


def blob_at(revision, path):
    """The Git blob id for ``path`` at ``revision``, or None when it is absent."""
    probe = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", f"{revision}:{path}"],
                           capture_output=True)
    if probe.returncode != 0:
        return None
    return subprocess.check_output(["git", "-C", str(ROOT), "rev-parse",
                                    f"{revision}:{path}"], text=True).strip()


class ReviewMetamodelTests(unittest.TestCase):
    def setUp(self):
        self.model = read(BASE / "contracts.json")
        self.coverage = read(BASE / "coverage.json")
        self.registry = read(ROOT / "registry/draft-interfaces.json")
        self.candidates = read(ROOT / "requirements/draft-increment-01/candidates.json")
        self.types = read(BASE / "types.json")

    def check(self, model=None, coverage=None):
        validate(model if model is not None else self.model,
                 coverage if coverage is not None else self.coverage,
                 self.registry, self.candidates)

    def test_valid(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C002, OAIF-REQ-C006 (see conformance/verification_disposition.py).
        self.check()
        validate_types(self.types)

    def test_missing_attribute(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C076 (see conformance/verification_disposition.py).
        del self.model["contracts"][0]["attributes"]["scope"]
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_rationale(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C076 (see conformance/verification_disposition.py).
        self.model["contracts"][0]["attributes"]["recovery"]["detail"] = ""
        with self.assertRaises(ValueError):
            self.check()

    def test_false_admission(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C007 (see conformance/verification_disposition.py).
        self.model["normative_admission"] = True
        with self.assertRaises(ValueError):
            self.check()

    def test_unknown_requirement(self):
        self.model["contracts"][0]["requirements"] = ["unknown"]
        with self.assertRaises(ValueError):
            self.check()

    def test_false_coverage(self):
        self.coverage["entries"][0]["disposition"] = "MAPPING_PENDING"
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_coverage(self):
        self.coverage["entries"].pop()
        with self.assertRaises(ValueError):
            self.check()

    def test_no_registry_identity_remains_unmapped(self):
        """Issue #57: every draft registry identity carries a worked mapping.

        A ``MAPPING_PENDING`` disposition is only legitimate while the identity has no
        semantic contract row, so this fails if any identity is left unmapped.
        """
        pending = [row["id"] for row in self.coverage["entries"]
                   if row["disposition"] == "MAPPING_PENDING"]
        self.assertEqual(pending, [])

    def test_programme_d_identities_are_mapped(self):
        """The three identities registered for issue #57 are each worked and covered."""
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C004 (see conformance/verification_disposition.py).
        worked = {row["id"] for row in self.model["contracts"]}
        covered = {row["id"] for row in self.coverage["entries"]
                   if row["disposition"] == "WORKED_METADATA_EXAMPLE"}
        for identity in ("draft.oaif.d03-numeric-semantics/1",
                         "draft.oaif.observation-stream/1",
                         "draft.oaif.observation-envelope-extension/1"):
            self.assertIn(identity, worked)
            self.assertIn(identity, covered)

    def test_worked_disposition_requires_a_contract_row(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C076 (see conformance/verification_disposition.py).
        worked = {(row["id"], row["revision"]) for row in self.model["contracts"]}
        for row in self.coverage["entries"]:
            if row["disposition"] == "WORKED_METADATA_EXAMPLE":
                self.assertIn((row["id"], row["revision"]), worked)

    def test_missing_evidence_revision(self):
        del self.model["contracts"][0]["evidence_commit"]
        with self.assertRaises(ValueError):
            self.check()

    def test_malformed_evidence_revision(self):
        self.model["contracts"][0]["evidence_commit"] = "pre-main"
        with self.assertRaises(ValueError):
            self.check()

    def test_absent_specification_is_refused(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C007 (see conformance/verification_disposition.py).
        self.model["contracts"][0]["specification"] = "specifications/absent-draft.md"
        with self.assertRaises(ValueError):
            self.check()

    def test_evidence_revision_holds_the_cited_sources(self):
        """Each row's evidence revision must actually contain the sources it cites."""
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C006 (see conformance/verification_disposition.py).
        head = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                       text=True).strip()
        vectors = {row["id"]: row.get("vectors") for row in self.registry["entries"]}
        cutover = {row["to"]: row for row in
                   read(ROOT / "governance/codename-cutover-decision-2026-12-18.json")
                   ["pin_refresh"]["specification_successors"]}
        for row in self.model["contracts"]:
            revision = row["evidence_commit"]
            self.assertRegex(revision, HEX40)
            ancestor = subprocess.run(
                ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", revision, head],
                capture_output=True)
            self.assertEqual(ancestor.returncode, 0, f"{row['id']}: {revision} is not reachable from HEAD")
            for path in (row["specification"], vectors[row["id"]]):
                if not path:
                    continue
                if blob_at(revision, path) is not None:
                    continue
                entry = cutover.get(path)
                self.assertIsNotNone(entry, f"{row['id']}: {path} is absent at {revision}")
                # The 2026-12-18 owner-authorized codename cutover renamed the live
                # specification file, so a pre-cutover evidence revision only holds
                # the recorded predecessor name. Admit that alone, and require the
                # byte-identical rename the decision pins at both ends.
                self.assertEqual(blob_at(revision, entry["from"]), entry["git_blob"],
                                 f"{row['id']}: {entry['from']} is not pinned at {revision}")
                self.assertEqual(blob_at("HEAD", path), entry["git_blob"],
                                 f"{row['id']}: {path} is not the pinned cutover successor")

    def test_series_base_pin_is_not_rewritten(self):
        """The series base pin stays byte-identical for every historical row."""
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C004 (see conformance/verification_disposition.py).
        base = "a3ecd16e2a326f6c0c2ed5ca1c0f6b0f8ee3afac"
        self.assertEqual(self.model["source_commit"], base)
        self.assertEqual(self.coverage["source_commit"], base)
        for row in self.model["contracts"]:
            self.assertEqual(row["source_commit"], base)
            self.assertNotEqual(row["evidence_commit"], "")

    def test_reversed_integer_bounds(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C002 (see conformance/verification_disposition.py).
        self.types["types"][0]["lower"] = "2147483648"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_noncanonical_integer_bound(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C002 (see conformance/verification_disposition.py).
        self.types["types"][0]["lower"] = "-0"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_zero_scale_denominator(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C011 (see conformance/verification_disposition.py).
        self.types["units"][0]["scale"]["denominator"] = "0"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_dimension_mismatch(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C003 (see conformance/verification_disposition.py).
        self.types["quantities"][0]["declared_unit"] = "example.unit.ms"
        with self.assertRaises(ValueError):
            validate_types(self.types)

    def test_lost_clock_cannot_have_time_fields(self):
        # Verification-bundle disposition binding: executing case for OAIF-REQ-C005 (see conformance/verification_disposition.py).
        self.types["clock_variants"][-1]["required"] = ["timestamp_ms"]
        with self.assertRaises(ValueError):
            validate_types(self.types)
