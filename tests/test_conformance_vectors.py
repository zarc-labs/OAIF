"""Keep the standalone conformance corpus honest against this implementation.

The corpus under ``conformance/`` is meant to be read by an independent
implementation of the declared canonical representation, so this suite has three
jobs. It proves the shipped expected bytes are what the repository's own
canonicaliser produces, so no vector was hand-computed or left stale. It proves
the manifest identifies the corpus by digest, so the corpus itself is
byte-identifiable. And it proves a consumer needs nothing from this repository to
*read* the corpus: the vector files are plain JSON, and the checker is only ever
needed to regenerate a value.

Matching every vector says an implementation reproduces this canonicalisation. It
does not qualify, certify, approve or admit anything.
"""
import hashlib
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

from oaif.contract import ROOT, InvalidContract, canonical, load

CORPUS = ROOT / "conformance"
VECTORS = CORPUS / "vectors"
MANIFEST = CORPUS / "manifest.json"

# Code points whose escaping a second implementation is most likely to differ on.
# Go's encoding/json escapes all three of the HTML-significant characters by
# default; this canonicaliser does not, so the corpus pins the raw form.
HTML_SIGNIFICANT = ("<", ">", "&")

# The vocabularies this suite's own reader implements. A manifest row naming anything outside
# them pins bytes that verify while the corpus silently stops meaning what it says, so these are
# asserted against the decoded document rather than trusted from the row.
READERS = ("restricted-yaml", "strict-json")
OUTCOMES = ("ACCEPT", "REFUSE")
INPUT_MODES = ("inline_hex", "inline_text", "tracked_file")
VECTOR_DOCUMENT_KEYS = ("expected", "input", "normalization_rules", "outcome", "profile",
                        "reader", "title", "vector")
EXPECTED_KEYS = {"ACCEPT": ("canonical_hex", "canonical_text", "octets", "sha256"),
                 "REFUSE": ("refusal",)}


def _sha(blob):
    return hashlib.sha256(blob).hexdigest()


def _vector_files():
    return sorted(VECTORS.glob("*.json"))


def _read(path):
    return json.loads(path.read_bytes().decode("utf-8"))


def _regenerate(vector):
    """Rebuild the canonical bytes for an ACCEPT vector with the reference reader."""
    source = vector["input"]
    if source["mode"] == "inline_text":
        payload = source["text"].encode("utf-8")
    elif source["mode"] == "inline_hex":
        payload = bytes.fromhex(source["hex"])
    elif source["mode"] == "tracked_file":
        payload = None
    else:
        raise AssertionError(f"unknown input mode {source['mode']!r}")
    if payload is not None:
        with tempfile.TemporaryDirectory() as td:
            handle = pathlib.Path(td) / "document.json"
            handle.write_bytes(payload)
            return canonical(load(handle))
    return canonical(load(ROOT / source["path"]))


