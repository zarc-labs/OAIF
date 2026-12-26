"""The committed schema set is one body of documents, resolved offline from this checkout.

Three things are pinned here and nowhere else in the suite. First, a schema that references a sibling
is answered from the files of this tree, so validation cannot depend on a network reaching the
published identity, and a sibling the checkout lacks is refused as the incomplete read it is instead
of leaving the document validated against nothing. Second, the referenced body is the *authority*
for the referring schema's verdict: rewrite the sibling and the referring verdict moves with it.
That is the regression the dedup closed, since a restated copy could, and did, decide differently
from the schema the checker applies to the same bytes. Third, the lifecycle of the cache that holds
those bodies: a root is keyed on, reused while unchanged, revisited with its own bytes after a
revision is invalidated, and released once a process stops reading it (OAIF-QA-031).

Every check is offline and reads the committed files; nothing here retrieves a schema or runs a peer.
"""
import copy
import json
import socket
import tempfile
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator
from referencing.exceptions import Unretrievable

from oaif import contract, vocabulary
from oaif.artifacts import REVIEW_PAYLOAD_FORMAT, REVIEW_VALUE_FORMAT
from oaif.contract import (InvalidContract, ROOT, read_local_schema, schema_registry, structural)

SCHEMA_DIR = ROOT / "schemas"
SCHEMA_FILES = sorted(path.name for path in SCHEMA_DIR.glob("*.schema.json"))
REVIEW_VALUE_SCHEMA = "value.schema.json"
REVIEW_PAYLOAD_SCHEMA = "review-payload.schema.json"
# The bodies the dedup folded into the $defs of the file that owns them, per that file. A file not
# listed here owns none of these names, which the occurrence test below asserts rather than assumes.
OWNED_BODIES = {"baseline.schema.json": ("count",),
                "binding-catalog.schema.json": ("text",),
                "binding.schema.json": ("text", "id", "version")}
# One measured count in schemas/baseline.schema.json, and the string bound every free-text field of
# a review record takes. Restated verbatim so the occurrence census below compares constraints and not
# a pointer it would have to resolve through the very mechanism it is testing.
BODY_CONSTRAINTS = {"count": {"type": "integer", "minimum": 0, "maximum": 9007199254740991},
                    "text": {"type": "string", "minLength": 1, "maxLength": 4096},
                    "id": {"type": "string", "minLength": 1, "maxLength": 240,
                           "pattern": "^[a-z][a-z0-9_]*(\\.[a-z][a-z0-9_]*){2,}(?![\\s\\S])"},
                    "version": {"type": "string", "minLength": 1, "maxLength": 32,
                                "pattern": "^(0|[1-9][0-9]{0,8})\\.(0|[1-9][0-9]{0,8})"
                                           "\\.(0|[1-9][0-9]{0,8})(?![\\s\\S])"}}
VALUE = {"format": REVIEW_VALUE_FORMAT, "type": "Reading", "value": "0"}
PIN = {"id": "com.example.observation", "version": "1.0.0", "sha256": "a" * 64}
ENVELOPE = {"format": REVIEW_PAYLOAD_FORMAT, "contract": copy.deepcopy(PIN),
            "document": copy.deepcopy(VALUE)}


class SocketGuard:
    """Record and refuse every outbound connection, so a retrieval cannot pass unseen.

    A guard that only counts would read as silence if the code never reached a socket at all, so every
    use pairs it with a call that does reach one and asserts the count that call produces.
    """

    def __enter__(self):
        self.attempts = []
        self._connect, self._create = socket.socket.connect, socket.create_connection
        guard = self

        def refuse(address, *args, **kwargs):
            guard.attempts.append(address)
            raise OSError("offline test refused a connection")

        def refuse_connect(sock, address, *args, **kwargs):
            refuse(address)

        socket.socket.connect = refuse_connect
        socket.create_connection = refuse
        return self

    def __exit__(self, *exc_info):
        socket.socket.connect, socket.create_connection = self._connect, self._create
        return False


def constraints(node):
    """A subschema with its prose removed, so two files may explain one rule in different words."""
    if isinstance(node, dict):
        return {key: constraints(value) for key, value in sorted(node.items()) if key != "description"}
    if isinstance(node, list):
        return [constraints(value) for value in node]
    return node


