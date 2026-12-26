"""The thirteen externally generated language trees: what they pin, run and refuse.

Every check here reads the exported bytes or runs an exported program; none re-derives a tree
through a path the mission does not own. The determinism limb regenerates each tree twice and
compares against what was exported, the round-trip limb executes the interpreter targets and
compares their printed bytes against oaif.contract.canonical's spelling of the review value, and
the refusal limb drives each guard in oaif/sdk.py with an input it must reject. No native
toolchain runs here: the C, C++, and Rust scanners are proven by replaying their committed call
sequence over the canonical document, not by compiling them.
"""
import json
import re
import shutil
import sys
import unittest
import tempfile
from pathlib import Path

from collection_lane import CONTRACT_DIR
from probe_bounds import run_bounded

from oaif import GRAMMAR_IDENTITY as DIALECT_VERSION, register
from oaif.baseline import tracked_paths
from oaif.contract import InvalidContract, canonical, data_path, digest
from oaif.sdk import (BY_SLUG, CITATION_FIELDS, COLLECTION_NAMESPACE, LANGUAGES, RECORD_NAME,
                      ROUND_TRIP_CARRIER, SCOPE_CLASS, SDK_FORMAT,
                      SOURCE_CONTRACT, SOURCE_VALUE, _check_literal, build_tree, carrier_of,
                      contract_surface, manifest_bytes, normalise_value, resolve,
                      roundtrip_shape, scope_of, sha256_hex, spell, verify_tree)

ROOT = Path(__file__).resolve().parents[1]

COLLECTION_DIR = CONTRACT_DIR
CANONICAL_OCTETS = len(canonical(json.loads(
    (ROOT / SOURCE_VALUE).read_bytes().decode("utf-8"))))
PATH_SUFFIXES = (".json", ".md", ".py", ".yaml", ".yml", ".txt", ".c", ".h", ".cs", ".go", ".ts",
                 ".rs", ".java", ".hpp", ".cpp", ".proto")


def inputs():
    """The pinned contract and review value, read the way the generator reads them."""
    from oaif.contract import load, validate
    doc = validate(load(data_path(*SOURCE_CONTRACT.split("/"))))
    value = json.loads((ROOT / SOURCE_VALUE).read_bytes().decode("utf-8"))
    return doc, value


def generated_trees(directory_root):
    """{slug: (files, manifest record)} as generated, excluding the byte-compiled cache."""
    out = {}
    for entry in LANGUAGES:
        slug = entry["slug"]
        directory = directory_root / slug
        files = {path.name: path.read_bytes().decode("utf-8")
                 for path in sorted(directory.iterdir())
                 if path.is_file() and path.name != RECORD_NAME and path.name != "__pycache__"}
        record = json.loads((directory / RECORD_NAME).read_bytes().decode("utf-8"))
        out[slug] = (files, record)
    return out


def roundtrip_line(stdout: str, slug: str):
    """The (bytes, octets) one executed round-trip program printed, or a named failure."""
    lines = [line for line in stdout.decode("utf-8").splitlines() if line.strip()]
    prefix = f"OAIFSDK {slug} "
    emitted = [line for line in lines if line.startswith(prefix)]
    if len(emitted) != 1:
        raise AssertionError(f"the {slug} round-trip printed {len(emitted)} result lines, not one: "
                             f"{stdout.decode('utf-8', 'replace')!r}")
    _, _, hexed, octets = emitted[0].split(" ")
    raw = bytes.fromhex(hexed)
    if len(raw) != int(octets):
        raise AssertionError(f"the {slug} round-trip printed {octets} octets but {len(raw)} bytes "
                             "decode from its hex")
    return raw, int(octets)


def path_tokens(text: str) -> set[str]:
    """Every repository-path-shaped token in a manifest's own bytes.

    A token must carry a separator and end in a source suffix, which is what keeps the prose the
    manifests legitimately state ("oaif/3.0.0" as the round-trip carrier, "oaif.sdk/4.0.0" as their own
    format, "WIT/WASI" as a toolchain row) out of the citation census.
    """
    return {chunk for chunk in re.split(r"[^A-Za-z0-9_./+-]+", text)
            if "/" in chunk and chunk.endswith(PATH_SUFFIXES)}


def external_trees(test):
    from oaif.sdk import build_trees
    scratch = tempfile.TemporaryDirectory(prefix="oaif-sdk-")
    test.addCleanup(scratch.cleanup)
    directory = Path(scratch.name)
    build_trees(directory)
    return directory