# --------------------------------------------------------------------------- #
# Re-derivation of the two conformance records that publish counts as prose.  #
# --------------------------------------------------------------------------- #
# ``conformance/statement-map.md`` is the conformance index: it publishes the figures the trace rests on
# and states the recipe for each one. ``conformance/statement-index.json`` is the same trace in
# machine-readable form, one entry per obligation row. Neither file is compiled, so before this block the
# only thing that reacted to a wrong figure was the freeze manifest's whole-tree byte fingerprint — which
# passes any number that is wrong as committed. The helpers below run the recipes the record states
# against the tree and refuse a disagreement, in the shape ``tests/test_spec_claims.py`` already applies to
# prose numbers. A new ``def test_`` is deliberately not added here: ``tests/test_traceability.py:184``
# requires every test function to be cited by an obligation row in ``specification/requirements.md``, which
# is a normative edit, so the checks join the manifest-consistency gate they belong beside.
STATEMENT_MAP = CORPUS / "statement-map.md"
STATEMENT_INDEX = CORPUS / "statement-index.json"
INDEX_FORMAT = "oaif.conformance.statement-index/1"
METHOD_DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test_\w+)", re.M)
OBLIGATION_ROW = re.compile(r"^\|\s*(OAIF2-\d{3})\s*\|", re.M)
CITED_TOKEN = re.compile(r"test_[A-Za-z0-9_]+")
VECTOR_TOKEN = re.compile(r"OAIF-CAN-[0-9]{3}")
REGISTER_CLAUSE_ID = re.compile(r"^- (OAIF2-\d{3}) [—-] ", re.M)
REGISTER_HEADING = "## 7. Normative obligation register"
# Each probe is the wording the record actually carries; a value is read out of the prose, never assumed.
MAP_PROBES = {
    "statements": r"\*\*([\d,]+)\*\* `OAIF2-NNN`",
    "test_method_definitions": r"\*\*([\d,]+)\*\* methods",
    "test_modules": r"the ([\d,]+) `tests/test_\*\.py` modules",
    "tck_activities": r"\*\*([\d,]+)\*\* `TCK-\*` cases",
    "tck_fixtures": r"cases over ([\d,]+) fixture files",
    "canonicalisation_vectors": r"\*\*([\d,]+)\*\* `OAIF-CAN-NNN`",
    "unique_cited_names": r"([0-9,]+) unique names",
    "citation_instances": r"over ([0-9,]+) citation instances",
    "names_serving_more_than_one_row": r"([0-9,]+) names serve more than one statement",
}
# Deliberately not probed: the 14 section-12 verification areas. The record states they are
# SECONDARY_ONLY and traceable to nothing in-tree, so no re-derivation can bound that figure, and a test
# that compared a written 14 against a written 14 would be a tautology rather than a gate. What is checked
# instead, below, is that both files still say the figure is not derivable.
NON_DERIVABLE_ROW = r"§12 verification areas \| the owner's directive \| [\d,]+ \| nothing in-tree"


def _number(text):
    return int(text.replace(",", ""))


def _map_probes(text):
    """The figures the record publishes, read out of its own prose."""
    found = {}
    for key, pattern in MAP_PROBES.items():
        match = re.search(pattern, text)
        if match:
            found[key] = _number(match.group(1))
    missing = sorted(set(MAP_PROBES) - set(found))
    if missing:
        raise AssertionError("conformance/statement-map.md no longer states the figure this gate reads for "
                             + ", ".join(missing) + "; point the probe at the new wording or keep the figure")
    return found


def _suite_census():
    """(definition instances, unique names, module count) under the recipe the record states."""
    modules = sorted((ROOT / "tests").glob("test_*.py"))
    names = set()
    instances = 0
    for path in modules:
        found = METHOD_DEF.findall(path.read_text(encoding="utf-8"))
        instances += len(found)
        names.update(found)
    return instances, names, len(modules)


def _derive_index():
    """Rebuild the statement index from the tracked bytes it claims to be projected from."""
    rows, order = {}, []
    for line in (ROOT / "specification" / "requirements.md").read_text(encoding="utf-8").splitlines():
        match = OBLIGATION_ROW.match(line)
        if not match:
            continue
        oid = match.group(1)
        if oid in rows:
            raise AssertionError(f"{oid} appears in more than one obligation row")
        rows[oid] = (CITED_TOKEN.findall(line), line)
        order.append(oid)
    core = (ROOT / "specification" / "core.md").read_text(encoding="utf-8")
    if REGISTER_HEADING not in core:
        raise AssertionError(f"specification/core.md no longer declares {REGISTER_HEADING!r}")
    body = core.split(REGISTER_HEADING, 1)[1]
    following = re.search(r"^## ", body, re.M)
    clauses = REGISTER_CLAUSE_ID.findall(body[:following.start()] if following else body)
    _instances, defined, modules = _suite_census()
    entries, fan = [], {}
    for oid in order:
        tokens, line = rows[oid]
        methods = sorted(set(tokens) & defined)
        for name in methods:
            fan[name] = fan.get(name, 0) + 1
        entries.append({"id": oid, "methods": methods, "token_instances": len(tokens),
                        "kit_methods": [m for m in methods if m.startswith("test_tck_")],
                        "vectors": sorted(set(VECTOR_TOKEN.findall(line)))})
    kit_rows = [e for e in entries if e["kit_methods"]]
    uncited = sorted(defined - set(fan))
    vectors = _read(MANIFEST)["vectors"]
    kit = _read(ROOT / "tck" / "kit.json")
    fixtures = [p for p in (ROOT / "tck" / "fixtures").rglob("*") if p.is_file()]
    counts = {}
    for hits in fan.values():
        counts[hits] = counts.get(hits, 0) + 1
    aggregates = {
        "statements": len(entries), "register_clauses": len(set(clauses)),
        "test_method_definitions": _instances, "unique_test_method_names": len(defined),
        "test_modules": modules, "tck_activities": len(kit["activities"]),
        "tck_fixtures": len(fixtures), "canonicalisation_vectors": len(vectors),
        "citation_instances": sum(e["token_instances"] for e in entries),
        "unique_cited_names": len(fan),
        "names_serving_more_than_one_row": sum(c for k, c in counts.items() if k > 1),
        "multiplicity_distribution": {str(k): c for k, c in sorted(counts.items()) if k > 1},
        "rows_citing_a_kit_suite_method": len(kit_rows),
        "kit_row_identifiers": [e["id"] for e in kit_rows],
        "distinct_kit_suite_method_names": len({m for e in kit_rows for m in e["kit_methods"]}),
        "rows_citing_a_vector": sum(1 for e in entries if e["vectors"]),
    }
    return entries, aggregates, uncited


