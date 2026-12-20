"""The committed schema set is one body of documents, resolved offline from this checkout.

Two things are pinned here and nowhere else in the suite. First, a schema that references a sibling
is answered from the files of this tree, so validation cannot depend on a network reaching the
published identity, and a sibling the checkout lacks is refused as the incomplete read it is instead
of leaving the document validated against nothing. Second, the referenced body is the *authority*
for the referring schema's verdict: rewrite the sibling and the referring verdict moves with it.
That is the regression the dedup closed, since a restated copy could, and did, decide differently
from the schema the checker applies to the same bytes.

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

from oaif import contract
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
            registry.get_or_retrieve("https://zarc-labs.github.io/OAIF/schemas/3/absent.schema.json")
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


if __name__ == "__main__":
    unittest.main()