class SdkTrees(unittest.TestCase):
    """The external trees: their spread, determinism, pins and honesty."""

    def setUp(self):
        self.doc, self.value = inputs()
        self.sdk_dir = external_trees(self)
        self.trees = generated_trees(self.sdk_dir)

    def test_every_mission_language_row_carries_a_committed_tree(self):
        """One tree per mission language, no tree for any language outside the mission."""
        slugs_on_disk = sorted(path.name for path in self.sdk_dir.iterdir() if path.is_dir())
        self.assertEqual(slugs_on_disk, sorted(entry["slug"] for entry in LANGUAGES),
                         "sdk/ holds trees for languages the mission section 11 does not name, or "
                         "is missing one it does")
        self.assertEqual(len(LANGUAGES), 13, "the mission names thirteen languages")
        self.assertFalse(any(path.startswith("sdk/") for path in tracked_paths()))
        from oaif.sdk import build_trees
        with self.assertRaises(InvalidContract):
            build_trees(ROOT / "sdk")
        with self.assertRaises(InvalidContract):
            build_trees(self.sdk_dir)
        from oaif.sdk import verify_trees
        report = verify_trees(self.sdk_dir)
        self.assertEqual(report["status"], "SDK_TREES_VERIFIED")
        self.assertEqual(report["languages"], 13)
        self.assertEqual(sorted(report["slugs"]), slugs_on_disk)
        for slug, (files, record) in self.trees.items():
            self.assertEqual(record["slug"], slug)
            self.assertEqual(record["language"], BY_SLUG[slug]["language"])
            self.assertEqual(record["contract"]["source"], SOURCE_CONTRACT)
            self.assertTrue(files, f"{slug}: the committed tree holds no artifact")
            for name, body in files.items():
                self.assertNotIn("\r", body, f"{slug}/{name} carries a carriage return")

    def test_regeneration_is_a_pure_function_of_the_inputs(self):
        """Two generations over one contract answer with the same bytes, and those are the bytes
        committed: nothing in a tree comes from the host that ran the generator."""
        for slug in BY_SLUG:
            with self.subTest(slug=slug):
                first_files, first_record = build_tree(slug, self.doc, self.value)
                second_files, second_record = build_tree(slug, self.doc, self.value)
                self.assertEqual(first_files, second_files,
                                 f"{slug}: two generations disagree about the sources")
                self.assertEqual(manifest_bytes(first_record), manifest_bytes(second_record),
                                 f"{slug}: two generations disagree about the manifest")
                committed_files, committed_record = self.trees[slug]
                self.assertEqual(first_files, committed_files,
                                 f"{slug}: regenerating from the pinned contract does not produce "
                                 "the committed sources")
                self.assertEqual(manifest_bytes(first_record),
                                 (self.sdk_dir / slug / RECORD_NAME).read_bytes(),
                                 f"{slug}: regenerating does not reproduce the committed manifest "
                                 "bytes")

    def test_manifest_pins_every_artifact_byte_for_byte(self):
        """Each manifest names the files beside it, pins their bytes, and cites only tracked paths."""
        # Non-vacuity first: the token census must be able to see the dangling reference this guard
        # exists to refuse, so the historical #412 shape is probed before any tree is trusted.
        self.assertEqual(path_tokens('{"evidence": "sdk/BUILD-EVIDENCE.json"}'),
                         {"sdk/BUILD-EVIDENCE.json"})
        tracked = set(tracked_paths())
        self.assertTrue(tracked, "no tracked inventory, so citation resolution would be vacuous")
        for slug, (files, record) in self.trees.items():
            with self.subTest(slug=slug):
                artifacts = record["artifacts"]
                self.assertEqual(set(artifacts), set(files),
                                 f"{slug}: the manifest and the tree disagree about which files "
                                 "exist")
                for name, pin in artifacts.items():
                    raw = files[name].encode("utf-8")
                    self.assertEqual(pin["octets"], len(raw), f"{slug}/{name}: octet drift")
                    self.assertEqual(pin["sha256"], sha256_hex(raw), f"{slug}/{name}: digest drift")
                verdict = verify_tree(slug, self.doc, self.value, files, record)
                self.assertEqual(verdict["status"], "TREE_VERIFIED")
                self.assertEqual(verdict["contract_sha256"], digest(self.doc))
                self.assertEqual(record["contract"]["sha256"], digest(self.doc))
                self.assertEqual(record["round_trip"]["source"], SOURCE_VALUE)
                self.assertEqual(record["round_trip"]["sha256"],
                                 sha256_hex(canonical(self.value)))
                self.assertEqual(record["round_trip"]["octets"], CANONICAL_OCTETS)
                # Reference resolution over the whole manifest, not only the fields verify_tree
                # knows about: a citation a reader cannot follow is the #412 defect whatever group
                # it hides in. verify_tree above is the per-field refusal for CITATION_FIELDS.
                cited = path_tokens(json.dumps(record, sort_keys=True))
                self.assertTrue(cited, f"{slug}: the manifest carries no path-shaped citation, so "
                                       "the resolution census below would prove nothing")
                self.assertEqual(sorted(cited - tracked), [],
                                 f"{slug}: the manifest cites paths no revision tracks")

    def test_no_tree_states_a_build_fact(self):
        """GENERATED_NOT_COMPILED on every tree: no toolchain ran, and the manifest says so."""
        for slug, (_files, record) in self.trees.items():
            with self.subTest(slug=slug):
                toolchain = record["toolchain"]
                self.assertEqual(toolchain["status"], "GENERATED_NOT_COMPILED")
                self.assertIs(toolchain["measured_on_this_host"], False)
                self.assertEqual(toolchain["name"], BY_SLUG[slug]["toolchain"])
                self.assertEqual(record["format"], SDK_FORMAT)
                self.assertEqual(record["generator"]["entry_point"], "python -m oaif.sdk build")
                self.assertEqual(record["round_trip"]["carrier"], ROUND_TRIP_CARRIER)
                limbs = {row["limb"] for row in record["not_expressed"]}
                self.assertEqual(limbs, {"profiles", "facets", "extensions", "description"},
                                 f"{slug}: the not-expressed limbs drifted from the mission's")

    def test_every_tree_declares_the_single_contract_scope(self):
        """Owner decision F-2: the demo scope is an emitted fact of the tree, not prose about it.

        Three limbs. Every committed manifest carries the generator's own scope block, byte for byte
        the same for all thirteen trees. Every tree also states the scope class in exactly one of the
        sources it emits, which is the header a reader opens before the manifest. And no identity the
        interface collection declares reaches a tree: the contract identities under
        collection/contracts/ are read at run time and required absent from every committed
        file, with the example contract's own id required present in the same scan so the probe is
        shown to see a presence before it is trusted with an absence.
        """
        expected = scope_of(self.doc, SOURCE_CONTRACT)
        self.assertEqual(expected["class"], SCOPE_CLASS)
        contracts = sorted(json.loads((COLLECTION_DIR / name).read_text(encoding="utf-8"))["id"]
                           for name in sorted(p.name for p in COLLECTION_DIR.glob("*.json")))
        self.assertTrue(contracts, "no collection contract identity was found for the absence probe")
        self.assertEqual(len(contracts), len(set(contracts)),
                         "the collection identities are not distinct, so counting them would count "
                         "files rather than identities")
        self.assertTrue(all(c.startswith(COLLECTION_NAMESPACE) for c in contracts),
                        "an identity outside the collection namespace was read into the census")
        self.assertNotIn(self.doc["id"], contracts,
                         "the source contract is itself in the collection, so the scope it declares "
                         "would no longer be the limit F-2 states")
        for slug, (files, record) in self.trees.items():
            with self.subTest(slug=slug):
                self.assertEqual(record["scope"], expected,
                                 f"{slug}: the committed scope declaration is not the one the "
                                 "generator states, so the trees do not declare one scope")
                self.assertEqual(record["scope"]["contracts_projected"], 1)
                self.assertEqual(record["scope"]["collection_identities_projected"], 0)
                self.assertEqual(record["scope"]["projected_from"]["id"], self.doc["id"])
                self.assertEqual(record["contract"]["id"], self.doc["id"])
                self.assertEqual(record["contract"]["source"], SOURCE_CONTRACT)
                carriers = sorted(name for name, body in files.items() if SCOPE_CLASS in body)
                self.assertEqual(len(carriers), 1,
                                 f"{slug}: {len(carriers)} emitted sources state the scope class, "
                                 f"expected the one header in {carriers}")
                # The presence control and the absence census run over one concatenated scan, so the
                # block below is shown to see the example contract's identity before it is trusted
                # with the claim that no collection identity is in it.
                blob = "".join(files[name] for name in sorted(files)) + json.dumps(record)
                self.assertIn(self.doc["id"], blob,
                              f"{slug}: the scan that reports the collection absent does not even "
                              "find the contract the tree was generated from")
                for identity in contracts:
                    self.assertNotIn(identity, blob,
                                     f"{slug}: a tree carries a collection contract identity, which "
                                     "the emitted scope declaration says none does")

    def test_register_joins_every_committed_tree_to_its_row(self):
        """External demonstration generation is not a delivered or qualified language SDK."""
        rows = {row["id"]: row for row in register.derived_rows()
                if row["record_class"] == "language_sdk"}
        self.assertEqual(len(rows), len(LANGUAGES))
        for entry in LANGUAGES:
            row = rows[f"SDK-{entry['slug']}"]
            with self.subTest(slug=entry["slug"]):
                self.assertIn(entry["slug"], self.trees)
                self.assertEqual(row["title"], entry["language"])
                self.assertEqual(row["evidence"], [])
                self.assertEqual(row["implementation_location"], [])
                self.assertEqual(row["implementation_status"], "NOT_IMPLEMENTED")
                self.assertEqual(row["verification_status"], "NOT_RUN")
                self.assertIn("No SDK artifact", row["known_limitations"])


