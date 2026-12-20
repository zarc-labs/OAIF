"""Canonical digest index: determinism, coverage, tamper and ordering."""
import hashlib
import json
import os
import pathlib
import random
import shutil
import tempfile
import unicodedata
import unittest

from jsonschema import Draft202012Validator
from unittest import mock
from oaif import baseline
from oaif.baseline import MANIFEST
from oaif.catalog import entries
from oaif.contract import (ROOT, InvalidContract, canonical, digest, load,
                           read_local_schema, structural)
from oaif.digest_index import (ARTIFACT_SET, CATALOG_ARTIFACT, COLLATION, FORMAT, NOT_CANONICAL,
                               artifact_id, artifact_pins, baseline_agreement, build,
                               canonical_bytes, catalog_sha256, discover, index_sha256,
                               qualification_artifacts, output_target, read_artifact,
                               record_target, sort_paths, summary, verify, write)
from oaif.qualification import template

# Both spellings are tried: discovery puts tests/ on the path, `python -m unittest tests.<mod>`
# puts only the repository root there. Every child process this module starts is routed
# through this one bounded helper, so no probe can hang the campaign (OAIF-QA-020).
try:
    from probe_bounds import LINK_BOUND_SECONDS, run_bounded
except ImportError:
    from tests.probe_bounds import LINK_BOUND_SECONDS, run_bounded


def make_link(target, link):
    """Point ``link`` at ``target`` with whatever kind of link this platform allows.

    Returns the kind, or ``None`` where the host grants no link at all -- a Windows account
    without the symlink privilege cannot make one, and a junction cannot name a file. A gate
    that cannot be exercised is reported as unexercised, never as a pass.

    A link to a path that does not exist is refused outright rather than created: ``mklink``
    happily builds a junction to a missing target, which reads as absent through ``exists()`` yet
    still occupies the path, so an unexercised gate would quietly leave the tree unreadable.
    """
    target = pathlib.Path(target)
    if not target.is_dir() and not target.is_file():
        raise ValueError("no link can be made to a path that does not exist: " + str(target))
    try:
        link.symlink_to(target, target_is_directory=target.is_dir())
        return "symlink"
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        result = run_bounded(["cmd", "/c", "mklink", "/J", str(link), str(target)],
                             capture_output=True, bound=LINK_BOUND_SECONDS)
        if result.returncode == 0 and os.path.lexists(link):
            return "junction"
    return None