def references(node, found=None):
    """Every $ref string a document carries, at any depth."""
    found = [] if found is None else found
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                found.append(value)
            else:
                references(value, found)
    elif isinstance(node, list):
        for value in node:
            references(value, found)
    return found


def pointer(node, token):
    """Resolve one JSON Pointer inside a document, or return None for a target that is not there."""
    if not token.startswith("#/"):
        return None
    for segment in token[2:].split("/"):
        segment = segment.replace("~1", "/").replace("~0", "~")
        if isinstance(node, dict) and segment in node:
            node = node[segment]
        elif isinstance(node, list) and segment.isdigit() and int(segment) < len(node):
            node = node[int(segment)]
        else:
            return None
    return node


def write_text(path: Path, text: str) -> None:
    """Write LF-only bytes: the repository normalizes to eol=lf, and a CR would move every digest."""
    assert text.count("\r") == 0, f"{path.name} would be written with a carriage return"
    path.write_text(text, encoding="utf-8", newline="\n")


class SchemaResolution(unittest.TestCase):
    def setUp(self):
        self.assertGreater(len(SCHEMA_FILES), 1, "the committed schema set was not found to test")

    def checkout(self, rewrite=None, drop=()):
        """A full data tree whose schemas are this one's, optionally rewritten or lacking a file.

        The checker refuses to run without the directories it reads, so the copy carries them; only
        schemas/ content is what these tests decide about. ROOT is restored on cleanup, and the
        registry is keyed on the root, so a patched tree resolves its own bytes.
        """
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name)
        for name in contract.DATA_DIRS:
            (root / name).mkdir(parents=True, exist_ok=True)
        for path in sorted(SCHEMA_DIR.glob("*.json")):
            if path.name in drop:
                continue
            text = path.read_text(encoding="utf-8")
            if rewrite and path.name in rewrite:
                text = json.dumps(rewrite[path.name](json.loads(text)), indent=2) + "\n"
            write_text(root / "schemas" / path.name, text)
        previous = contract.ROOT
        contract.ROOT = root
        self.addCleanup(setattr, contract, "ROOT", previous)
        return root

    def test_sr_committed_schemas_are_valid_draft_2020_12_documents(self):
        for name in SCHEMA_FILES:
            with self.subTest(schema=name):
                document = read_local_schema(name)
                Draft202012Validator.check_schema(document)
                self.assertEqual(document["$schema"], "https://json-schema.org/draft/2020-12/schema")
                self.assertTrue(document["$id"].endswith("/" + name),
                                f"{name} declares an $id that does not address itself")

    def test_sr_references_stay_inside_the_committed_set(self):
        """Every reference is an internal pointer or a bare sibling name; none is a location to fetch."""
        total, outside = 0, []
        for name in SCHEMA_FILES:
            for ref in references(read_local_schema(name)):
                total += 1
                if ref.startswith("#"):
                    continue
                if "/" in ref or "\\" in ref or ":" in ref or not ref.endswith(contract.SCHEMA_SUFFIX):
                    outside.append((name, ref))
        self.assertEqual(outside, [], f"a schema references outside the committed set: {outside}")
        # Positive control for the walker: the internal pointers this census depends on are numerous,
        # so a traversal that found nothing would show up here instead of passing silently.
        self.assertGreater(total, 100, f"only {total} references were found across {SCHEMA_FILES}")

    def test_sr_every_internal_pointer_resolves_in_its_own_file(self):
        checked = 0
        for name in SCHEMA_FILES:
            document = read_local_schema(name)
            for ref in references(document):
                if not ref.startswith("#/"):
                    continue
                with self.subTest(schema=name, ref=ref):
                    self.assertIsNotNone(pointer(document, ref),
                                         f"{name} points at {ref}, which its own document does not hold")
                    checked += 1
        self.assertGreater(checked, 100, f"only {checked} internal pointers were checked")

    def test_sr_deduped_bodies_are_declared_once_in_the_file_that_owns_them(self):
        duplicated = {"$defs": {"text": copy.deepcopy(BODY_CONSTRAINTS["text"])},
                      "properties": {"a": {"$ref": "#/$defs/text"},
                                     "b": copy.deepcopy(BODY_CONSTRAINTS["text"])}}
        self.assertEqual(self.occurrences(duplicated, "text"), 2,
                         "the occurrence census cannot see a restated body, so it proves nothing")
        for name, bodies in OWNED_BODIES.items():
            declared = read_local_schema(name).get("$defs", {})
            self.assertFalse(set(bodies) - set(declared),
                             f"{name} no longer owns one of {bodies}: {sorted(declared)}")
            document = read_local_schema(name)
            refs = references(document)
            for body in sorted(declared):
                with self.subTest(schema=name, definition=body):
                    self.assertGreaterEqual(refs.count("#/$defs/" + body), 1,
                                           f"{name} declares $defs/{body} and references it nowhere")
            for body in bodies:
                with self.subTest(schema=name, body=body):
                    self.assertEqual(constraints(declared[body]), constraints(BODY_CONSTRAINTS[body]),
                                     f"{name} $defs/{body} is not the body the dedup preserved")
                    self.assertEqual(self.occurrences(document, body), 1,
                                     f"{name} restates the {body} body instead of referencing it")

    @staticmethod
    def occurrences(document, body):
        """How many subschemas of a document carry the whole body as their own literal constraints."""
        target = constraints(BODY_CONSTRAINTS[body])
        found = []

        def walk(node):
            if isinstance(node, dict):
                if constraints(node) == target:
                    found.append(node)
                for value in node.values():
                    walk(value)
            elif isinstance(node, list):
                for value in node:
                    walk(value)

        walk(document)
        return len(found)

    def test_sr_registry_holds_every_committed_schema_under_its_own_identity(self):
        registry = schema_registry()
        self.assertEqual(len(registry), len(SCHEMA_FILES),
                         "the registry does not hold one resource per committed schema file")
        for name in SCHEMA_FILES:
            identity = read_local_schema(name)["$id"]
            with self.subTest(schema=name):
                retrieved = registry.get_or_retrieve(identity).value
                self.assertEqual(retrieved.contents, read_local_schema(name))
        # Positive control: the registry is a census of this checkout, not a wildcard that answers any
        # name, so an identity no committed file declares is refused rather than resolved.
        with self.assertRaises(Unretrievable) as caught:
            registry.get_or_retrieve("https://zarc-labs.github.io/OAIF/schemas/4/absent.schema.json")
        self.assertIsInstance(caught.exception.__cause__, InvalidContract)

    def test_sr_structural_resolves_a_sibling_without_touching_a_socket(self):
        with SocketGuard() as guard:
            structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)
            self.assertEqual(guard.attempts, [],
                             "validating a review payload opened a connection")
            # Positive control, same guard: a validator built without this registry does reach for
            # the published identity, which is what the registry above prevents. It is expected to
            # fail here, and only the recorded attempt matters.
            schema = read_local_schema(REVIEW_PAYLOAD_SCHEMA)
            try:
                Draft202012Validator(schema).is_valid(copy.deepcopy(ENVELOPE))
            except Exception:
                pass
            self.assertEqual(len(guard.attempts), 1,
                             f"the unguarded validator made no connection attempt ({guard.attempts}), "
                             "so the guarded result above would prove nothing")

    def test_sr_a_reference_outside_the_committed_set_is_refused_not_fetched(self):
        def foreign(document):
            document["properties"]["document"] = {"$ref": "https://example.com/value.schema.json"}
            return document

        root = self.checkout(rewrite={REVIEW_PAYLOAD_SCHEMA: foreign})
        self.assertTrue((root / "schemas" / REVIEW_VALUE_SCHEMA).is_file())
        with SocketGuard() as guard:
            with self.assertRaises(InvalidContract) as caught:
                structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)
            self.assertEqual(guard.attempts, [], "an out-of-set reference was retrieved anyway")
        self.assertIn("https://example.com/value.schema.json", str(caught.exception))
        self.assertIn("retrieves nothing", str(caught.exception))

    def test_sr_a_missing_sibling_is_refused_and_names_the_file(self):
        root = self.checkout(drop=(REVIEW_VALUE_SCHEMA,))
        self.assertFalse((root / "schemas" / REVIEW_VALUE_SCHEMA).is_file())
        self.assertTrue((root / "schemas" / REVIEW_PAYLOAD_SCHEMA).is_file())
        with SocketGuard() as guard:
            with self.assertRaises(InvalidContract) as caught:
                structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)
            self.assertEqual(guard.attempts, [],
                             "an absent sibling was answered by retrieving it")
        message = str(caught.exception)
        self.assertIn(REVIEW_VALUE_SCHEMA, message, f"the refusal does not name the file: {message}")
        self.assertIn("absent from schemas/", message, f"the refusal does not say what is wrong: {message}")

    def test_sr_the_sibling_body_is_the_authority_for_a_review_document(self):
        """Rewrite the referenced schema and the referring verdict moves with it.

        Before the dedup the envelope carried its own copy of this body, so the two could, and did,
        disagree: the copy admitted a bare JSON number in document.value that the value schema
        forbids. A re-inlined body makes both directions of this test fail.
        """
        structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)
        numeric = copy.deepcopy(ENVELOPE)
        numeric["document"]["value"] = 5
        with self.assertRaises(InvalidContract):
            structural(numeric, REVIEW_PAYLOAD_SCHEMA)
        self.assertTrue(Draft202012Validator(read_local_schema(REVIEW_VALUE_SCHEMA)).is_valid(VALUE))

        def admit_any_value(document):
            document["properties"]["value"] = {}
            return document

        root = self.checkout(rewrite={REVIEW_VALUE_SCHEMA: admit_any_value})
        rewritten = json.loads((root / "schemas" / REVIEW_VALUE_SCHEMA).read_text(encoding="utf-8"))
        self.assertEqual(rewritten["properties"]["value"], {},
                         "the temp copy was not rewritten, so this verdict proves nothing")
        structural(numeric, REVIEW_PAYLOAD_SCHEMA)

        def demand_another_dialect(document):
            document["properties"]["format"]["const"] = "oaif.value/2.9.9"
            return document

        root = self.checkout(rewrite={REVIEW_VALUE_SCHEMA: demand_another_dialect})
        tightened = json.loads((root / "schemas" / REVIEW_VALUE_SCHEMA).read_text(encoding="utf-8"))
        self.assertEqual(tightened["properties"]["format"]["const"], "oaif.value/2.9.9",
                         "the temp copy was not rewritten, so this verdict proves nothing")
        with self.assertRaises(InvalidContract):
            structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)

    # ---- the registry cache lifecycle: OAIF-QA-031 -------------------------------------------
    # Three limbs are pinned below, one per property the acceptance clause names. A changed candidate
    # root resolves its own tree rather than an earlier tree's reading. A changed resource revision
    # under a root already read becomes the authority once that root's entry is dropped. An unchanged
    # read is deterministic, which here means literally the same object, not merely the same verdict.
    # Nothing below asserts that a shipped path is served stale schemas today: the one writer that
    # revises a reviewed resource in place is ``python -m oaif.vocabulary --write``, it regenerates
    # derived blocks inside the root it checks, and the invalidation call is the stated way for a
    # caller that ran it (or that otherwise changed the tree) to get a reading of the new bytes.

    def test_sr_an_unchanged_root_answers_with_one_registry_object(self):
        """Determinism: one root, one reading, and the call that ends that reading's authority."""
        contract.invalidate_schema_registry()
        first = schema_registry()
        self.assertIs(schema_registry(), first,
                      "an unchanged root was rebuilt rather than reused, so a validation run over it "
                      "is not deterministic in the object it validates against")
        self.assertEqual(list(contract._REGISTRIES), [str(contract.repo_root())],
                         "the single read above did not populate the cache it is documented to use")
        # Positive control, because object identity is the whole claim: a build from the same bytes is
        # a different object (the retriever closure is fresh each time, so even equality is False), and
        # without showing that the assertIs above could be the trivial truth about a cache that stores
        # nothing at all.
        self.assertEqual(contract.invalidate_schema_registry(), 1,
                         "no entry was dropped, so nothing was cached and the identity claim is empty")
        second = schema_registry()
        self.assertIsNot(second, first, "the dropped entry came straight back")
        self.assertEqual(len(second), len(SCHEMA_FILES), "the rebuilt reading is not the committed set")
        self.assertIs(schema_registry(), second)

    def test_sr_a_second_root_resolves_its_own_schemas_not_the_cached_ones(self):
        """Changed candidate root identity: a cached registry is never an answer for another tree."""
        def loosen(document):
            document["properties"]["value"] = {}
            return document

        def demand_another_dialect(document):
            document["properties"]["format"]["const"] = "oaif.value/2.9.9"
            return document

        contract.invalidate_schema_registry()
        committed = read_local_schema(REVIEW_VALUE_SCHEMA)
        identity = committed["$id"]
        default = schema_registry()
        numeric = copy.deepcopy(ENVELOPE)
        numeric["document"]["value"] = 5
        with self.assertRaises(InvalidContract):
            structural(numeric, REVIEW_PAYLOAD_SCHEMA)

        root_a = self.checkout(rewrite={REVIEW_VALUE_SCHEMA: loosen})
        registry_a = schema_registry()
        self.assertIsNot(registry_a, default,
                         "a second root was answered with the first root's cached registry")
        # The verdict moves with the root, which is the load-bearing half: if the cache keyed on
        # something other than the root, the bare number the committed value schema forbids would
        # still be refused against this loosened tree.
        structural(numeric, REVIEW_PAYLOAD_SCHEMA)
        self.assertEqual(registry_a.get_or_retrieve(identity).value.contents["properties"]["value"], {},
                         "the second root's registry does not hold that root's bytes")

        root_b = self.checkout(rewrite={REVIEW_VALUE_SCHEMA: demand_another_dialect})
        self.assertNotEqual(str(root_a), str(root_b), "the two fixtures are one root, so this proves nothing")
        registry_b = schema_registry()
        self.assertIsNot(registry_b, registry_a, "a third read reused the second root's registry")
        self.assertIsNot(registry_b, default)
        self.assertEqual(
            registry_b.get_or_retrieve(identity).value.contents["properties"]["format"]["const"],
            "oaif.value/2.9.9")
        with self.assertRaises(InvalidContract):
            structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)
        # Neither rewritten tree disturbed the reading taken of the committed one, and the committed
        # body is still what a read of the original root answers.
        self.assertEqual(default.get_or_retrieve(identity).value.contents, committed)
        self.assertEqual(registry_a.get_or_retrieve(identity).value.contents,
                         json.loads((root_a / "schemas" / REVIEW_VALUE_SCHEMA).read_text(encoding="utf-8")))

    def test_sr_a_resource_revision_under_a_cached_root_is_seen_after_invalidation(self):
        """Changed resource revision: the cache keeps its reading until that root's entry is dropped."""
        def loosened(document):
            document["properties"]["value"] = {}
            return document

        contract.invalidate_schema_registry()
        committed = read_local_schema(REVIEW_VALUE_SCHEMA)
        identity = committed["$id"]
        root = self.checkout()
        before = schema_registry()
        self.assertEqual(before.get_or_retrieve(identity).value.contents, committed)
        numeric = copy.deepcopy(ENVELOPE)
        numeric["document"]["value"] = 5
        with self.assertRaises(InvalidContract):
            structural(numeric, REVIEW_PAYLOAD_SCHEMA)

        write_text(root / "schemas" / REVIEW_VALUE_SCHEMA,
                   json.dumps(loosened(copy.deepcopy(committed)), indent=2) + "\n")
        self.assertEqual(read_local_schema(REVIEW_VALUE_SCHEMA)["properties"]["value"], {},
                         "the revision was never written under this root, so nothing is being decided")
        # A cached read does not re-scan the disk. That is the documented property, and it is the only
        # reason an invalidation call has to exist; pinning it here is what stops the next assertion
        # from passing because a rebuild happened on its own.
        self.assertIs(schema_registry(), before,
                      "the cache rebuilt itself without being asked, so the invalidation below is "
                      "decorative and the revision limb is not the mechanism being tested")
        self.assertEqual(contract.invalidate_schema_registry(root), 1,
                         "invalidating the root this process is reading names no entry")
        after = schema_registry()
        self.assertIsNot(after, before, "the dropped entry came straight back")
        self.assertEqual(after.get_or_retrieve(identity).value.contents["properties"]["value"], {},
                         "the revised bytes are still not the authority for this root")
        structural(numeric, REVIEW_PAYLOAD_SCHEMA)
        # Either spelling of the same root selects the same entry, and a root nothing holds cached
        # answers zero rather than a refusal: the first call below drops what the rebuild put back, the
        # second finds nothing left to drop.
        self.assertEqual(contract.invalidate_schema_registry(root), 1)
        self.assertEqual(contract.invalidate_schema_registry(str(root)), 0,
                         "an already-dropped root is not a no-op, so the key spellings diverge")

    def test_sr_a_root_read_again_is_kept_over_one_touched_only_once(self):
        """Recency, not insertion order: a root re-read after others is the last one dropped."""
        limit = contract.MAX_REGISTRY_ROOTS
        contract.invalidate_schema_registry()
        original = contract.ROOT
        self.addCleanup(setattr, contract, "ROOT", original)
        roots = []
        for _ in range(limit):
            roots.append(self.checkout())
            schema_registry()
        self.assertEqual(list(contract._REGISTRIES), [str(root) for root in roots],
                         "the cache was not filled in the order the roots were first read")
        # Touch the first-inserted root again. Its position must move to the recent end while the
        # object stays the same; a cache that only ever appended would leave it at the front, where
        # the bound below would take it, and this test could not tell the two policies apart.
        contract.ROOT = roots[0]
        self.assertIs(schema_registry(), contract._REGISTRIES[str(roots[0])],
                      "re-reading a cached root rebuilt it instead of reusing it")
        keys = list(contract._REGISTRIES)
        self.assertEqual(keys[-1], str(roots[0]),
                         "a root read after every other is still ordered as though it had never "
                         "been touched again, so eviction follows insertion and not recency")
        # Cross the bound from a root nobody has read since the fill: the entry that leaves must be
        # the one touched once and then abandoned, never the one just re-read.
        self.checkout()
        schema_registry()
        keys = list(contract._REGISTRIES)
        self.assertIn(str(roots[0]), keys,
                      "the root this process read most recently was evicted before one it abandoned")
        self.assertNotIn(str(roots[1]), keys,
                         "nothing was evicted from the abandoned end, so the bound is not enforced")
        contract.invalidate_schema_registry()

    def test_sr_the_registry_cache_is_bounded_over_distinct_roots(self):
        """Bounded growth: roots a process stops reading are released, and the live one survives."""
        def loosen(document):
            document["properties"]["value"] = {}
            return document

        limit = contract.MAX_REGISTRY_ROOTS
        self.assertGreater(limit, 1, "a bound of one would evict the tree a run is validating against")
        contract.invalidate_schema_registry()
        self.assertEqual(contract._REGISTRIES, {}, "no empty cache to measure growth against")
        original = contract.ROOT
        committed = read_local_schema(REVIEW_VALUE_SCHEMA)
        identity = committed["$id"]
        first_real = schema_registry()
        roots = []
        for index in range(limit + 2):
            roots.append(self.checkout(rewrite={REVIEW_VALUE_SCHEMA: loosen} if index == 0 else None))
            schema_registry()
        keys = list(contract._REGISTRIES)
        self.assertLessEqual(len(keys), limit,
                             f"{len(keys)} roots are cached against a bound of {limit}: the cache "
                             "still grows without limit")
        self.assertTrue(keys, "nothing is cached, so the bound above was reached by emptying")
        self.assertNotIn(str(roots[0]), keys,
                         "the root touched first, and untouched since, was never evicted")
        self.assertIn(str(roots[-1]), keys, "the bound evicted the root this run is reading now")
        self.assertNotIn(str(original), keys, "least-recently-touched eviction kept the root read first")
        # Positive control for the eviction being a real loss of a real entry: the evicted tree did hold
        # a distinct body, so a cache that had never stored it would show the same absence either way.
        self.assertEqual(json.loads((roots[0] / "schemas" / REVIEW_VALUE_SCHEMA)
                                    .read_text(encoding="utf-8"))["properties"]["value"], {})
        contract.ROOT = original
        restored = schema_registry()
        self.assertIsNot(restored, first_real, "an evicted root was answered with a stale object")
        self.assertEqual(restored.get_or_retrieve(identity).value.contents, committed,
                         "the rebuilt reading of the original root is not that root's files")
        # And the verdict is the committed one, not the evicted loosened tree's: no foreign content.
        structural(copy.deepcopy(ENVELOPE), REVIEW_PAYLOAD_SCHEMA)
        numeric = copy.deepcopy(ENVELOPE)
        numeric["document"]["value"] = 5
        with self.assertRaises(InvalidContract):
            structural(numeric, REVIEW_PAYLOAD_SCHEMA)

    def test_sr_the_vocabulary_writer_releases_the_reading_it_superseded(self):
        """The one shipped writer of reviewed schemas drops the cache its own write invalidated.

        ``oaif/vocabulary.py --write`` regenerates derived blocks inside the tree it is checking, so a
        registry read before that write is a reading of bytes that no longer exist. The invalidation
        primitive existed; nothing on the write path called it.
        """
        name = "wire-plan.schema.json"
        pointer = ("/properties/profile", "enum")
        contract.invalidate_schema_registry()
        root = self.checkout()
        target = Path(root) / "schemas" / name
        self.assertIn(name, vocabulary.render(root), f"{name} is not a derived block")
        document = json.loads(target.read_text(encoding="utf-8"))
        declared = document["properties"]["profile"]["enum"]
        self.assertTrue(declared, "the derived enum is empty, so no edit below can drift it")
        # Only a value the renderer owns can drift: rendered() merges the derived vocabulary into the
        # file it finds, so an added key would survive regeneration and prove nothing about drift.
        document["properties"]["profile"]["enum"] = declared[:-1]
        write_text(target, json.dumps(document, indent=2) + "\n")
        self.assertEqual(vocabulary.drift(root), [f"schemas/{name}"],
                         "the rewritten copy is not drifted, so the write below proves nothing")
        cached = schema_registry()
        self.assertIs(schema_registry(), cached, "no cached reading exists to be made stale")
        self.assertIn(str(root), list(contract._REGISTRIES),
                      "the read above did not populate the root the writer will supersede")

        report = vocabulary.write(root)
        self.assertEqual(report["written"], [f"schemas/{name}"],
                         "the writer did not rewrite the file it found drifted")
        self.assertGreaterEqual(report["registry_entries_dropped"], 1,
                                "the writer left a reading of the superseded bytes cached")
        self.assertEqual(list(contract._REGISTRIES), [],
                         "the reported drop did not empty the cache it claims to have released")
        self.assertEqual(vocabulary.drift(root), [], "the regenerated tree is still drifted")
        rebuilt = schema_registry()
        self.assertIsNot(rebuilt, cached, "the stale reading came straight back after the write")
        self.assertIn("$id", rebuilt.get_or_retrieve(document["$id"]).value.contents,
                      "the rebuilt reading does not hold the regenerated file")
        # Control for the release being tied to an actual write rather than run unconditionally: a
        # second write over an in-sync tree changes nothing and therefore invalidates nothing.
        contract.invalidate_schema_registry()
        idle = schema_registry()
        second = vocabulary.write(root)
        self.assertEqual(second["written"], [], "the tree was not in sync, so this arm is not idle")
        self.assertEqual(second["registry_entries_dropped"], 0,
                         "the writer released a reading it had not superseded")
        self.assertIs(schema_registry(), idle, "an unchanged write still rebuilt the registry")