@unittest.skipUnless(shutil.which("node"), "no node on this host to run the script targets")
class SdkRoundTrips(unittest.TestCase):
    """The byte proofs, executed where the host can execute them, replayed where it cannot."""

    def setUp(self):
        self.doc, self.value = inputs()
        self.canonical_raw = canonical(self.value)
        self.sdk_dir = external_trees(self)

    def _run_and_compare(self, argv, slug, cwd):
        done = run_bounded(argv, cwd=str(cwd), capture_output=True)
        self.assertEqual(done.returncode, 0,
                         f"{slug}: the round-trip exited {done.returncode}: "
                         f"{(done.stderr or b'').decode('utf-8', 'replace')!r}")
        # The programs label their result with the mission's language name, not the slug.
        raw, octets = roundtrip_line(done.stdout, BY_SLUG[slug]["language"])
        self.assertEqual(raw, self.canonical_raw,
                         f"{slug}: the program printed bytes that are not the canonical review "
                         "value")
        self.assertEqual(octets, len(self.canonical_raw))
        self.assertEqual(sha256_hex(raw), sha256_hex(self.canonical_raw))
        record = json.loads((self.sdk_dir / slug / RECORD_NAME).read_bytes().decode("utf-8"))
        self.assertEqual(record["round_trip"]["sha256"], sha256_hex(raw),
                         f"{slug}: the manifest pins a digest the executed program does not print")

    def test_python_roundtrip_prints_the_canonical_review_value_bytes(self):
        """The committed Python program builds, encodes, reads back and prints the canonical bytes."""
        self._run_and_compare([sys.executable, "oaif_roundtrip.py"], "PYTHON", self.sdk_dir / "PYTHON")

    def test_javascript_roundtrip_prints_the_canonical_review_value_bytes(self):
        """The committed module runs under node and prints the same canonical bytes."""
        self._run_and_compare(["node", "oaif_roundtrip.mjs"], "JAVASCRIPT",
                              self.sdk_dir / "JAVASCRIPT")

    def test_typescript_roundtrip_runs_under_type_erasure_not_typecheck(self):
        """Node runs the .ts by stripping types: a run, and the tree says it proves no typing."""
        self._run_and_compare(["node", "oaif_roundtrip.ts"], "TYPESCRIPT", self.sdk_dir / "TYPESCRIPT")
        runtime = BY_SLUG["TYPESCRIPT"]["runtime"]
        self.assertEqual(runtime["kind"], "TYPE_ERASURE_NOT_TYPECHECK")
        self.assertEqual(BY_SLUG["TYPESCRIPT"]["typecheck_toolchain"], "tsc")
        source = (self.sdk_dir / "TYPESCRIPT" / "oaif_roundtrip.ts").read_bytes().decode("utf-8")
        self.assertIn("That is a run, not a type", source,
                      "the TypeScript round-trip no longer states that running it is not "
                      "typechecking it")


