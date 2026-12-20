"""Spec-named review artifact classes: structural records and the census gate.

Every check here is offline: no schema $id is retrieved and no peer process runs.
"""
import copy
import json
import re
import unittest

from jsonschema import Draft202012Validator

from oaif import __version__, artifacts
from oaif.artifacts import (REVIEW_MEDIA_TYPE, REVIEW_PAYLOAD_FORMAT,
                            REVIEW_PAYLOAD_SCHEMA, REVIEW_VALUE_FORMAT,
                            REVIEW_VALUE_SCHEMA, validate_review_payload,
                            validate_review_value)
from oaif.contract import (MAX_BYTES, ROOT, InvalidContract, canonical, digest,
                           load, read_local_schema, schema_registry)
from oaif.payload import pack, pin

SCHEMA_DIR = ROOT / "schemas"
SPEC_DIR = ROOT / "specification"
CODE_DIR = ROOT / "oaif"
VALUE_DIR = ROOT / "examples" / "values"
DIALECT_RX = re.compile(r"oaif(?:\.[A-Za-z0-9_-]+)?/[0-9]+\.[0-9]+\.[0-9]+")
SCHEMA_ARG_RX = re.compile(r'structural\([^()]*?,\s*"([a-z0-9-]+\.schema\.json)"\)')
# The published identity base carries the artifact major, so restating it as a literal here
# would let this check pass against a schema tree pinned to a different major.
ID_BASE = f"https://zarc-labs.github.io/OAIF/schemas/{__version__.split('.')[0]}/"
# The review artifact classes this package owns: the two dialects specification/
# review-values.md names and no earlier schema described.
REVIEW_SCHEMAS = {REVIEW_VALUE_SCHEMA: REVIEW_VALUE_FORMAT,
                  REVIEW_PAYLOAD_SCHEMA: REVIEW_PAYLOAD_FORMAT}
# Every committed structural schema declares its canonical $id, and oaif/status.py publishes each
# one at the site path that identity addresses, so a schema added without an $id would silently
# leave the published surface rather than this gate.

VALUE = {"format": REVIEW_VALUE_FORMAT, "type": "Reading", "value": "0"}
PIN = {"id": "com.example.observation", "version": "1.0.0", "sha256": "a" * 64}
ENVELOPE = {"format": REVIEW_PAYLOAD_FORMAT, "contract": copy.deepcopy(PIN),
            "document": copy.deepcopy(VALUE)}


def accepts(schema: dict, instance) -> bool:
    # Without the committed registry a sibling $ref resolves over the network against the published
    # site, so this gate would judge the deployed bytes instead of the ones under test.
    return Draft202012Validator(schema, registry=schema_registry()).is_valid(instance)


def schema_dialects():
    """(format dialect, schema file) for every committed structural schema."""
    pairs = []
    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        const = read_local_schema(path.name).get("properties", {}).get("format", {}).get("const")
        if isinstance(const, str):
            pairs.append((const, path.name))
    return pairs


def spec_dialects():
    """Format dialects the specification text itself names."""
    found = set()
    for path in sorted(SPEC_DIR.glob("*.md")):
        found.update(DIALECT_RX.findall(path.read_text(encoding="utf-8")))
    return found


def wired_schemas():
    """Schema files the reference checker actually applies."""
    found = set()
    for path in sorted(CODE_DIR.glob("*.py")):
        found.update(SCHEMA_ARG_RX.findall(path.read_text(encoding="utf-8")))
    return found


def applied_schemas(entry, *arguments):
    """(schema names, refusal) for an entry point run once, observed at runtime.

    A recording stand-in replaces the structural binding this module imported, forwards every call
    unchanged, and is put back whatever the entry point does. The call sites are therefore read from
    the running function rather than from its source text: a string literal, a module constant or any
    other expression all report the name actually resolved, while a call site that is commented out,
    deleted, or repointed at another file reports that instead. Each name is recorded before the
    forwarded call, so a mis-wiring that makes the entry point refuse its own valid record still
    arrives here as the name it used rather than as that refusal's unrelated message.
    """
    recorded, refusal = [], None
    real = artifacts.structural

    def spy(document, schema):
        recorded.append(schema)
        return real(document, schema)

    artifacts.structural = spy
    try:
        entry(*arguments)
    except InvalidContract as exc:
        refusal = str(exc)
    finally:
        artifacts.structural = real
    return recorded, refusal


