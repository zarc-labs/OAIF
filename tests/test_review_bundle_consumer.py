"""Exercise offline consumer verification and archive rejection boundaries."""

import io
import json
import unittest
import zipfile

from governance import build_review_bundle as builder
from governance.verify_review_bundle import MAX_ARCHIVE_BYTES, verify_bundle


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


if __name__ == "__main__":
    unittest.main()