class SdkScannerReplay(unittest.TestCase):
    """The C, C++, and Rust scanners: their committed literals, and their algorithm replayed.

    No native toolchain runs here, so the proof has two limbs. The first reads the committed
    sources and pins the exact sequence of literals their expect() calls carry, in textual order,
    so an edit to any scanner literal fails. The second restates the committed algorithm -- the
    same expect/quoted cursor walk with the same per-field structure and the same value
    comparisons -- in Python and runs it over the canonical review value: it must consume the
    document to its last byte, with every quoted region equal to the record the tree declares.
    """

    # One row per static target: the directory the tree is committed under, the readback
    # function's bounds in the program, and the call spelling of its scanner.
    SCANNERS = {
        "C": ("C", "static int readback", "static void report",
              r'expect\("((?:[^"\\]|\\.)*)"\)'),
        "C++": ("C_PLUS", "bool readback", "void report",
                r'expect\(cur, "((?:[^"\\]|\\.)*)"\)'),
        "Rust": ("RUST", "fn readback", "fn report",
                 r'expect\(text, &mut at, "((?:[^"\\]|\\.)*)"\)'),
    }

    # The literal sequence the three scanners carry, in textual order: loop bodies contribute
    # their literals once, because the source text holds the loop, not its iterations.
    SKELETON = ['{"format":', ',"type":', ',"value":{', '"blob":', ',"fixed":', '[', ',', ']',
                ',"items":', '[', ',', ']', ',"label":', 'null', ',"metadata":', '{', ',', ':',
                '}', ',"variant":', '{"tag":', ',"value":', '}', '}}']

    def test_static_targets_scan_the_canonical_document_byte_for_byte(self):
        _doc, value = inputs()
        self.sdk_dir = external_trees(self)
        document = canonical(value).decode("utf-8")
        for slug, (directory, start, end, pattern) in self.SCANNERS.items():
            with self.subTest(slug=slug):
                source = (self.sdk_dir / directory / {
                    "C": "oaif_roundtrip.c", "C++": "oaif_roundtrip.cpp",
                    "Rust": "oaif_roundtrip.rs"}[slug]).read_bytes().decode("utf-8")
                body = source[source.index(start):source.index(end)]
                literals = [match.group(1).replace('\\"', '"').replace("\\\\", "\\")
                            for match in re.finditer(pattern, body)]
                self.assertEqual(literals, self.SKELETON,
                                 f"{slug}: the committed scanner's literals drifted from the "
                                 "sequence the canonical document's structure requires")
                self.assertTrue(self._replay(document, value),
                                f"{slug}: the restated scanner algorithm does not consume the "
                                "canonical review value to its last byte")

    def _replay(self, document, value):
        """The committed readback algorithm, restated: cursor, expect, quoted, compare."""
        at = 0

        def expect(literal):
            nonlocal at
            if document[at:at + len(literal)] != literal:
                return False
            at += len(literal)
            return True

        def quoted():
            nonlocal at
            if not expect('"'):
                return None
            start = at
            while at < len(document) and document[at] != '"':
                at += 1
            if at >= len(document):
                return None
            found = document[start:at]
            at += 1
            return found

        record = value["value"]
        if not expect('{"format":') or quoted() != value["format"]:
            return False
        if not expect(',"type":') or quoted() != value["type"]:
            return False
        if not expect(',"value":{'):
            return False
        if not expect('"blob":') or quoted() != record["blob"]:
            return False
        if not expect(',"fixed":') or not expect('['):
            return False
        for index, item in enumerate(record["fixed"]):
            if index and not expect(','):
                return False
            if quoted() != item:
                return False
        if not expect(']') or not expect(',"items":') or not expect('['):
            return False
        for index, item in enumerate(record["items"]):
            if index and not expect(','):
                return False
            if quoted() != item:
                return False
        if not expect(']') or not expect(',"label":'):
            return False
        if record["label"] is None:
            if not expect('null'):
                return False
        elif quoted() != record["label"]:
            return False
        if not expect(',"metadata":') or not expect('{'):
            return False
        for index, (key, item) in enumerate(sorted(record["metadata"].items())):
            if index and not expect(','):
                return False
            if quoted() != key:
                return False
            if not expect(':') or quoted() != item:
                return False
        if not expect('}') or not expect(',"variant":') or not expect('{"tag":'):
            return False
        if quoted() != record["variant"]["tag"]:
            return False
        if not expect(',"value":') or quoted() != record["variant"]["value"]:
            return False
        if not expect('}') or not expect('}}'):
            return False
        return at == len(document)