def object_nodes(node, trail):
    """Yield (path, properties, required) for each object schema in a document."""
    if isinstance(node, dict):
        props, req = node.get("properties"), node.get("required")
        if isinstance(props, dict) and isinstance(req, list) and all(isinstance(x, str) for x in req):
            yield trail, props, req
        for key, child in node.items():
            yield from object_nodes(child, trail + "/" + str(key))


class ArtifactClassChecks(unittest.TestCase):
    def test_review_schemas_are_valid_and_self_consistent(self):
        for name, dialect in REVIEW_SCHEMAS.items():
            with self.subTest(schema=name):
                doc = read_local_schema(name)
                Draft202012Validator.check_schema(doc)
                self.assertEqual(doc["$schema"], "https://json-schema.org/draft/2020-12/schema")
                self.assertEqual(doc["$id"], ID_BASE + name)
                self.assertEqual(doc["type"], "object")
                self.assertFalse(doc["additionalProperties"])
                self.assertEqual(doc["properties"]["format"]["const"], dialect)
                for path, props, req in object_nodes(doc, "$"):
                    for field in req:
                        self.assertIn(field, props, f"{name}{path} requires undeclared {field!r}")
        # The envelope wraps the review value by reference now, so the suite holds one body of
        # constraints for both documents instead of two copies that can decide differently. The
        # delegation is pinned twice: structurally, the document node owns no constraints of its own
        # beyond prose and the pointer, and behaviourally, every document the value schema refuses is
        # refused through the envelope too. A bare JSON number is the measured case, since the copy
        # this reference replaced widened document.value to any value and admitted it.
        value = read_local_schema(REVIEW_VALUE_SCHEMA)
        payload = read_local_schema(REVIEW_PAYLOAD_SCHEMA)
        document_node = payload["properties"]["document"]
        self.assertEqual(set(document_node) - {"description"}, {"$ref"},
                         "the envelope restates a review value body it could reference")
        self.assertEqual(document_node["$ref"], REVIEW_VALUE_SCHEMA)
        registry = schema_registry()
        for rejected in ({"format": REVIEW_VALUE_FORMAT, "type": "Reading", "value": 0},
                         {"format": REVIEW_VALUE_FORMAT, "type": "Reading"},
                         {"type": "Reading", "value": "0"},
                         {"format": REVIEW_VALUE_FORMAT, "type": "Reading", "value": "0",
                          "unlisted": 1}):
            with self.subTest(document=sorted(rejected)):
                self.assertFalse(Draft202012Validator(value, registry=registry).is_valid(rejected),
                                 "the value schema itself stopped refusing this document, so the "
                                 "comparison below proves nothing")
                sealed = {"format": REVIEW_PAYLOAD_FORMAT, "contract": copy.deepcopy(PIN),
                          "document": rejected}
                self.assertFalse(
                    Draft202012Validator(payload, registry=registry).is_valid(sealed),
                    f"the envelope accepted {sorted(rejected)} that value.schema.json refuses")
        document = {"format": REVIEW_VALUE_FORMAT, "type": "Image", "value": [[1, 2], [3, 4]],
                    "binding": copy.deepcopy(PIN)}
        wrapped = {"format": REVIEW_PAYLOAD_FORMAT, "contract": copy.deepcopy(PIN),
                   "document": document}
        with self.subTest(document="opaque layout carrying its binding pin"):
            Draft202012Validator(value, registry=registry).validate(document)
            Draft202012Validator(payload, registry=registry).validate(wrapped)

    def test_every_committed_schema_stays_self_consistent(self):
        for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
            with self.subTest(schema=path.name):
                doc = json.loads(path.read_text(encoding="utf-8"))
                Draft202012Validator.check_schema(doc)
                self.assertEqual(doc["type"], "object")
                self.assertFalse(doc["additionalProperties"])
                const = doc["properties"]["format"]["const"]
                self.assertTrue(DIALECT_RX.fullmatch(const), f"{path.name} format const {const!r}")
                self.assertEqual(doc.get("$id"), ID_BASE + path.name)
                for _, props, req in object_nodes(doc, "$"):
                    for field in req:
                        self.assertIn(field, props)

    def test_minimal_records_pass(self):
        result = validate_review_value(copy.deepcopy(VALUE))
        self.assertEqual(result["status"], "VALID_REVIEW_VALUE_STRUCTURE")
        self.assertEqual(result["selects"], "type")
        sealed = validate_review_payload(copy.deepcopy(ENVELOPE))
        self.assertEqual(sealed["status"], "VALID_REVIEW_ENVELOPE_STRUCTURE")
        self.assertEqual(sealed["contract_pin"], "NOT_SUPPLIED")
        self.assertEqual(sealed["delivery_semantics"], "NOT_EXPRESSED")
        self.assertEqual(sealed["approval"], "NOT_ASSESSED")

    def test_checkedin_review_values_are_conformant(self):
        for path in sorted(VALUE_DIR.glob("*.json")):
            with self.subTest(example=path.name):
                self.assertEqual(validate_review_value(load(path))["format"], REVIEW_VALUE_FORMAT)

    def test_structural_intake_agrees_with_the_reference_checker(self):
        contract = load(ROOT / "examples" / "temperature.yaml")
        document = load(ROOT / "examples" / "values" / "temperature.json")
        blob = pack(contract, document)
        self.assertFalse(blob.endswith(b"\n"))
        result = validate_review_payload(json.loads(blob), contract)
        self.assertEqual(result["contract_pin"], "CHECKED")
        self.assertEqual(result["canonical_bytes"], len(blob))
        self.assertEqual(result["selects"], "member")
        tampered = json.loads(blob)
        tampered["contract"]["sha256"] = "b" * 64
        self.assertRaises(InvalidContract, validate_review_payload, tampered, contract)

    def test_mandated_fields_missing_fails(self):
        value_schema = read_local_schema(REVIEW_VALUE_SCHEMA)
        payload_schema = read_local_schema(REVIEW_PAYLOAD_SCHEMA)
        for field in ("format", "value", "type"):
            with self.subTest(review_value=field):
                doc = copy.deepcopy(VALUE)
                del doc[field]
                self.assertFalse(accepts(value_schema, doc))
                self.assertRaises(InvalidContract, validate_review_value, doc)
        for field in ("format", "contract", "document"):
            with self.subTest(review_payload=field):
                doc = copy.deepcopy(ENVELOPE)
                del doc[field]
                self.assertFalse(accepts(payload_schema, doc))
                self.assertRaises(InvalidContract, validate_review_payload, doc)
        for field in ("id", "version", "sha256"):
            with self.subTest(review_payload_contract=field):
                doc = copy.deepcopy(ENVELOPE)
                del doc["contract"][field]
                self.assertFalse(accepts(payload_schema, doc))
                self.assertRaises(InvalidContract, validate_review_payload, doc)

    def test_closed_shapes_and_member_selection_are_refused(self):
        value_schema = read_local_schema(REVIEW_VALUE_SCHEMA)
        payload_schema = read_local_schema(REVIEW_PAYLOAD_SCHEMA)
        both = dict(VALUE, member="count")
        neither = {"format": REVIEW_VALUE_FORMAT, "value": "0"}
        drifted = dict(copy.deepcopy(ENVELOPE), approval="granted")
        forged = copy.deepcopy(ENVELOPE)
        forged["contract"]["sha256"] = "abc"
        for instance in (both, neither):
            self.assertFalse(accepts(value_schema, instance))
            self.assertRaises(InvalidContract, validate_review_value, instance)
        for instance in (drifted, forged):
            self.assertFalse(accepts(payload_schema, instance))
            self.assertRaises(InvalidContract, validate_review_payload, instance)

    def test_envelope_byte_bound_is_enforced(self):
        oversized = copy.deepcopy(ENVELOPE)
        oversized["document"]["value"] = "x" * (MAX_BYTES + 1)
        self.assertTrue(accepts(read_local_schema(REVIEW_PAYLOAD_SCHEMA), oversized))
        self.assertRaises(InvalidContract, validate_review_payload, oversized)

    def test_spec_named_dialects_have_a_schema_and_a_validator(self):
        pairs = schema_dialects()
        declared = dict(pairs)
        self.assertEqual(len(pairs), len(declared), "two schemas declare one format dialect")
        unwired = sorted(set(declared.values()) - wired_schemas())
        self.assertEqual(unwired, [], "a structural schema is not applied by the checker")
        missing = sorted(spec_dialects() - declared.keys())
        self.assertEqual(missing, [],
                         "specification names a format dialect with no structural schema")
        self.assertEqual(declared[REVIEW_VALUE_FORMAT], REVIEW_VALUE_SCHEMA)
        self.assertEqual(declared[REVIEW_PAYLOAD_FORMAT], REVIEW_PAYLOAD_SCHEMA)

    def test_committed_schemas_are_documented_in_the_inventory(self):
        text = (SCHEMA_DIR / "README.md").read_text(encoding="utf-8")
        for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
            with self.subTest(schema=path.name):
                self.assertIn(path.name, text)

    def test_ac_structural_call_sites_use_schema_name_literals(self):
        # Which schema each review intake applies is measured by running it, never by searching the
        # module's text. A comment naming a call site used to satisfy this gate while the function
        # applied no schema at all, and the same comment kept a constant-valued call site from
        # reading as wired; oaif/artifacts.py now binds its own REVIEW_*_SCHEMA table at each site.
        # The function name is unchanged because specification/requirements.md cites it for
        # OAIF2-032 and tests/test_traceability.py resolves that citation in both directions.
        expected = {"validate_review_value": [REVIEW_VALUE_SCHEMA],
                    # The envelope applies its own class and then hands the document half to the value
                    # intake, so one run shows both bindings. Losing that delegation would seal an
                    # unvalidated document that the intake still reports as valid, and no search of
                    # the source text could tell the two states apart.
                    "validate_review_payload": [REVIEW_PAYLOAD_SCHEMA, REVIEW_VALUE_SCHEMA]}
        for entry, function, document in (
                ("validate_review_value", validate_review_value, VALUE),
                ("validate_review_payload", validate_review_payload, ENVELOPE)):
            applied, refusal = applied_schemas(function, copy.deepcopy(document))
            with self.subTest(entry=entry):
                self.assertEqual(applied, expected[entry],
                                 f"{entry} does not apply exactly the schema the module declares for "
                                 f"its class; expected {expected[entry]}, applied {applied}")
                self.assertIsNone(refusal,
                                  f"{entry} refused a record its own fixture carries: {refusal}")
                for name in applied:
                    self.assertTrue((SCHEMA_DIR / name).is_file(),
                                    f"{entry} applies {name}, which is not a committed schema")
                # Comparing a call site to the table alone would still pass if the table itself were
                # pointed at the wrong class, so the accepted record is checked against the resource
                # that was actually applied and against the sibling it must not have been.
                first = applied[0]
                self.assertTrue(accepts(read_local_schema(first), copy.deepcopy(document)),
                                f"{entry} returned a valid record that {first} refuses, so this call "
                                "site and its table agree only because both are wrong")
                lookalike = sorted(other for other in REVIEW_SCHEMAS if other != first
                                   and accepts(read_local_schema(other), copy.deepcopy(document)))
                self.assertEqual(lookalike, [],
                                 f"{entry} accepted a record {lookalike} also accepts, so applying "
                                 "it would not prove which review class was wired")

    def test_ac_review_value_canonical_byte_bound_is_enforced(self):
        under = dict(VALUE, value="x" * (MAX_BYTES - 64))
        self.assertEqual(validate_review_value(under)["byte_bound"], MAX_BYTES)
        self.assertLess(validate_review_value(under)["canonical_bytes"], MAX_BYTES)
        over = dict(VALUE, value="x" * (MAX_BYTES + 1))
        self.assertTrue(accepts(read_local_schema(REVIEW_VALUE_SCHEMA), over),
                        "the bound must be a checker rule, not something the schema already stops")
        self.assertRaises(InvalidContract, validate_review_value, over)

    def test_ac_intake_preserves_artifact_identity_media_type_and_bounds(self):
        value = validate_review_value(copy.deepcopy(VALUE))
        self.assertEqual(value["media_type"], REVIEW_MEDIA_TYPE)
        self.assertEqual(value["byte_bound"], MAX_BYTES)
        self.assertEqual(value["sha256"], digest(copy.deepcopy(VALUE)))
        self.assertEqual(value["canonical_bytes"], len(canonical(copy.deepcopy(VALUE))))
        contract = load(ROOT / "examples" / "temperature.yaml")
        sealed = validate_review_payload(json.loads(pack(contract, load(
            ROOT / "examples" / "values" / "temperature.json"))), contract)
        self.assertEqual(sealed["media_type"], REVIEW_MEDIA_TYPE)
        self.assertEqual(sealed["byte_bound"], MAX_BYTES)
        self.assertEqual({"id": sealed["contract_id"], "version": sealed["contract_version"],
                          "sha256": sealed["contract_sha256"]}, pin(contract),
                         "intake lost part of the pinned contract identity")
        self.assertEqual(sealed["envelope_sha256"], digest(json.loads(
            pack(contract, load(ROOT / "examples" / "values" / "temperature.json")))))
        self.assertEqual(sealed["document_sha256"],
                         digest(load(ROOT / "examples" / "values" / "temperature.json")))


if __name__ == "__main__":
    unittest.main()
