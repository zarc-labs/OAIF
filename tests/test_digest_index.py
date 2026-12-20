"""Canonical digest index: determinism, coverage, tamper and ordering."""
import hashlib
import json
import pathlib
import random
import shutil
import tempfile
import unittest

from jsonschema import Draft202012Validator
from oaif.baseline import MANIFEST
from oaif.catalog import entries
from oaif.contract import (ROOT, InvalidContract, canonical, digest, load,
                           read_local_schema, structural)
from oaif.digest_index import (ARTIFACT_SET, CATALOG_ARTIFACT, FORMAT, NOT_CANONICAL,
                               artifact_id, artifact_pins, baseline_agreement, build,
                               canonical_bytes, catalog_sha256, discover, index_sha256,
                               qualification_artifacts, summary, verify, write)
from oaif.qualification import template


def mirror(root):
    """Copy only the declared artifacts into an isolated tree, keeping relative paths."""
    for rel in ARTIFACT_SET:
        source = ROOT.joinpath(*rel.split("/"))
        target = pathlib.Path(root).joinpath(*rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    return pathlib.Path(root)


# A second canonicaliser, written to the rule rather than to the reference tool.
#
# It implements specification/core.md section 2 directly -- "Normalized JSON output is UTF-8 with
# object keys sorted by Unicode code point, the separators `:` and `,` with no surrounding
# whitespace, and an escape set closed exhaustively" -- with its own recursive encoder. Section 2
# closes that set: QUOTATION MARK and REVERSE SOLIDUS, U+0000..U+001F as the defined short form or
# lower-case \u00XX, and nothing else, so U+007F, U+2028, U+2029 and the HTML-significant characters
# stay raw UTF-8. It
# imports nothing from oaif and calls no json serializer, so a mistake shared with the
# shipped encoder cannot be reproduced here by accident. Agreement proves the shipped
# encoder follows the declared rule as this repository reads it. It does NOT claim a
# second implementer, a cross-language reproduction or any certification: those remain
# pending, exactly as specification/requirements.md records for OAIF2-003.
HEX_DIGITS = "0123456789abcdef"
REQUIRED_ESCAPES = {0x22: '\\"', 0x5C: "\\\\", 0x08: "\\b", 0x09: "\\t",
                    0x0A: "\\n", 0x0C: "\\f", 0x0D: "\\r"}


def quote_text(text):
    out = ['"']
    for char in text:
        code = ord(char)
        if code < 0x20:
            out.append(REQUIRED_ESCAPES.get(
                code, "\\u00" + HEX_DIGITS[code >> 4] + HEX_DIGITS[code & 15]))
        elif code in REQUIRED_ESCAPES:
            out.append(REQUIRED_ESCAPES[code])
        else:
            out.append(char)
    out.append('"')
    return "".join(out)


def encode_value(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return quote_text(value)
    if isinstance(value, int):
        return format(value, "d") if value >= 0 else "-" + format(-value, "d")
    if isinstance(value, list):
        return "[" + ",".join(encode_value(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=lambda key: [ord(char) for char in key])
        return "{" + ",".join(quote_text(k) + ":" + encode_value(value[k]) for k in keys) + "}"
    raise TypeError("unsupported structural value: " + type(value).__name__)


def independent_canonical(document):
    """The declared normalized JSON form, produced without using the reference tool."""
    return encode_value(document).encode("utf-8")


def independent_digest(document):
    return hashlib.sha256(independent_canonical(document)).hexdigest()


def fixed_corpus():
    """Hand-written structures covering every clause of the declared rule."""
    return [
        {},
        {"a": 1},
        {"empty_map": {}, "empty_list": []},
        {"b": {"a": [1, 2, {"z": None}], "": True}, "a": False},
        {"z": [{"y": {"x": 0}}], "nested": {"deep": {"deeper": {"deepest": [{}]}}}},
        {"sorted_keys": [3, 1, 2], "preserved_order": ["b", "a", "b"]},
        {chr(0x00): "nul", chr(0x01): "soh", chr(0x07): "bel", chr(0x08): "bs",
         chr(0x09): "tab", chr(0x0A): "lf", chr(0x0C): "ff", chr(0x0D): "cr",
         chr(0x22): "quote", chr(0x5C): "backslash", chr(0x1F): "unit-separator"},
        {"DEL": chr(0x7F), "LINE-SEP": chr(0x2028), "PARA-SEP": chr(0x2029),
         "NBSP": chr(0xA0), "accent": chr(0xE9), "cjk": chr(0x4E2D),
         "emoji": chr(0x1F600), "plane-1": chr(0x10000), "highest": chr(0x10FFFF)},
        {"": 9, " ": 5, "-": 4, "B": 1, "_": 3, "a": 2, chr(0xE9): 6,
         chr(0x4E2D): 7, chr(0x10FFFF): 8},
        {"max-safe": 2**53 - 1, "min-safe": -(2**53 - 1), "zero": 0, "negative": -7},
        {"repeats": ["a", "a", "a"], "one": [1]},
    ]


def reorder(document, chooser):
    """Rebuild a document with every object's keys inserted in a different order.

    Array order is part of the declared form, so lists keep their order; only the
    mapping construction order changes, which the normalized form must not observe.
    """
    if isinstance(document, dict):
        keys = list(document)
        chooser.shuffle(keys)
        return {key: reorder(document[key], chooser) for key in keys}
    if isinstance(document, list):
        return [reorder(item, chooser) for item in document]
    return document


class DigestIndexChecks(unittest.TestCase):
    def setUp(self):
        self.index = build()

    def test_discovery_is_repository_relative(self):
        found = list(discover(ROOT))
        self.assertEqual(found, sorted(found))
        self.assertEqual(len(found), len(ARTIFACT_SET))
        for path in found:
            with self.subTest(artifact=path):
                self.assertNotIn(":", path)
                self.assertNotIn("\\", path)
                self.assertFalse(path.startswith("/"))
                self.assertNotIn("..", path.split("/"))
                self.assertTrue(path.startswith(("specification/", "schemas/", "bindings/")))

    def test_agrees_with_the_frozen_repository_inventory(self):
        outcome = baseline_agreement(self.index)
        self.assertEqual(outcome["status"], "AGREE")
        self.assertEqual(outcome["compared"], len(ARTIFACT_SET))
        self.assertEqual(outcome["diverged_paths"], [])
        self.assertEqual(outcome["unfrozen_paths"], [])
        self.assertEqual(outcome["approval"], "NOT_ASSESSED")

    def test_index_is_deterministic_across_two_builds(self):
        first, second = build(), build()
        self.assertEqual(canonical_bytes(first), canonical_bytes(second))
        self.assertEqual(first["index_sha256"], second["index_sha256"])
        self.assertEqual(len(first["index_sha256"]), 64)
        self.assertEqual(first["format"], FORMAT)
        self.assertEqual(verify(first)["status"], "MATCH")

    def test_declared_set_covers_every_normative_artifact(self):
        # The counts are not redundant with the discovery equality below: a change that deletes a
        # normative artifact and drops its declaration in the same edit keeps both agreeing. These
        # two literals are the only tripwire for that coordinated shrink.
        self.assertEqual(len(ARTIFACT_SET), 26)
        self.assertEqual(len(set(ARTIFACT_SET)), len(ARTIFACT_SET))
        self.assertEqual(sorted(ARTIFACT_SET), list(discover(ROOT)))
        self.assertEqual(sorted(self.index["artifacts"]), sorted(ARTIFACT_SET))
        self.assertEqual(self.index["artifact_count"], len(ARTIFACT_SET))
        self.assertEqual(verify(self.index)["unindexed_paths"], [])
        for rel in ARTIFACT_SET:
            with self.subTest(artifact=rel):
                self.assertTrue(ROOT.joinpath(*rel.split("/")).is_file())
        self.assertEqual(summary(self.index)["groups"],
                         {"bindings": 1, "schemas": 15, "specification": 10})

    def test_tampered_artifact_changes_the_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = mirror(directory)
            base = build(root=root)
            self.assertEqual(verify(base, root=root)["status"], "MATCH")
            victim = root / "specification" / "core.md"
            victim.write_bytes(victim.read_bytes() + b"\nappended\n")
            moved = build(root=root)
            self.assertNotEqual(moved["artifacts"]["specification/core.md"]["sha256"],
                                base["artifacts"]["specification/core.md"]["sha256"])
            result = verify(base, root=root)
            self.assertEqual(result["status"], "MISMATCH")
            self.assertEqual(result["changed_artifact_paths"], ["specification/core.md"])
            self.assertEqual(result["record_problems"], [])
            # A single changed byte of a schema must not survive as the same identity.
            schema = root / "schemas" / "profiles.json"
            schema.write_bytes(schema.read_bytes().replace(b'"profiles"', b'"profilex"'))
            self.assertEqual(verify(base, root=root)["changed_artifact_paths"],
                             ["schemas/profiles.json", "specification/core.md"])

    def test_hand_edited_record_breaks_the_index_digest(self):
        tampered = json.loads(json.dumps(self.index))
        tampered["artifacts"][CATALOG_ARTIFACT]["sha256"] = "0" * 64
        result = verify(tampered)
        self.assertEqual(result["status"], "MISMATCH")
        self.assertEqual(result["changed_artifact_paths"], [CATALOG_ARTIFACT])
        self.assertEqual(result["record_problems"], ["index_sha256"])
        self.assertNotEqual(result["recorded_index_sha256"], result["recomputed_index_sha256"])

    def test_ordering_is_independent_of_filesystem_order(self):
        shuffled = list(reversed(ARTIFACT_SET))
        shuffled = shuffled[7:] + shuffled[:7]
        moved = build(artifacts=shuffled)
        self.assertEqual(list(moved["artifacts"]), sorted(ARTIFACT_SET))
        self.assertEqual(canonical_bytes(moved), canonical_bytes(self.index))
        self.assertEqual(moved["index_sha256"], self.index["index_sha256"])
        self.assertEqual(verify(moved)["status"], "MATCH")

    def test_entries_are_exact_specification_artifact_pins(self):
        ref = load(ROOT / "schemas" / "interface.schema.json")["$defs"]["artifactRef"]
        checker = Draft202012Validator(ref)
        pins = artifact_pins(self.index)
        self.assertEqual(sorted(pins), sorted(ARTIFACT_SET))
        for rel, pin in pins.items():
            with self.subTest(artifact=rel):
                checker.validate(pin)
                self.assertEqual(set(pin), {"uri", "version", "sha256"})
                self.assertEqual(pin["sha256"], self.index["artifacts"][rel]["sha256"])
                self.assertNotIn(" ", pin["uri"])

    def test_canonical_rule_reuses_reference_helpers(self):
        for rel, entry in self.index["artifacts"].items():
            with self.subTest(artifact=rel):
                self.assertEqual(len(entry["sha256"]), 64)
                if rel.endswith(".md"):
                    self.assertEqual(entry["canonical_sha256"], NOT_CANONICAL)
                    self.assertEqual(entry["media_type"], "text/markdown")
                else:
                    self.assertEqual(entry["canonical_sha256"], digest(load(ROOT.joinpath(*rel.split("/")))))
                    self.assertEqual(entry["media_type"], "application/json")
                self.assertGreater(entry["size"], 0)
                self.assertEqual(entry["uri"], "oaif:artifact/" + rel)

    def test_canonical_form_has_one_final_lf_excluded_from_digest(self):
        body = canonical_bytes(self.index)
        self.assertTrue(body.endswith(b"\n"))
        self.assertFalse(body.endswith(b"\n\n"))
        self.assertEqual(json.loads(body)["index_sha256"], self.index["index_sha256"])
        self.assertEqual(digest({k: v for k, v in self.index.items() if k != "index_sha256"}),
                         self.index["index_sha256"])
        self.assertEqual(index_sha256(self.index), self.index["index_sha256"])

    def test_reconciles_with_existing_qualification_report_fields(self):
        report = template(entries()[0]["id"])
        # The pre-existing catalog_sha256 is the index's canonical digest of the same file.
        self.assertEqual(report["catalog_sha256"], catalog_sha256(self.index))
        projected = qualification_artifacts(self.index)
        self.assertEqual(len(projected), len(ARTIFACT_SET))
        self.assertLessEqual(len(projected), 64)
        for rel in ARTIFACT_SET:
            key = artifact_id(rel)
            self.assertNotIn("/", key)
            self.assertEqual(projected[key], {"sha256": self.index["artifacts"][rel]["sha256"],
                                             "size": self.index["artifacts"][rel]["size"]})
        filled = json.loads(json.dumps(report))
        self.assertEqual(filled["artifacts"], {})
        filled["artifacts"].update(projected)
        structural(filled, "qualification.schema.json")

    def test_refusal_paths_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = mirror(directory)
            with self.assertRaises(InvalidContract):
                build(artifacts=["../outside.md"], root=root)
            with self.assertRaises(InvalidContract):
                build(artifacts=[CATALOG_ARTIFACT, CATALOG_ARTIFACT], root=root)
            with self.assertRaises(InvalidContract):
                build(artifacts=["specification/core.txt"], root=root)
            (root / "specification" / "extra.txt").write_bytes(b"x")
            with self.assertRaises(InvalidContract):
                build(artifacts=["specification/extra.txt"], root=root)
            (root / "schemas" / "qualification.schema.json").unlink()
            missing = verify(build(), root=root)
            self.assertEqual(missing["status"], "MISMATCH")
            self.assertEqual(missing["unreadable_artifact_paths"],
                             ["schemas/qualification.schema.json"])
            # A record is caller-supplied bytes. An entry that is not an object, or a key that is
            # not a path string, must be a refusal rather than the AttributeError or TypeError that
            # reading a projected field off a scalar produces. These are shape refusals, so they run
            # against the real tree and cannot be confused with the unlink above.
            settled = build()
            for shape in ("a string", 5, None, ["specification/core.md"]):
                broken = json.loads(json.dumps(settled))
                broken["artifacts"]["specification/core.md"] = shape
                with self.subTest(entry=repr(shape)):
                    with self.assertRaises(InvalidContract):
                        verify(broken)
            # An object with no projected fields is not malformed, it simply does not agree with
            # disk, so it reports drift instead of refusing.
            hollow = json.loads(json.dumps(settled))
            hollow["artifacts"]["specification/core.md"] = {}
            self.assertEqual(verify(hollow)["changed_artifact_paths"],
                             ["specification/core.md"])
            invented = json.loads(json.dumps(settled))
            invented["artifacts"][7] = {"sha256": "0" * 64}
            with self.assertRaises(InvalidContract):
                verify(invented)

    def test_unindexed_normative_artifact_refuses_the_match_verdict(self):
        with tempfile.TemporaryDirectory() as directory:
            root = mirror(directory)
            base = build(root=root)
            (root / "specification" / "added.md").write_bytes(b"# Added profile notes\n")
            result = verify(base, root=root)
            self.assertEqual(result["status"], "MISMATCH")
            self.assertEqual(result["unindexed_paths"], ["specification/added.md"])
            self.assertEqual(result["record_problems"], ["unindexed_artifact"])

    def test_idc_write_emits_the_digested_record_verbatim(self):
        # The persistence path is the declared normalized form: canonical JSON plus one
        # final LF that the digest excludes.
        with tempfile.TemporaryDirectory() as directory:
            target = pathlib.Path(directory) / "index.json"
            written = write(self.index, target)
            raw = target.read_bytes()
            self.assertEqual(written, len(raw))
            self.assertEqual(raw, canonical_bytes(self.index))
            self.assertEqual(raw, independent_canonical(self.index) + b"\n")
            self.assertTrue(raw.endswith(b"\n"))
            self.assertFalse(raw.endswith(b"\n\n"))
            self.assertNotIn(b"\r", raw)
            reloaded = load(target)
            self.assertEqual(reloaded, self.index)
            self.assertEqual(index_sha256(reloaded), self.index["index_sha256"])
            self.assertEqual(verify(reloaded)["status"], "MATCH")

    def test_idc_independent_encoder_matches_the_fixed_corpus(self):
        for case, document in enumerate(fixed_corpus()):
            with self.subTest(case=case):
                self.assertEqual(independent_canonical(document), canonical(document))
                self.assertEqual(independent_digest(document), digest(document))
                self.assertEqual(independent_canonical(document) + b"\n",
                                 canonical_bytes(document))

    def test_idc_independent_encoder_matches_the_committed_records(self):
        canonicalised = {rel: entry for rel, entry in self.index["artifacts"].items()
                         if entry["canonical_sha256"] != NOT_CANONICAL}
        self.assertGreater(len(canonicalised), 0, "no structured artifact to cross-check")
        for rel, entry in sorted(canonicalised.items()):
            with self.subTest(artifact=rel):
                self.assertEqual(independent_canonical(entry), canonical(entry))
                # ``canonical_sha256`` records the digest of the artifact document, not of the
                # index row that describes it, so the cross-check must encode the artifact.
                document = load(ROOT.joinpath(*rel.split("/")))
                self.assertEqual(independent_digest(document), entry["canonical_sha256"])
        body = {key: value for key, value in self.index.items() if key != "index_sha256"}
        self.assertEqual(independent_canonical(body), canonical(body))
        self.assertEqual(independent_digest(body), self.index["index_sha256"])
        self.assertEqual(index_sha256(self.index), self.index["index_sha256"])
        self.assertEqual(independent_canonical(self.index) + b"\n",
                         canonical_bytes(self.index))
        freeze = load(ROOT / MANIFEST)
        self.assertEqual(independent_canonical(freeze), canonical(freeze))
        self.assertEqual(set(freeze), set(read_local_schema("baseline.schema.json")["properties"]))

    def test_idc_random_reordering_changes_nothing_and_array_order_stays_significant(self):
        chooser = random.Random(20261219)
        documents = fixed_corpus() + [self.index, {str(n): n for n in range(64)}]
        for number, document in enumerate(documents):
            for attempt in range(6):
                moved = reorder(document, chooser)
                with self.subTest(case=number, attempt=attempt):
                    self.assertEqual(independent_canonical(moved), canonical(moved))
                    self.assertEqual(independent_canonical(moved), independent_canonical(document))
                    self.assertEqual(canonical(moved), canonical(document))
        ordered = {"list": ["a", "b", "c"], "map": {"b": 1, "a": 2}}
        flipped = {"map": {"a": 2, "b": 1}, "list": ["c", "b", "a"]}
        self.assertEqual(independent_canonical(flipped), canonical(flipped))
        self.assertNotEqual(independent_canonical(ordered), independent_canonical(flipped),
                            "array order is part of the declared form and must not be re-sorted")
        self.assertIn(b'"list":["a","b","c"]', independent_canonical(ordered))

    def test_idc_the_shipped_encoder_refuses_values_outside_the_declared_dialect(self):
        # The scope difference is stated, not hidden: the independent encoder would
        # serialize these, the reference tool refuses them before it encodes.
        for label, document in (
                ("float", {"f": 1.5}), ("float-zero", {"f": 0.0}), ("nan", {"f": float("nan")}),
                ("infinity", {"f": float("inf")}), ("non-string-key", {2: "v"}),
                ("tuple", {"t": (1, 2)}), ("set", {"s": {"a"}}), ("object", {"o": object()}),
                ("over-safe-int", {"n": 2**53}), ("lone-surrogate", {"s": "\ud800"})):
            with self.subTest(value=label):
                with self.assertRaises(InvalidContract):
                    canonical(document)

    def test_idc_index_rebuilds_identically_from_a_randomly_ordered_declaration(self):
        chooser = random.Random(20261219)
        declared = sorted(list(ARTIFACT_SET))
        self.assertEqual(declared, sorted(ARTIFACT_SET))
        for attempt in range(8):
            order = list(ARTIFACT_SET)
            chooser.shuffle(order)
            self.assertNotEqual(order, sorted(order))
            moved = build(artifacts=order)
            with self.subTest(attempt=attempt):
                self.assertEqual(canonical_bytes(moved), canonical_bytes(self.index))
                self.assertEqual(moved["index_sha256"], self.index["index_sha256"])
                self.assertEqual(list(moved["artifacts"]), sorted(ARTIFACT_SET))
                self.assertEqual(independent_canonical(moved["artifacts"]),
                                 canonical(moved["artifacts"]))
                self.assertEqual(verify(moved)["status"], "MATCH")


if __name__ == "__main__":
    unittest.main()