class SdkRefusals(unittest.TestCase):
    """Every guard in the generator, driven with an input it must refuse."""

    def setUp(self):
        self.doc, self.value = inputs()

    def test_values_outside_the_carrier_class_are_refused(self):
        """A review value the generator cannot spell without an escape is refused, node by node."""
        for bad, why in ((True, "a boolean"), (3.14, "an unquoted float"), (7, "an unquoted int"),
                         ("caf\u00e9", "a non-ascii string"), ('say "hi"', "an embedded quote"),
                         ("back\\slash", "a backslash"), ("line\nbreak", "a newline")):
            with self.subTest(bad=why):
                with self.assertRaises(InvalidContract):
                    normalise_value(bad, "value")
        with self.assertRaises(InvalidContract):
            normalise_value({"bad-key": "x"}, "value")
        self.assertEqual(normalise_value(None, "value"), None)
        self.assertEqual(normalise_value("ok", "value"), "ok")
        self.assertEqual(normalise_value(["a", None], "value"), ["a", None])
        self.assertEqual(normalise_value({"b": "2", "a": None}, "value"), {"a": None, "b": "2"})

    def test_constructs_a_language_cannot_carry_are_refused_by_name(self):
        """A type kind or primitive the target's table does not map is a refusal, not a silence."""
        # C maps no decimal (no exact decimal type) and emits no declaration for an external type,
        # so both refusals are read off the committed tables rather than assumed.
        surface = {"types": {"Thing": {"kind": "external", "spec": {}}},
                   "members": {"fetch": {"kind": "query", "type": "decimal"}}}
        mappings, refusals = resolve(surface, "C")
        refused = {row["construct"] for row in refusals}
        self.assertIn("type kind external", refused)
        self.assertIn("primitive decimal", refused)
        self.assertEqual(mappings, [])
        with self.assertRaises(InvalidContract):
            contract_surface({"types": {"Thing": {"kind": "galaxy", "spec": {}}}, "members": {}})

    def test_carriers_and_shapes_refuse_what_they_cannot_carry(self):
        """carrier_of and roundtrip_shape refuse an unresolvable field instead of approximating."""
        with self.assertRaises(InvalidContract):
            roundtrip_shape(self.doc, {"type": "NotThis", "format": self.value["format"],
                                       "value": {}})
        wrong_fields = dict(self.value)
        wrong_fields["value"] = {"blob": "x"}
        with self.assertRaises(InvalidContract):
            roundtrip_shape(self.doc, wrong_fields)
        no_record = dict(self.doc)
        no_record["members"] = {"sink": {"kind": "query", "output": "string"}}
        with self.assertRaises(InvalidContract):
            roundtrip_shape(no_record, self.value)
        with self.assertRaises(InvalidContract):
            carrier_of(self.doc, "DeclaredNowhere", "test")
        tensor_doc = dict(self.doc)
        tensor_doc["types"] = dict(self.doc["types"], Tens={"kind": "tensor", "spec": {}})
        with self.assertRaises(InvalidContract):
            carrier_of(tensor_doc, "Tens", "test")

    def test_verify_tree_refuses_a_manifest_that_disagrees_with_its_bytes(self):
        """Each drift the manifest can carry -- bytes, file set, pin, format, host claim, dangling
        citation -- refuses."""
        slug = "PYTHON"
        files, record = build_tree(slug, self.doc, self.value)
        self.assertEqual(verify_tree(slug, self.doc, self.value, files, record)["status"],
                         "TREE_VERIFIED")
        drifts = {
            "a flipped source byte": (dict(files, **{"oaif_contract.py": files["oaif_contract.py"]
                                                     + " "}), record),
            "a removed artifact": ({name: body for name, body in files.items()
                                    if name != "oaif_contract.py"}, record),
            "an unlisted artifact": (dict(files, **{"extra.txt": "x"}), record),
            "a contract pin from elsewhere": (files, dict(record, contract=dict(
                record["contract"], sha256="0" * 64))),
            "a foreign manifest format": (files, dict(record, format="oaif.sdk/0.0.0")),
            "another language's manifest": (files, dict(record, slug="C", language="C")),
            "a host-measured toolchain claim": (files, dict(record, toolchain=dict(
                record["toolchain"], measured_on_this_host=True))),
            "a citation to a path nothing tracks": (files, dict(record, contract=dict(
                record["contract"], source="sdk/BUILD-EVIDENCE.json"))),
            "a citation to an uncommitted module": (files, dict(record, generator=dict(
                record["generator"], module="oaif/no_such_module.py"))),
            "a citation escaping the repository root": (files, dict(record, generator=dict(
                record["generator"], module="../outside/sdk.py"))),
            "a dropped source citation": (files, dict(record, contract={
                key: body for key, body in record["contract"].items() if key != "source"})),
            "a round-trip digest that is not the value's": (files, dict(record, round_trip=dict(
                record["round_trip"], sha256="0" * 64))),
            "a dropped scope declaration": (files, {k: v for k, v in record.items()
                                                    if k != "scope"}),
            "a scope widened to the collection": (files, dict(record, scope=dict(
                record["scope"], collection_identities_projected=1))),
            "a scope claiming equivalence": (files, dict(record, scope=dict(
                record["scope"], not_claimed=["semantic equivalence between a generated kit and the "
                                              "reference checker"]))),
        }
        for why, (bad_files, bad_record) in drifts.items():
            with self.subTest(drift=why):
                with self.assertRaises(InvalidContract):
                    verify_tree(slug, self.doc, self.value, bad_files, bad_record)
        with self.assertRaises(InvalidContract):
            verify_tree("COBOL", self.doc, self.value, files, record)

    def test_literals_that_need_an_escape_are_refused(self):
        """The one quoting rule holds: a literal needing an escape or a non-ascii byte refuses."""
        self.assertEqual(_check_literal("plain", "test"), "plain")
        for bad in ('say "hi"', "back\\slash", "tab\there", "line\nbreak", "caf\u00e9"):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidContract):
                    _check_literal(bad, "test")
        self.assertEqual(spell(None, "f"), "null")
        self.assertEqual(spell("ok", "f"), '"ok"')
        self.assertEqual(spell(["a", None], "f"), '["a",null]')
        self.assertEqual(spell({"b": None, "a": "x"}, "f"), '{"a":"x","b":null}')
        for bad in (True, 3, 2.5):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidContract):
                    spell(bad, "f")
        with self.assertRaises(InvalidContract):
            build_tree("COBOL", self.doc, self.value)