# ---------------------------------------------------------------------------
# The validity census beyond schemas/.
#
# ``test_sr_committed_schemas_are_valid_draft_2020_12_documents`` above globs ``schemas/`` only. The
# repository publishes schema documents in three other places, and one of them is the normative
# 4.0.0 grammar itself: ``collection/dialect4/schema.json``, beside ``grammar/contract-manifest.schema.json``,
# the ``governance/attributes/`` attribute schemas and the ``extensions/schemas/`` record schemas. None
# of them is read by any Draft 2020-12 checker in the suite, so an invalid commit to the grammar the
# collection speaks passes CI (2026-12-24 audit row O1-018). The census below widens the *validity*
# leg over the tracked inventory -- tracked paths, so a host-built ``.pyc`` or a scratch file cannot
# join it -- and the URL identity rule now includes the normative dialect at its own canonical
# address. The extension schemas still use the ``oaif:artifact/`` form rather than a URL path.
# ---------------------------------------------------------------------------

DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"
NORMATIVE_GRAMMAR = "collection/dialect4/schema.json"


def published_schema_documents():
    """Every tracked schema document the repository publishes outside ``schemas/``, sorted.

    Enumerated through the freeze census rather than a filesystem walk, which is what keeps an
    untracked scratch file or host bytecode out of a validity claim.
    """
    from oaif.baseline import tracked_paths
    found = []
    for rel in tracked_paths():
        if rel.startswith("schemas/"):
            continue
        name = rel.rsplit("/", 1)[-1]
        if rel.endswith(".schema.json") or name == "schema.json":
            found.append(rel)
    return sorted(found)