def drop_link(link):
    """Remove a link and only the link: never the directory it points at."""
    if link.is_dir() and not link.is_symlink():
        os.rmdir(link)  # a junction: the link goes, the tree it names stays
    else:
        link.unlink()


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
        # SEC-06: one containment rule covers the leaves and the ancestors between them. A glob
        # lists a directory reached through a link exactly as eagerly as a real one, so the link
        # is planted in a mirrored tree and every entry point is shown to refuse it -- tamper
        # driven, with a control build immediately before and the same tree read again after the
        # link is removed, so the gate is shown to close on the tampered tree and not on the tree.
        with tempfile.TemporaryDirectory() as directory:
            root = mirror(directory)
            outside = pathlib.Path(directory) / "outside" / "specification"
            outside.mkdir(parents=True)
            with open(outside / "core.md", "wb") as stream:
                stream.write(b"# a tree this index does not attest\n")
            before = build(root=root)
            control = before["artifacts"]["specification/core.md"]["sha256"]
            shutil.rmtree(root / "specification")
            kind = make_link(outside, root / "specification")
            if kind is None:
                # Neither a symlink nor a junction can be made here, so the rule cannot be
                # exercised on this host. That is stated, not reported as a pass: a link that was
                # never created is absent even to lstat, so an unreadable path may not stand in
                # for an unexercised gate.
                self.assertFalse(os.path.lexists(root / "specification"))
            else:
                try:
                    for label, call in (("discover", lambda: discover(root)),
                                        ("build", lambda: build(root=root)),
                                        ("read_artifact",
                                         lambda: read_artifact("specification/core.md", root=root)),
                                        ("verify", lambda: verify(before, root=root))):
                        with self.subTest(entry=label):
                            with self.assertRaises(InvalidContract):
                                call()
                finally:
                    drop_link(root / "specification")
            mirror(root)
            self.assertEqual(build(root=root)["artifacts"]["specification/core.md"]["sha256"],
                             control, "the tree stopped being readable after the link was removed")
            # The leaf half of the rule, in a tree whose ancestors are all real, so the refusal
            # below is the leaf and not the directory above it.
            leaf_root = mirror(pathlib.Path(directory) / "leaf-tree")
            foreign = pathlib.Path(directory) / "foreign.json"
            with open(foreign, "wb") as stream:
                stream.write(b'{"profiles": {}}')
            leaf = make_link(foreign, leaf_root / "schemas" / "profiles.json")
            if leaf is None:
                # Windows without the symlink privilege makes no file link and no file junction,
                # so the leaf refusal is unexercised here and is stated rather than counted.
                self.assertTrue((leaf_root / "schemas" / "profiles.json").is_file())
            else:
                with self.assertRaises(InvalidContract):
                    read_artifact("schemas/profiles.json", root=leaf_root)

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
        self.assertEqual(len(ARTIFACT_SET), 29)
        self.assertEqual(len(set(ARTIFACT_SET)), len(ARTIFACT_SET))
        self.assertEqual(sorted(ARTIFACT_SET), list(discover(ROOT)))
        self.assertEqual(sorted(self.index["artifacts"]), sorted(ARTIFACT_SET))
        self.assertEqual(self.index["artifact_count"], len(ARTIFACT_SET))
        self.assertEqual(verify(self.index)["unindexed_paths"], [])
        for rel in ARTIFACT_SET:
            with self.subTest(artifact=rel):
                self.assertTrue(ROOT.joinpath(*rel.split("/")).is_file())
        self.assertEqual(summary(self.index)["groups"],
                         {"bindings": 1, "schemas": 16, "specification": 12})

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
        # SEC-08: the order is a written rule, not the default collation. Raw code-point ordering
        # sorts a name by the characters it holds, so a name written with a combining mark orders
        # differently from the same name written precomposed, and two producers of one index could
        # order one artifact set differently. The rule is NFC then the path, and it is shown to
        # hold in both forms and to differ from the raw collation it replaces.
        decomposed, precomposed, plain = "e\u0301.md", "\u00e9.md", "f.md"
        self.assertNotEqual(decomposed, precomposed)
        self.assertEqual(unicodedata.normalize("NFC", decomposed), precomposed)
        self.assertEqual(COLLATION, "unicode NFC of the path, then the path as the tie-breaker")
        composed = [unicodedata.normalize("NFC", name)
                    for name in sort_paths([decomposed, plain])]
        self.assertEqual(composed, [unicodedata.normalize("NFC", name)
                                    for name in sort_paths([precomposed, plain])])
        self.assertEqual(sort_paths([decomposed, plain]).index(plain),
                         sort_paths([precomposed, plain]).index(plain))
        self.assertEqual(list(sort_paths([decomposed, plain])), [plain, decomposed])
        # The near-miss: without the rule the same pair orders oppositely by form alone.
        self.assertEqual(sorted([decomposed, plain]), [decomposed, plain])
        self.assertEqual(sorted([precomposed, plain]), [plain, precomposed])
        # End to end: two trees holding one document under the two forms put it at the same
        # position, and each record still names its file as it is on disk.
        orders = []
        for form in (decomposed, precomposed):
            with tempfile.TemporaryDirectory() as directory:
                base = pathlib.Path(directory) / "specification"
                base.mkdir(parents=True)
                for name in (form, plain):
                    with open(base / name, "wb") as stream:
                        stream.write(b"# one document\n")
                declared = ["specification/" + form, "specification/" + plain]
                record = build(artifacts=list(reversed(declared)), root=pathlib.Path(directory))
                self.assertEqual(list(record["artifacts"]),
                                 ["specification/" + plain, "specification/" + form])
                self.assertEqual(record["artifacts"]["specification/" + form]["uri"],
                                 "oaif:artifact/specification/" + form)
                orders.append([unicodedata.normalize("NFC", key) for key in record["artifacts"]])
        self.assertEqual(orders[0], orders[1],
                         "the same two artifacts ordered differently by normalisation form")
        self.assertEqual(orders[0], ["specification/f.md", "specification/\u00e9.md"])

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
            # The record writer's RELATIVE destination is held to the same rule as every path this
            # module reads: an empty string, a traversal, a dot or empty segment, a Windows
            # separator and a non-path are refusals rather than a write somewhere the index does not
            # attest. Each is a near-miss of the one relative shape the rule admits. An absolute
            # destination is the other half of the writer's contract, and it is asserted below
            # rather than refused here, because the step that assembles this record in CI writes it
            # outside the checkout it attests.
            for target in ("", "governance/../index.json",
                           "governance/./index.json", "governance//index.json",
                           "governance/", "governance\\index.json", 7):
                with self.subTest(target=repr(target)):
                    with self.assertRaises(InvalidContract):
                        write(self.index, target, root=root)
            # The matched acceptance case, in the same breath: the identical record written to
            # the identical tree at the one admitted shape lands as exactly those bytes, so the
            # refusals above are a rule and not a writer that fails whatever it is given.
            self.assertEqual(write(self.index, "index.json", root=root),
                                 (root / "index.json").stat().st_size)
            self.assertEqual((root / "index.json").read_bytes(), canonical_bytes(self.index))
            # An absolute destination lands where it was named and nowhere else. This is the shape
            # ``.github/workflows/verify.yml:763`` uses for the durable evidence bundle, so the
            # positive case is the production case: bytes at the named path, and the attested tree
            # unchanged by a write that was pointed outside it.
            inventory = sorted(str(p.relative_to(root)) for p in root.rglob("*"))
            with tempfile.TemporaryDirectory() as elsewhere:
                target = pathlib.Path(elsewhere) / "digest-index.json"
                self.assertEqual(write(self.index, str(target), root=root),
                                 target.stat().st_size)
                self.assertEqual(target.read_bytes(), canonical_bytes(self.index))
                self.assertEqual(sorted(str(p.relative_to(root)) for p in root.rglob("*")),
                                 inventory, "an absolute destination also wrote in the tree")
            # A Windows-shaped destination is a root only where the host has drive roots. A POSIX
            # writer says so instead of creating a file named ``Z:\x``, and the classification, not
            # the write, is what is asserted on the other host.
            windows_style = "Z:/audit-digest-index/index.json"
            if os.name == "nt":
                self.assertEqual(output_target(windows_style, root=root),
                                 pathlib.Path(windows_style))
            else:
                with self.assertRaises(InvalidContract):
                    output_target(windows_style, root=root)
            # And the resolver a relative target joins through is still the one rule: an absolute
            # path and a traversal are refused by record_target before any byte is written, because
            # that function's whole subject is a path inside the tree.
            for target in ("../outside.json", str(pathlib.Path(directory) / "index.json")):
                with self.subTest(target=repr(target)):
                    with self.assertRaises(InvalidContract):
                        record_target(target, root=root)
            self.assertEqual(record_target("governance/index.json", root=root),
                                 root / "governance" / "index.json")
            # PYP-09 held as far as its premise goes: the digest-index writer and the freeze-manifest
            # writer share one rule for a relative destination, and differ on exactly one shape --
            # an absolute target -- because one of the two outputs is committed bytes and the other
            # is an uploaded artifact that lives outside the checkout by design.
            # ``baseline.write`` builds the manifest and verifies it before it looks at the
            # destination, and on this branch neither step can pass (the freeze record is re-pinned
            # once, at integration), so the build and the verify are replaced with stand-ins and
            # what is exercised is the writer's own destination rule. Nothing here may write into
            # the real tree: refused targets are refused before any resolver call, admitted ones are
            # admitted under a resolver redirected into the temporary tree, and the freeze record's
            # bytes are re-read at the end to prove the real tree did not move.
            (root / "governance").mkdir(exist_ok=True)
            committed = (ROOT / MANIFEST).read_bytes()
            real_governance = sorted(p.name for p in (ROOT / "governance").iterdir())
            # The fields the writer reports back, so it reaches its destination rule and returns
            # instead of raising on the way out.
            stub_manifest = {"files": [], "source_revision": "0" * 40,
                             "last_settled_verdict_run": 1, "last_settled_verdict_tests": 1,
                             "last_settled_verdict_revision": "0" * 40,
                             "verdict_at_source_revision": True,
                             "verdict_revision_relation": "EQUAL_TO_FROZEN_REVISION"}

            def freeze_writer(target):
                """The freeze writer's destination rule, with the manifest build stepped over and
                its resolver left exactly as shipped."""
                with mock.patch.object(baseline, "build", return_value=stub_manifest), \
                        mock.patch.object(baseline, "verify"):
                    return baseline.write(1, 1, "a" * 40, None, target)

            def redirected_writer(target):
                """The same rule, with the resolver answering inside the temporary tree so a target
                its rule admits cannot reach the real ``governance/``."""
                with mock.patch.object(baseline, "build", return_value=stub_manifest), \
                        mock.patch.object(baseline, "verify"), \
                        mock.patch.object(baseline, "data_path",
                                          side_effect=lambda *parts: root.joinpath(*parts)):
                    return baseline.write(1, 1, "a" * 40, None, target)

            # The relative malformations both writers refuse: a traversal and a Windows separator,
            # the last reaching a path the resolver would join rather than one it would attest. Each
            # writer is shown refusing it, so the shared rule is a measurement and not a quote.
            for target in ("governance/../index.json", "governance\\index.json"):
                with self.subTest(target=repr(target)):
                    with self.assertRaises(InvalidContract):
                        freeze_writer(target)
                    with self.assertRaises(InvalidContract):
                        write(self.index, target, root=root)
            # The one shape they differ on, asserted in both directions. A POSIX-absolute path and
            # the repository's own absolute manifest path are refusals for the freeze writer, which
            # only ever writes committed bytes into the tree, and destinations for this writer, whose
            # only production caller parks the record in the CI evidence directory. The acceptance
            # side is asserted through ``output_target``, the resolver, so that naming a real path
            # proves the classification without creating the file.
            for target in ("/tmp/index.json", str(ROOT / "governance" / "index.json")):
                with self.subTest(target=repr(target)):
                    with self.assertRaises(InvalidContract):
                        freeze_writer(target)
                    self.assertEqual(output_target(target, root=root), pathlib.Path(target))
            self.assertEqual(sorted(p.name for p in (root / "governance").iterdir()), [],
                             "a refused target wrote a file anyway")
            # The two writers share the rule for every shape a relative target can get wrong, and
            # this block records that overlap rather than the difference it used to be.
            # ``baseline.write`` resolves its target through ``repository_target``, the containment
            # rule a committed record is held to, and that rule refuses the same shapes this module
            # refuses for a relative destination: a dot segment, a trailing separator, an empty
            # segment. The one shape where the two are deliberately not the same is an absolute
            # target, asserted above in both directions. The one shape that is still not a refusal
            # for the freeze writer is the empty target, because ``out or MANIFEST`` substitutes the
            # default manifest path before the rule ever sees it -- a default, not a caller escape.
            # Each direction is asserted rather than assumed, so the overlap stays visible work and
            # not a silent agreement between them.
            with self.assertRaises(InvalidContract):
                write(self.index, "", root=root)
            redirected_writer("")
            self.assertTrue(root.joinpath(*MANIFEST.split("/")).is_file(),
                            "the freeze writer's default target did not land where it says")
            landed_default = sorted(p.name for p in (root / "governance").iterdir())
            # A dot segment used to be admitted by the freeze writer's shape rule and reached the
            # filesystem; ``repository_target`` refuses it as an unnormalized target.
            with self.assertRaises(InvalidContract):
                redirected_writer("governance/./index.json")
            # A trailing separator used to be admitted and fail at the filesystem with ``OSError``;
            # it is now a contract refusal, so the writer refuses it before any byte is attempted.
            with self.assertRaises(InvalidContract):
                redirected_writer("governance/")
            # The purpose this block keeps: a refused target writes nothing. Only the admitted
            # default manifest path landed, so the two refusals above left no file behind.
            self.assertEqual(sorted(p.name for p in (root / "governance").iterdir()),
                             landed_default, "a refused target wrote a file anyway")
            self.assertFalse((root / "governance" / "index.json").exists())
            for target in ("", "governance/./index.json", "governance//index.json", "governance/"):
                with self.subTest(target=repr(target)):
                    with self.assertRaises(InvalidContract):
                        write(self.index, target, root=root)
            self.assertEqual((ROOT / MANIFEST).read_bytes(), committed,
                             "the freeze record in the real tree moved")
            self.assertEqual(sorted(p.name for p in (ROOT / "governance").iterdir()),
                             real_governance, "the refused writes reached the real tree")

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
        # final LF that the digest excludes. The destination here is the repository-relative
        # spelling; an absolute one is honoured too, and what a relative destination may not be is
        # asserted in test_refusal_paths_fail_closed.
        with tempfile.TemporaryDirectory() as directory:
            root = pathlib.Path(directory)
            target = root / "index.json"
            written = write(self.index, "index.json", root=root)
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