class SdkCarrierClaim(unittest.TestCase):
    """The published prose names the grammar the manifests actually pin.

    ``docs/mapping-guide.md`` stated the round-trip carrier as the ``oaif/4.0.0`` string while every
    committed manifest records the string ``oaif/sdk.py`` builds from ``INTERFACE_GRAMMAR_IDENTITY``,
    which is ``3.0.0``; the SDK compile workflow repeats the 4.0.0 wording in its header and its
    assertion step. A green compile run is evidence about the grammar the carrier names, so the prose
    that ships the claim has to name the same grammar the bytes do. These legs read the generator's own
    constant rather than a copy of it.
    """

    GUIDE = ROOT / "docs" / "mapping-guide.md"

    def test_every_committed_manifest_pins_the_constant_carrier(self):
        trees = generated_trees(external_trees(self))
        self.assertEqual(len(trees), 13, "the SDK census is not reading the thirteen language trees")
        disagreeing = {slug: record["round_trip"]["carrier"]
                       for slug, (_, record) in trees.items()
                       if record["round_trip"]["carrier"] != ROUND_TRIP_CARRIER}
        self.assertEqual(disagreeing, {},
                         "committed manifests carry a carrier the generator does not build: "
                         + json.dumps(disagreeing, sort_keys=True))

    def test_mapping_guide_states_the_carrier_the_generator_builds(self):
        text = self.GUIDE.read_text(encoding="utf-8")
        self.assertIn(f"`{ROUND_TRIP_CARRIER}`", text,
                      f"docs/mapping-guide.md does not publish the carrier the constant spells "
                      f"({ROUND_TRIP_CARRIER!r}), so a reader cites a grammar no manifest pins")
        self.assertNotIn(f"canonical oaif/{DIALECT_VERSION} review value bytes", text,
                         f"the guide restates the carrier as a {DIALECT_VERSION} claim; the 13 "
                         f"manifests and the constant both say {ROUND_TRIP_CARRIER}, so a green "
                         f"SDK compile run is not {DIALECT_VERSION} evidence")


if __name__ == "__main__":
    unittest.main()