class PublishedSchemaValidity(unittest.TestCase):
    """Every published schema document, not only the ones under schemas/, is a valid Draft 2020-12 read."""

    def documents(self):
        names = published_schema_documents()
        self.assertTrue(names, "the wider census found no schema document outside schemas/, so "
                               "the leg measures nothing")
        self.assertIn(NORMATIVE_GRAMMAR, names,
                      "the census no longer reads the normative grammar document, which is the "
                      "document this leg exists to cover")
        self.assertNotIn(NORMATIVE_GRAMMAR, SCHEMA_FILES,
                         "the normative grammar moved under schemas/, where the existing glob "
                         "already covers it; this census would then be the second copy of a rule")
        return names

    def test_sr_published_documents_are_valid_draft_2020_12(self):
        for rel in self.documents():
            with self.subTest(document=rel):
                document = json.loads((ROOT / rel).read_text(encoding="utf-8"))
                self.assertEqual(document.get("$schema"), DRAFT_2020_12,
                                 f"{rel} does not declare the draft its checker is chosen by")
                Draft202012Validator.check_schema(document)

    def test_sr_url_identified_documents_address_themselves(self):
        """The $id rule the schemas/ leg carries, extended only as far as the forms actually use it."""
        from oaif import GRAMMAR_MAJOR
        grammar = json.loads((ROOT / NORMATIVE_GRAMMAR).read_text(encoding="utf-8"))
        self.assertEqual(grammar.get("$id"),
                         f"https://zarc-labs.github.io/OAIF/schemas/{GRAMMAR_MAJOR}/dialect4/schema.json")
        checked = 0
        for rel in self.documents():
            document = json.loads((ROOT / rel).read_text(encoding="utf-8"))
            identifier = document.get("$id")
            if identifier is None or not identifier.startswith("http"):
                continue
            checked += 1
            with self.subTest(document=rel):
                self.assertTrue(identifier.endswith("/" + rel.rsplit("/", 1)[-1]),
                                f"{rel} declares an $id that does not address itself: {identifier}")
        self.assertGreater(checked, 0, "no published document outside schemas/ carries a URL "
                                       "identity, so this rule reads nothing")

    def test_sr_the_wider_census_refuses_a_broken_document(self):
        """Positive control: the checker this leg depends on can fail on a tampered grammar."""
        for rel in (NORMATIVE_GRAMMAR, "grammar/contract-manifest.schema.json"):
            with self.subTest(document=rel):
                document = json.loads((ROOT / rel).read_text(encoding="utf-8"))
                tampered = copy.deepcopy(document)
                target = tampered
                node = target
                for _depth in range(4):
                    if isinstance(node, dict) and "type" in node:
                        node["type"] = "not-a-json-schema-type"
                        break
                    child = next((value for value in node.values() if isinstance(value, dict)), None)
                    self.assertIsNotNone(child, f"{rel} has no object level to tamper with")
                    node = child
                else:
                    self.fail(f"{rel} never reached a `type` keyword within four levels")
                with self.assertRaises(Exception):
                    Draft202012Validator.check_schema(tampered)
                self.assertNotEqual(document, tampered,
                                    "the tamper changed nothing, so the refusal above is vacuous")



if __name__ == "__main__":
    unittest.main()