def _index_rows(document):
    return {row["id"]: row for row in document["rows"]}


class ConformanceVectors(unittest.TestCase):
    def test_conformance_corpus_ships_only_plain_json_documents(self):
        """No Python-only encoding, no binary blob: any language can read these files.

        The same method also pins the *form* of each file, because that is the half of "the corpus
        can be reproduced" that is actually reproducible. Nothing in this repository writes the
        vectors: conformance/README.md says so, and an assertion that the shipped bytes are already
        the canonical form of their own parsed content is what turns that sentence into something a
        consumer can rely on. A formatting-only edit is then safe, and a document that drifted away
        from the representation the corpus specifies fails here rather than in a reader's parser.
        """
        files = _vector_files() + [MANIFEST]
        self.assertGreaterEqual(len(_vector_files()), 20,
                                "the corpus is too small to exercise the stated rules")
        for path in files:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                self.assertNotIn(b"\r\n", raw, "corpus files carry LF endings")
                document = json.loads(raw.decode("utf-8"))
                self.assertIsInstance(document, dict)
                regenerated = canonical(document) + b"\n"
                if regenerated != raw:
                    # Not assertEqual: these documents run to kilobytes and a full byte diff would
                    # bury the finding. The sizes say whether the form or the content moved.
                    self.fail(f"{path.name} is not its own canonical form plus one LF: {len(raw)} "
                              f"bytes shipped, {len(regenerated)} from canonical(parsed)")
                for key in ("vector", "profile", "outcome", "input", "expected"):
                    if path != MANIFEST:
                        self.assertIn(key, document)
                if path != MANIFEST:
                    self.assertIn(document["outcome"], ("ACCEPT", "REFUSE"))
                    if document["outcome"] == "ACCEPT":
                        for field in ("canonical_hex", "sha256"):
                            value = document["expected"][field]
                            self.assertRegex(value, r"^[0-9a-f]+$")
                        self.assertEqual(len(document["expected"]["sha256"]), 64)
                        self.assertEqual(bytes.fromhex(document["expected"]["canonical_hex"]).decode("utf-8"),
                                         document["expected"]["canonical_text"],
                                         "hex and text forms of the expected bytes disagree")
        for path in CORPUS.rglob("*.py"):
            self.fail(f"the corpus must not ship Python: {path}")

    def test_every_accept_vector_regenerates_to_its_pinned_digest(self):
        """The shipped expected bytes are what this implementation actually produces."""
        checked = 0
        for path in _vector_files():
            vector = _read(path)
            if vector["outcome"] != "ACCEPT":
                continue
            checked += 1
            with self.subTest(vector=vector["vector"]):
                blob = _regenerate(vector)
                expected = vector["expected"]
                self.assertEqual(blob.hex(), expected["canonical_hex"])
                self.assertEqual(_sha(blob), expected["sha256"])
                self.assertEqual(len(blob), expected["octets"])
                self.assertNotEqual(blob[-1:], b"\n",
                                    "the digest input must carry no trailing newline")
                self.assertEqual(canonical(json.loads(blob.decode("utf-8"))), blob,
                                 "canonicalising the canonical bytes must be idempotent")
        self.assertEqual(checked, sum(1 for p in _vector_files()
                                      if _read(p)["outcome"] == "ACCEPT"))

    def test_every_refuse_vector_still_refuses(self):
        """A vector that records a refusal must keep refusing, not silently start passing."""
        for path in _vector_files():
            vector = _read(path)
            if vector["outcome"] != "REFUSE":
                continue
            with self.subTest(vector=vector["vector"]):
                with self.assertRaises(InvalidContract) as caught:
                    _regenerate(vector)
                self.assertIn(vector["expected"]["refusal"]["message_contains"],
                              str(caught.exception),
                              "the refusal fired, but not the guard this vector records")

    def test_corpus_manifest_digests_are_self_consistent(self):
        """The manifest names every shipped vector, and each row describes the document it pins.

        Digest and octet equality alone cannot see a row whose `outcome`, `reader` or `path`
        describes a different document than the bytes it hashes, and `_regenerate` branches on
        the input mode rather than on `reader`, so a wrong parser label stays invisible until a
        second implementation reads the corpus. Every metadata field is therefore compared
        against the decoded vector, and the identifiers are required to be unique.
        """
        manifest = _read(MANIFEST)
        entries = manifest["vectors"]
        self.assertEqual({e["vector"] for e in entries},
                         {p.stem for p in _vector_files()},
                         "the manifest and the vectors on disk are not the same set")
        self.assertEqual(len(entries), len({e["vector"] for e in entries}),
                         "a vector identifier is declared by more than one manifest row")
        self.assertEqual(len(entries), len({e["path"] for e in entries}),
                         "a vector path is declared by more than one manifest row")
        for entry in entries:
            with self.subTest(vector=entry["vector"]):
                self.assertIn(entry["outcome"], OUTCOMES,
                              "a manifest row declares an outcome outside the corpus vocabulary")
                self.assertIn(entry["reader"], READERS,
                              "a manifest row declares a reader this suite does not implement")
                self.assertEqual(entry["path"], f"vectors/{entry['vector']}.json",
                                 "a manifest row locates its vector outside the corpus layout")
                raw = (CORPUS / entry["path"]).read_bytes()
                self.assertEqual(_sha(raw), entry["sha256"])
                self.assertEqual(len(raw), entry["octets"])
                document = json.loads(raw.decode("utf-8"))
                self.assertEqual(tuple(sorted(document)), VECTOR_DOCUMENT_KEYS,
                                 "a shipped vector document is not the shape the corpus declares")
                self.assertEqual(document["vector"], entry["vector"],
                                 "a manifest row hashes a document identifying itself differently")
                self.assertEqual(document["outcome"], entry["outcome"],
                                 "a manifest row reports an outcome its document does not carry")
                self.assertEqual(document["reader"], entry["reader"],
                                 "a manifest row reports a reader its document does not name")
                self.assertEqual(document["profile"], manifest["profile"],
                                 "a vector declares a profile the corpus manifest does not")
                self.assertEqual(document["normalization_rules"], manifest["normalization_rules"],
                                 "a vector was generated under rules other than the corpus declares")
                self.assertIn(document["input"]["mode"], INPUT_MODES,
                              "a vector names an input mode the reference reader cannot replay")
                self.assertEqual(tuple(sorted(document["expected"])),
                                 EXPECTED_KEYS[entry["outcome"]],
                                 "a vector's expected block does not match its own outcome")
        self.assertEqual(manifest["counts"]["total"], len(entries))
        self.assertEqual(manifest["counts"]["accept"],
                         sum(1 for e in entries if e["outcome"] == "ACCEPT"))
        self.assertEqual(manifest["counts"]["refuse"],
                         sum(1 for e in entries if e["outcome"] == "REFUSE"))
        self.assertEqual(manifest["counts"]["refuse"] + manifest["counts"]["accept"],
                         manifest["counts"]["total"])
        self.assertEqual(MANIFEST.read_bytes(), canonical(manifest) + b"\n",
                         "the manifest is not its own canonical bytes plus one final LF")
        # The two record files beside the corpus publish the same class of claim — a count a reader carries
        # forward. The census above proves the manifest still describes its vectors; this proves the index
        # still describes the trace, and that the prose record still matches the tree it indexes. Every
        # value is re-derived from specification/, tests/, tck/ and the manifest, never read back from the
        # document it is meant to check.
        self.assertTrue(STATEMENT_INDEX.is_file(), "the machine-readable statement index is absent")
        index = _read(STATEMENT_INDEX)
        self.assertEqual(index["format"], INDEX_FORMAT,
                         "the statement index names a format this gate does not read")
        self.assertEqual(STATEMENT_INDEX.read_bytes(), canonical(index) + b"\n",
                         "the statement index is not its own canonical bytes plus one final LF, so it is "
                         "not digest-identifiable the way every other document in this corpus is")
        self.assertEqual(index["status"], manifest["status"],
                         "the statement index and the corpus manifest no longer declare the same status")
        derived, aggregates, uncited = _derive_index()
        self.assertEqual(uncited, [],
                         "defined test functions no obligation row cites: the index would publish a trace "
                         "narrower than the suite the record counts")
        published_rows = _index_rows(index)
        self.assertEqual(sorted(published_rows), sorted(r["id"] for r in derived),
                         "the statement index and specification/requirements.md are not the same rows")
        for row in derived:
            with self.subTest(statement=row["id"]):
                self.assertEqual(published_rows[row["id"]], row,
                                 f"{row['id']} is indexed differently than its obligation row reads")
        restated = {k: v for k, v in index["aggregates"].items() if k in aggregates}
        self.assertEqual(restated, aggregates,
                         "the statement index restates an aggregate the tree no longer produces")
        self.assertEqual(set(index["aggregates"]) - set(aggregates),
                         {"verification_areas", "verification_areas_provenance"},
                         "the index carries an aggregate this gate neither derives nor names, so a wrong "
                         "figure in it would pass unobserved")
        text = STATEMENT_MAP.read_text(encoding="utf-8")
        for key, value in _map_probes(text).items():
            with self.subTest(figure=key):
                self.assertEqual(aggregates[key], value,
                                 f"conformance/statement-map.md publishes {key} as {value} while the tree "
                                 f"now yields {aggregates[key]}; move the figure with the census in the "
                                 "same change, or the record asserts a number it cannot reproduce")
        areas = re.search(NON_DERIVABLE_ROW, text)
        self.assertTrue(areas,
                        "the record no longer states that the section-12 area count traces to nothing "
                        "in-tree, so the one figure this gate cannot re-derive would read as measured")
        self.assertTrue(index["aggregates"]["verification_areas_provenance"].startswith("SECONDARY_ONLY"),
                        "the index restates the area count without the provenance that says it is not a "
                        "measurement of this tree")
        # Positive control: the prose reader is shown to see a figure that disagrees with the register, so
        # the comparison above cannot be satisfied by a probe that silently matches nothing.
        shown = f"**{aggregates['statements']}** `OAIF2-NNN`"
        self.assertIn(shown, text, "the reader no longer recognises the statement figure it bounds")
        perturbed = _map_probes(text.replace(shown, f"**{aggregates['statements'] + 1}** `OAIF2-NNN`", 1))
        self.assertEqual(perturbed["statements"], aggregates["statements"] + 1,
                         "a statement count one higher than the register is invisible to the probe, so the "
                         "figure check above is vacuous")

    def test_tracked_vector_inputs_match_their_pinned_source_digests(self):
        """Vectors that cite a file in this repository must still describe that file."""
        for path in _vector_files():
            vector = _read(path)
            source = vector["input"]
            if source["mode"] != "tracked_file":
                continue
            with self.subTest(vector=vector["vector"]):
                target = ROOT / source["path"]
                self.assertTrue(target.exists(), f"{source['path']} is no longer in the tree")
                raw = target.read_bytes()
                self.assertEqual(_sha(raw), source["source_sha256"],
                                 "the referenced file moved without regenerating this vector")
                self.assertEqual(len(raw), source["source_octets"])

    def test_escape_vectors_pin_the_declared_escaping_stance(self):
        """The corpus records, byte for byte, what this profile does NOT escape."""
        by_id = {p.stem: _read(p) for p in _vector_files()}
        for char in HTML_SIGNIFICANT:
            vector = next(v for k, v in by_id.items()
                          if k in ("OAIF-CAN-005", "OAIF-CAN-006", "OAIF-CAN-007")
                          and char in v["expected"]["canonical_text"])
            with self.subTest(char=char):
                self.assertIn(char, vector["expected"]["canonical_text"],
                              "an HTML-significant character was escaped; the corpus no longer pins the stance")
                self.assertNotIn(("\\u00%s" % format(ord(char), "x")).lower(),
                                 vector["expected"]["canonical_text"].lower())
        for name, code in (("OAIF-CAN-008", 0x7F), ("OAIF-CAN-009", 0x2028), ("OAIF-CAN-009", 0x2029)):
            with self.subTest(vector=name):
                self.assertIn(chr(code), by_id[name]["expected"]["canonical_text"],
                              "a code point the profile leaves raw was escaped in the corpus")
        for name in ("OAIF-CAN-004", "OAIF-CAN-013"):
            with self.subTest(vector=name):
                self.assertNotIn("\\u", by_id[name]["expected"]["canonical_text"],
                                 "non-ASCII text was escaped to u-forms; this profile emits raw UTF-8")

    def test_corpus_is_consumable_without_importing_the_checker(self):
        """A reader of the corpus needs no part of this repository's package.

        A separate interpreter is started with the ``oaif`` package blocked, then it
        reads and verifies the whole corpus using nothing but a JSON reader and a
        SHA-256 implementation. That is the supplier's actual position: they score
        their own implementation against these bytes without adopting this tree.
        """
        reader = """
import hashlib, json, pathlib, sys

class Blocker:
    def find_module(self, name, path=None):
        return self if name.split(".")[0] == "oaif" else None
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] == "oaif":
            raise ImportError("the conformance corpus must not need the checker at read time")
        return None
    def load_module(self, name):
        raise ImportError(name)

sys.meta_path.insert(0, Blocker())
root = pathlib.Path(sys.argv[1])
manifest = json.loads((root / "conformance" / "manifest.json").read_bytes().decode("utf-8"))
# No bare ``assert`` may carry a check here. This reader runs in its own interpreter, so a
# ``python -O`` or PYTHONOPTIMIZE in the environment would compile its assertions away and the
# parent would still see exit 0 and the expected count: a green corpus gate that verified nothing.
if sys.flags.optimize:
    raise SystemExit("the corpus reader must run unoptimized or its checks are not compiled in")
checked = 0
for entry in manifest["vectors"]:
    raw = (root / "conformance" / entry["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != entry["sha256"]:
        raise SystemExit("digest drift in " + entry["vector"])
    vector = json.loads(raw.decode("utf-8"))
    if vector["outcome"] == "ACCEPT":
        blob = vector["expected"]["canonical_hex"]
        if bytes.fromhex(blob).decode("utf-8") != vector["expected"]["canonical_text"]:
            raise SystemExit("canonical hex does not decode to the text in " + vector["vector"])
        if hashlib.sha256(bytes.fromhex(blob)).hexdigest() != vector["expected"]["sha256"]:
            raise SystemExit("canonical byte digest mismatch in " + vector["vector"])
    checked += 1
if checked != manifest["counts"]["total"]:
    raise SystemExit("the manifest counts " + str(manifest["counts"]["total"])
                     + " vectors but " + str(checked) + " were read")
try:
    import oaif
    raise SystemExit("oaif was importable inside the blocked reader")
except ImportError:
    pass
print(checked)
"""
        result = subprocess.run([sys.executable, "-c", reader, str(ROOT)],
                                capture_output=True, text=True, cwd=ROOT, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(_read(MANIFEST)["counts"]["total"]))


