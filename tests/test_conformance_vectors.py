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


if __name__ == "__main__":
    unittest.main()
