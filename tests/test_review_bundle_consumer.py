# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""Exercise offline consumer verification and archive rejection boundaries."""

import io
import json
import unittest
import zipfile

from governance import build_review_bundle as builder
from governance.verify_review_bundle import (
    MAX_ARCHIVE_BYTES, verify_bundle, verify_review_metadata,
)


class ReviewBundleConsumerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.revision = builder.git(builder.ROOT, "rev-parse", "HEAD").decode().strip()
        cls.raw = builder.build_bundle(builder.ROOT, cls.revision)

    def verify(self, raw):
        return verify_bundle(raw, builder.sha256(raw), self.revision)

    def rewrite(self, mutate):
        output = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.raw)) as source, zipfile.ZipFile(output, "w") as target:
            entries = [(info, source.read(info)) for info in source.infolist()]
            for info, raw in mutate(entries):
                target.writestr(info, raw)
        return output.getvalue()

    def test_exact_pins_and_non_normative_scope(self):
        result = self.verify(self.raw)
        self.assertEqual(result["integrity"], "PASS")
        self.assertEqual(result["source_commit"], self.revision)
        self.assertEqual(result["source_authentication"], "NOT VERIFIED")
        self.assertEqual(result["production_qualification"], "NOT RUN")
        self.assertIs(result["normative_admission"], False)
        self.assertEqual(set(result["files"]), set(builder.FILES))

    def test_wrong_trusted_pins(self):
        for digest, revision in (("bad", self.revision), ("0"*64, self.revision),
                                 (builder.sha256(self.raw), "HEAD"),
                                 (builder.sha256(self.raw), "0"*40)):
            with self.subTest(digest=digest, revision=revision):
                with self.assertRaises(ValueError):
                    verify_bundle(self.raw, digest, revision)

    def test_changed_contract_and_index_refused_even_when_outer_hash_is_recomputed(self):
        for name in ("delivery.json", "bundle-index.json", "LICENSE"):
            with self.subTest(name=name):
                changed = self.rewrite(lambda entries: [
                    (info, raw + b" ") if info.filename == name else (info, raw)
                    for info, raw in entries])
                with self.assertRaises(ValueError):
                    self.verify(changed)

    def test_manifest_fields_must_be_unambiguous(self):
        with zipfile.ZipFile(io.BytesIO(self.raw)) as source:
            files = {name: source.read(name) for name in builder.FILES}
        original = files["manifest.json"].lstrip()
        self.assertTrue(original.startswith(b"{"))
        duplicate = b'{"status":"REVIEW_CANDIDATE",' + original[1:]
        with self.assertRaisesRegex(ValueError, "duplicate candidate manifest field"):
            builder.validate_candidate(dict(files, **{"manifest.json": duplicate}))
        changed = self.rewrite(lambda entries: [
            (info, duplicate) if info.filename == "manifest.json" else (info, raw)
            for info, raw in entries])
        with self.assertRaisesRegex(ValueError, "duplicate candidate manifest field"):
            self.verify(changed)
        with self.assertRaisesRegex(ValueError, "manifest must be an object"):
            builder.validate_candidate(dict(files, **{"manifest.json": b"[]"}))

    def test_contract_inventory_requires_one_object(self):
        with zipfile.ZipFile(io.BytesIO(self.raw)) as source:
            files = {name: source.read(name) for name in builder.FILES}
        manifest = json.loads(files["manifest.json"])
        for contracts in (None, {}, "x", [], [None], [manifest["contracts"][0]] * 2):
            with self.subTest(contracts=contracts):
                invalid = json.dumps(dict(manifest, contracts=contracts)).encode()
                with self.assertRaises(ValueError):
                    builder.validate_candidate(dict(files, **{"manifest.json": invalid}))
        builder.validate_candidate(files)

    def test_missing_and_unexpected_members_refused(self):
        for mutate in (lambda entries: entries[:-1],
                       lambda entries: entries + [("unexpected.json", b"{}")],
                       lambda entries: entries + [("../outside.txt", b"unexpected")]):
            with self.assertRaises(ValueError):
                self.verify(self.rewrite(mutate))

    def test_bound_and_invalid_archive(self):
        with self.assertRaises(ValueError):
            self.verify(b"x" * (MAX_ARCHIVE_BYTES + 1))
        with self.assertRaises(zipfile.BadZipFile):
            self.verify(b"not an archive")


    def metadata(self):
        return builder.review_metadata(builder.ROOT, self.revision, self.raw)

    def verify_metadata(self, sidecars, pin=None):
        return verify_review_metadata(
            self.raw, builder.sha256(self.raw), self.revision, sidecars,
            builder.sha256(sidecars["review-provenance.json"]) if pin is None else pin)

    def replace_sidecar(self, sidecars, name, mutate):
        changed = dict(sidecars)
        document = json.loads(changed[name])
        mutate(document)
        changed[name] = builder.json_bytes(document)
        provenance = json.loads(changed["review-provenance.json"])
        provenance["metadata"][name] = builder.sha256(changed[name])
        changed["review-provenance.json"] = builder.json_bytes(provenance)
        return changed

    def test_metadata_verified_offline_without_claiming_production(self):
        result = self.verify_metadata(self.metadata())
        self.assertEqual(result["metadata_integrity"], "PASS")
        self.assertEqual(result["review_sbom_file_count"], len(builder.FILES) + 1)
        self.assertGreater(result["declared_verification_dependency_count"], 0)
        self.assertEqual(result["dependency_installation"], "NOT VERIFIED")
        self.assertEqual(result["external_spdx_validation"], "NOT RUN")
        self.assertEqual(result["production_qualification"], "NOT RUN")
        self.assertFalse(result["normative_admission"])

    def test_metadata_requires_trusted_provenance_pin_and_all_sidecars(self):
        sidecars = self.metadata()
        with self.assertRaisesRegex(ValueError, "provenance SHA-256 mismatch"):
            self.verify_metadata(sidecars, "0" * 64)
        incomplete = dict(sidecars)
        del incomplete["review-sbom.spdx.json"]
        with self.assertRaisesRegex(ValueError, "metadata inventory"):
            self.verify_metadata(incomplete)
        changed = dict(sidecars)
        changed["review-sbom.spdx.json"] += b" "
        with self.assertRaisesRegex(ValueError, "sidecar digest mismatch"):
            self.verify_metadata(changed)

    def test_metadata_checks_semantics_and_file_hashes_with_updated_sidecar_pins(self):
        sidecars = self.metadata()
        cases = (
            ("review-sbom.spdx.json",
             lambda d: d["files"][0]["checksums"][1].update(checksumValue="0" * 64),
             "SBOM file digest"),
            ("review-sbom.spdx.json",
             lambda d: d["files"][0].update(licenseConcluded="Apache-2.0"),
             "license conclusion"),
            ("review-sbom.spdx.json",
             lambda d: d["relationships"].pop(), "SBOM relationships"),
            ("review-verification-dependencies.json",
             lambda d: d.update(scope="PRODUCTION"), "dependency scope"),
            ("review-verification-dependencies.json",
             lambda d: d["dependencies"].append(d["dependencies"][0]), "duplicate dependency"),
        )
        for name, mutate, message in cases:
            with self.subTest(message=message):
                changed = self.replace_sidecar(sidecars, name, mutate)
                with self.assertRaisesRegex(ValueError, message):
                    self.verify_metadata(changed)
    def test_metadata_rejects_production_authorization_claim(self):
        sidecars = self.metadata()
        provenance = json.loads(sidecars["review-provenance.json"])
        provenance["production_qualification"] = "PASS"
        sidecars["review-provenance.json"] = builder.json_bytes(provenance)
        with self.assertRaisesRegex(ValueError, "provenance scope"):
            self.verify_metadata(sidecars)


if __name__ == "__main__":
    unittest.main()