class VectorStatementMap(unittest.TestCase):
    """Each canonicalisation vector names the normative statements it exercises.

    The corpus shipped 35 vectors and the specification shipped 106 statements that never mentioned
    them: ``grep -rn OAIF-CAN specification/requirements.md`` measured 0, and
    ``conformance/statement-index.json`` published ``rows_citing_a_vector: 0``, so an external lab
    could not select vectors for the statements it must evidence. ``conformance/vector-statement-map.json``
    states the relation from the rule set each vector file already carries. These legs recompute it from
    the vector bytes, refuse a citation to a statement the specification does not define, and refuse a
    README figure the map does not derive. Naming a statement is coverage of the text, not evidence that
    an implementation was tested against it.
    """

    MAP = CORPUS / "vector-statement-map.json"
    MAP_FORMAT = "oaif.conformance.vector-statement-map/1"
    STATEMENT_ROW = re.compile(r"^\|\s*(OAIF2-\d{3})\s*\|", re.M)

    def statement_rows(self):
        text = (ROOT / "specification" / "requirements.md").read_text(encoding="utf-8")
        return {m.group(1): line for line in text.splitlines()
                for m in [self.STATEMENT_ROW.match(line)] if m}

    def derived_map(self, recorded):
        """Recompute every entry from the manifest, the vector files and the rule table."""
        vectors = []
        for entry in _read(MANIFEST)["vectors"]:
            vector = _read(CORPUS / entry["path"])
            statements = sorted({c["statement"] for rule in vector["normalization_rules"]
                                 for c in recorded["rule_statements"][rule]})
            vectors.append({"vector": vector["vector"], "outcome": vector["outcome"],
                            "profile": vector["profile"],
                            "normalization_rules": vector["normalization_rules"],
                            "statements": statements})
        return vectors

    def test_map_covers_the_manifest_and_the_vectors_exactly(self):
        recorded = _read(self.MAP)
        self.assertEqual(recorded["format"], self.MAP_FORMAT)
        self.assertEqual([v["vector"] for v in recorded["vectors"]],
                         [e["vector"] for e in _read(MANIFEST)["vectors"]],
                         "the map and the manifest list different vectors in different order")
        self.assertEqual(recorded["vectors"], self.derived_map(recorded),
                         "the committed map disagrees with the rule set its vectors state")
        self.assertTrue(all(v["statements"] for v in recorded["vectors"]),
                        "a vector names no statement, so the map does not close the trace it exists for")

    def test_vector_map_refuses_a_statement_the_specification_does_not_define(self):
        rows = self.statement_rows()
        cited = {c["statement"] for entry in _read(self.MAP)["rule_statements"].values() for c in entry}
        cited |= {s for v in _read(self.MAP)["vectors"] for s in v["statements"]}
        self.assertEqual(sorted(cited - set(rows)), [],
                         "the map cites an OAIF2 identifier with no row behind it")
        self.assertGreaterEqual(len(rows), 100, "the requirement census is not reading the register")

    def test_every_rule_citation_quotes_text_the_statement_actually_carries(self):
        rows = self.statement_rows()
        for rule, entries in _read(self.MAP)["rule_statements"].items():
            self.assertTrue(entries, f"rule {rule} is exercised by no statement")
            for entry in entries:
                self.assertIn(entry["basis"], rows[entry["statement"]],
                              f"{entry['statement']} does not carry the basis the map quotes for {rule}, "
                              "so the rule was pointed at a row rather than at the text that states it")

    def test_readme_completeness_line_states_the_measured_coverage(self):
        recorded = _read(self.MAP)
        counts = recorded["counts"]
        self.assertEqual(counts["vectors"], _read(MANIFEST)["counts"]["total"])
        self.assertEqual(counts["statements_in_the_specification"], len(self.statement_rows()))
        self.assertEqual(counts["statements_named_by_at_least_one_vector"],
                         len({s for v in recorded["vectors"] for s in v["statements"]}))
        self.assertEqual(counts["statements_with_no_vector"],
                         counts["statements_in_the_specification"]
                         - counts["statements_named_by_at_least_one_vector"])
        prose = (CORPUS / "README.md").read_text(encoding="utf-8")
        claim = (f"{counts['vectors']} vectors exercise the {counts['normalization_rules']} stated "
                 f"rules, and {counts['statements_named_by_at_least_one_vector']} of the "
                 f"{counts['statements_in_the_specification']} statements")
        self.assertIn(claim, prose,
                      "the corpus README still states its completeness as an unmeasured sentence; "
                      f"the derived figures are {json.dumps(counts, sort_keys=True)}")

    def test_the_map_legs_fire_on_a_planted_drift(self):
        """Anti-vacuity: a repointed rule and a dropped vector both change what the legs compare."""
        recorded = _read(self.MAP)
        moved = json.loads(json.dumps(recorded))
        moved["rule_statements"]["sha256-lowercase-hex"] = [
            {"statement": "OAIF2-001", "basis": "One implementation-independent contract model"}]
        self.assertNotEqual(self.derived_map(moved), recorded["vectors"],
                            "deriving statements from the rule table reproduces the committed map even "
                            "after the table is repointed at an unrelated statement")
        dropped = [v for v in recorded["vectors"] if v["vector"] != "OAIF-CAN-001"]
        self.assertNotEqual([v["vector"] for v in dropped],
                            [e["vector"] for e in _read(MANIFEST)["vectors"]],
                            "the coverage census cannot notice a vector the map stopped naming")


if __name__ == "__main__":
    unittest.main()
