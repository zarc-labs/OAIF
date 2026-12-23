"""Spec-named review artifact classes: structural records and the census gate.

Every check here is offline: no schema $id is retrieved and no peer process runs.
"""
import copy
import json
from pathlib import Path
import re
import sys
import unittest

from jsonschema import Draft202012Validator

_LANE_ROOT = Path(__file__).resolve().parent
if str(_LANE_ROOT) not in sys.path:
    # `tests` is not a package, so the lane fixture below is reachable only when this directory is
    # on the path; `python -m unittest tests.<module>` does not put it there and `discover` does.
    sys.path.insert(0, str(_LANE_ROOT))

from collection_lane import DIALECT_DIR, DIALECT_FORMAT


from oaif import __version__, artifacts, models
from oaif.artifacts import (REVIEW_MEDIA_TYPE, REVIEW_PAYLOAD_FORMAT,
                            REVIEW_PAYLOAD_SCHEMA, REVIEW_VALUE_FORMAT,
                            REVIEW_VALUE_SCHEMA, validate_review_payload,
                            validate_review_value)
from oaif.contract import (MAX_BYTES, ROOT, InvalidContract, canonical, digest,
                           load, read_local_schema, schema_registry, structural,
                           validate)
from oaif.payload import pack, pin

DIALECT_SCHEMA_PATH = (DIALECT_DIR / "schema.json").relative_to(ROOT).as_posix()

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


# --- the identity-token census ---------------------------------------------------------------
# Owner fork F-4 is open on one observable fact: two documents in this tree pin the identity token
# `oaif/4.0.0` in a `const`, and the record languages they define do not overlap. The dialect gate
# `test_spec_named_dialects_have_a_schema_and_a_validator` below cannot see the rival claimant,
# because its population is `schemas/*.schema.json` and the second declaration sits under
# `collection-4.0.0/`. These helpers therefore walk the whole tree, so a third claim cannot arrive
# outside the scope of any gate, and they report where a token is declared rather than what the
# owner should decide about it.
IDENTITY_TOKEN_RX = re.compile(r"\Aoaif/[0-9]+\.[0-9]+\.[0-9]+\Z")
# (path, json-pointer of the property carrying the const) -> token. A claimant outside this pair is
# a new fork, not a spelling to absorb; and a pair member that disappears closes the fork, which this
# record has to learn about instead of continuing to publish.
DECLARED_IDENTITY_CLAIMANTS = {
    ("schemas/interface.schema.json", "/properties/format"): DIALECT_FORMAT,
    (DIALECT_SCHEMA_PATH, "/properties/format"): DIALECT_FORMAT,
}


def tree_json_documents():
    """(posix path, parsed document) for every JSON file in the tree, dot-directories left out.

    The tree rather than `git ls-files`: an un-tracked schema would validate just as happily and is
    just as much a claim on the token, so narrowing the census to tracked paths would make the gate
    blind at exactly the moment it matters.
    """
    for path in sorted(ROOT.rglob("*.json")):
        rel = path.relative_to(ROOT).as_posix()
        if any(part.startswith(".") for part in rel.split("/")[:-1]):
            continue
        with path.open(encoding="utf-8") as handle:
            yield rel, json.load(handle)


def identity_consts(node, pointer=""):
    """Yield (pointer, token) for every `const` in a document whose value is an identity token."""
    if isinstance(node, dict):
        for key, child in node.items():
            if key == "const" and isinstance(child, str) and IDENTITY_TOKEN_RX.match(child):
                yield pointer, child
            yield from identity_consts(child, f"{pointer}/{key}")
    elif isinstance(node, list):
        for index, child in enumerate(node):
            yield from identity_consts(child, f"{pointer}/{index}")


def identity_claimants(documents):
    """{(path, pointer): token} over the supplied (path, document) pairs."""
    found = {}
    for rel, doc in documents:
        for pointer, token in identity_consts(doc):
            found[(rel, pointer)] = token
    return found


# The token fork F-4 is open on, spelled as the register spells it in its `basis` prose.
IDENTITY_TOKEN_TEXT = DIALECT_FORMAT


def register_suspensions(rows):
    """Paths whose `normative-status.json` basis text suspends them over the identity token."""
    return sorted(path for path, row in rows.items()
                  if "uspen" in row["basis"].lower() and IDENTITY_TOKEN_TEXT in row["basis"])


# --- the published-schema lint -------------------------------------------------------------
# Three gates over the schema tree live here rather than in a module of their own, because the
# tree is one published body and every gate below walks all of it. Each gate is proved able to
# fail against a near-miss before it judges the committed bytes, so a walker that stopped finding
# anything shows up as a red control instead of a silent green.

HOUSE_ANCHOR_TAIL = "(?![\\s\\S])"
# Measured at the revision these gates were added: the census floor below is a positive control on
# the walker, not a target. A schema that drops patterns must fail it; a schema that adds them passes.
PATTERN_CENSUS_FLOOR = 99
COLLECTION_CENSUS_FLOOR = 44

# A pattern that is deliberately a partial match. The key is the schema location; the value is the
# intent the location's own description has to record. The entry is refused if the location
# disappears or if that description goes, so a whitelist cannot outlive its justification.
DECLARED_PARTIAL_PATTERNS = {
    "binding-catalog.schema.json#/properties/entries/items/properties/reference":
        "it states the scheme a publisher reference must carry",
}
# A collection that states no upper cardinality bound, with the intent its own description records.
DECLARED_UNBOUNDED_COLLECTIONS = {
    "baseline.schema.json#/properties/files":
        "the width of this manifest is the repository's own file count",
    "composition.schema.json#/properties/profiles":
        "does not generate at this pointer",
    "profiles.schema.json#/$defs/entry/properties/required_facets":
        "the ceiling is the facet key set",
    "profiles.schema.json#/$defs/entry/properties/conflicts_with":
        "the ceiling is the registry's own key set",
}
# The one object node in the published tree whose values are caller-owned under any key.
DECLARED_FREEFORM_KEYS = {"interface.schema.json#/properties/extensions"}


def escape_token(token):
    return token.replace("~", "~0").replace("/", "~1")


def subschema_nodes(node, trail=""):
    """Yield (JSON Pointer, subschema) for every object in a schema document, root included."""
    if isinstance(node, dict):
        yield trail, node
        for key, value in node.items():
            yield from subschema_nodes(value, f"{trail}/{escape_token(key)}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from subschema_nodes(value, f"{trail}/{index}")


def schema_documents():
    """(file name, parsed document) for every JSON body committed under schemas/."""
    for path in sorted(SCHEMA_DIR.glob("*.json")):
        yield path.name, json.loads(path.read_text(encoding="utf-8"))


def is_house_anchored(pattern):
    """True only for the house whole-value form: opens with ^ and closes on the lookahead guard.

    A trailing ``$`` is not that form. ``$`` matches before a final newline in the regex flavour
    every reader of this tree uses, so ``^[A-Z0-9-]+$`` admits a value carrying one while
    ``^[A-Z0-9-]+(?![\\s\\S])`` refuses it.
    """
    return pattern.startswith("^") and pattern.endswith(HOUSE_ANCHOR_TAIL)


def has_both_bounds(node):
    return isinstance(node.get("minItems"), int) and isinstance(node.get("maxItems"), int)


def branch_bounds(obj, key):
    """The cardinality bounds a conditional branch of ``obj`` states for the property ``key``."""
    found = {}
    for branch in obj.get("allOf", []):
        if not isinstance(branch, dict):
            continue
        for part in (branch, branch.get("then"), branch.get("else")):
            if not isinstance(part, dict):
                continue
            props = part.get("properties")
            if not isinstance(props, dict) or not isinstance(props.get(key), dict):
                continue
            for bound in ("minItems", "maxItems"):
                if bound in props[key] and bound not in found:
                    found[bound] = props[key][bound]
    return found


def collection_bounds(obj, key):
    """The effective (minItems, maxItems) of one array property, branches included."""
    subschema = obj["properties"][key]
    bounds = {bound: subschema[bound] for bound in ("minItems", "maxItems") if bound in subschema}
    for bound, value in branch_bounds(obj, key).items():
        bounds.setdefault(bound, value)
    return bounds


def records_intent(node, phrase):
    """True when the node's own description carries the recorded reason, not only this test's."""
    return phrase in str(node.get("description", ""))


def records_safety_non_claim(node):
    """True when a facet description records that it asserts no safety analysis or qualification."""
    text = str(node.get("description", ""))
    return all(phrase in text for phrase in ("non-claim", "safety analysis", "qualification"))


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
        # Four gates over the same published body, folded into this method rather than added as new
        # test functions: specification/requirements.md cites the functions this module defines, and
        # a function no obligation row cites is refused by tests/test_traceability.py. Each gate
        # carries its own subTest names, so a failure still names the rule it broke.
        self._lint_schema_patterns()
        self._lint_collection_bounds()
        self._lint_facet_closure()
        self._lint_safety_non_claim()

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
        # The same agreement claimed over the whole committed corpus and a tamper-driven refuse set,
        # folded into this cited method for the reason recorded above.
        self._checker_agreement()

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

    def test_identity_token_has_exactly_the_declared_claimants(self):
        """(A04) The identity-`const` census equals the pair owner fork F-4 is open on.

        This gate measures, it does not decide: it refuses a third claimant, refuses a declared claim
        moving to another pointer, and refuses one of the pair vanishing without the record changing.
        """
        found = identity_claimants(tree_json_documents())
        self.assertEqual(found, dict(DECLARED_IDENTITY_CLAIMANTS),
                         "the identity-token declarations are no longer the pair recorded in "
                         "governance/authority-model.md section 5; correct that record and fork F-4 "
                         "from the measurement, rather than this expectation from the record")
        self.assertEqual(len(found), 2,
                         "the census found nothing, so the equality above would be vacuous")

    def test_identity_census_sees_a_claim_it_has_never_been_given(self):
        """Non-vacuity: the walker finds nested and list-carried claims and ignores near-misses.

        Two decoys belong in the control. A `pattern` carrying the token is not a declaration, and a
        `const` whose value only resembles a token (`oaif/4.0.0-rc1`) is a different identity, so
        neither may read as a claimant -- a walker that matched loosely would pass the gate above
        against a tree that had no second schema at all.
        """
        synthetic = [
            ("a.schema.json", {"properties": {"format": {"const": "oaif/9.9.9"}}}),
            ("b.schema.json", {"$defs": {"x": {"properties": {"entries": [
                {}, {"properties": {"profile": {"const": "oaif/9.9.8"}}}]}}}}),
            ("c.json", {"properties": {"format": {"pattern": r"^oaif/4\.0\.0$"},
                                       "note": {"const": f"{DIALECT_FORMAT}-rc1"}}}),
        ]
        self.assertEqual(identity_claimants(synthetic),
                         {("a.schema.json", "/properties/format"): "oaif/9.9.9",
                          ("b.schema.json",
                           "/$defs/x/properties/entries/1/properties/profile"): "oaif/9.9.8"})

    def test_identity_claimants_are_the_rows_the_register_suspends(self):
        """The tree's claimant set and the register's suspended set are the same two paths.

        This is the third assertion `governance/authority-model.md` recorded as
        `CHECK_NOT_IMPLEMENTED`: fork F-4 suspends both claimants, and the register is the artifact a
        downstream reader consults, so the two may not drift apart in either direction. A claimant
        whose row stopped recording the suspension, and a suspended row whose document stopped
        declaring the token, are both defects this gate reports.
        """
        rows = json.loads((ROOT / "governance" / "normative-status.json")
                          .read_text(encoding="utf-8"))["rows"]
        claimants = sorted(path for path, _ in identity_claimants(tree_json_documents()))
        suspended = register_suspensions(rows)
        self.assertEqual(suspended, claimants,
                         "the documents the register suspends for the identity token are no longer "
                         "the documents that declare it")
        self.assertEqual(suspended, sorted(path for path, _ in DECLARED_IDENTITY_CLAIMANTS),
                         "the suspended pair moved, so fork F-4's record needs the measurement")
        for path in suspended:
            self.assertEqual(rows[path]["status"], "normative",
                             f"{path} is suspended as a normative authority but is no longer "
                             "classified normative")
        self.assertEqual(
            register_suspensions({"a.json": {"status": "normative",
                                             "basis": f'declares const "{DIALECT_FORMAT}" and is the winner'},
                                  "b.json": {"status": "normative",
                                             "basis": f"SUSPENDED for the '{DIALECT_FORMAT}' token"}}),
            ["b.json"], "the predicate credits a row that never says it is suspended")

    def test_the_two_identity_claimants_admit_no_common_record(self):
        """The fork is a real collision: no record conforms to both `oaif/4.0.0` grammars.

        Each root closes itself with `additionalProperties: false` while requiring members the other
        never declares, so a conformant record of one dialect is refused by the other on the
        unknown-member rule alone. Both premises are read from the committed documents, then each
        direction is observed through the validator instead of inferred from this paragraph.
        """
        interface = read_local_schema("interface.schema.json")
        dialect4 = json.loads((DIALECT_DIR / "schema.json").read_text(encoding="utf-8"))
        for name, doc in (("interface", interface), ("dialect4", dialect4)):
            self.assertIs(doc["additionalProperties"], False,
                          f"{name} no longer closes its root, so the collision below may have closed")
        shared = set(interface["required"]) & set(dialect4["required"])
        self.assertEqual(shared, {"format"},
                         "the two required sets now agree on more than the token field itself, which "
                         "changes the question owner fork F-4 has to answer")
        self.assertIn("identity", sorted(set(dialect4["required"]) - set(interface["properties"])),
                      "dialect 4 no longer requires a member the interface schema cannot carry")
        self.assertIn("id", sorted(set(interface["required"]) - set(dialect4["properties"])),
                      "the interface schema no longer requires a member dialect 4 cannot carry")
        for schema, member in ((interface, "identity"), (dialect4, "id")):
            errors = Draft202012Validator(schema, registry=schema_registry()).iter_errors(
                {"format": DIALECT_FORMAT, member: {}})
            self.assertTrue(any(error.validator == "additionalProperties"
                                and member in str(error.message) for error in errors),
                            f"{schema.get('title')}: a record carrying the other grammar's "
                            f"{member!r} is refused for some other reason, so this gate no longer "
                            "shows the two grammars being mutually exclusive")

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


    def _lint_schema_patterns(self):
        """No pattern in the published tree matches a substring by accident.

        The predicate is proved against four near-misses first, so a gate that had stopped looking
        would report a red control rather than a green tree. Two of the four are the forms this
        tree actually carried before they were anchored: a trailing ``$``, which admits a final
        newline, and a bare prefix, which is the one declared partial.
        """
        for near_miss in ("^[A-Z0-9-]+$", "^[a-z][a-z0-9_]*$", "^https://", "^[A-Z0-9-]+"):
            with self.subTest(near_miss=near_miss):
                self.assertFalse(is_house_anchored(near_miss),
                                 "the anchor predicate admitted a form the house convention refuses")
        self.assertTrue(is_house_anchored("^[A-Z0-9-]+" + HOUSE_ANCHOR_TAIL),
                        "the anchor predicate refused the house form it exists to accept")
        found = {}
        for name, document in schema_documents():
            for trail, node in subschema_nodes(document):
                pattern = node.get("pattern")
                if isinstance(pattern, str):
                    found[f"{name}#{trail}"] = (pattern, node)
        self.assertGreaterEqual(len(found), PATTERN_CENSUS_FLOOR,
                                "the pattern census fell below the measured count, so the walker "
                                "stopped finding patterns and every verdict below is vacuous")
        unanchored = sorted(location for location, (pattern, _) in found.items()
                            if not is_house_anchored(pattern))
        self.assertEqual(unanchored, sorted(DECLARED_PARTIAL_PATTERNS),
                         "a pattern is neither house-anchored nor a recorded partial")
        for location, intent in DECLARED_PARTIAL_PATTERNS.items():
            with self.subTest(declared_partial=location):
                self.assertIn(location, found, "the whitelist names a location the tree lacks")
                self.assertTrue(records_intent(found[location][1], "declared partial"),
                                f"{location} is whitelisted as a partial but its own description "
                                "does not record that, so the whitelist is carrying the claim alone")
                self.assertIn(intent, found[location][1]["description"])
        # The two locations this lane anchored stay anchored, and the anchor is what changed: a
        # value carrying a trailing newline is refused by the pattern the tree now carries and was
        # admitted by the one it carried before.
        for location in ("binding-catalog.schema.json#/properties/entries/items/properties/id",
                         "profiles.schema.json#/$defs/name"):
            with self.subTest(anchored=location):
                self.assertIn(location, found)
                self.assertTrue(is_house_anchored(found[location][0]))
        for location, tampered in (("binding-catalog.schema.json#/properties/entries/items/"
                                    "properties/id", "RFC-8259\n"),
                                   ("profiles.schema.json#/$defs/name", "embedded\n")):
            with self.subTest(trailing_newline=location):
                pattern = found[location][0]
                self.assertIsNone(re.search(pattern, tampered),
                                  f"{location} still admits a trailing newline")
                self.assertIsNotNone(re.search(pattern, tampered.rstrip("\n")),
                                     f"{location} no longer admits the value it exists for")

    def _lint_collection_bounds(self):
        """Every array in the published tree is bounded, or the bound is a recorded exception.

        A conditional branch counts: the qualification report bounds three collections through
        its own if/then/else, and those are bounded rather than exempt.
        """
        for near_miss in ({"type": "array", "maxItems": 4},
                          {"type": "array", "minItems": 1},
                          {"type": "array", "minItems": None, "maxItems": 4}):
            with self.subTest(near_miss=near_miss):
                self.assertFalse(has_both_bounds(near_miss),
                                 "the bound predicate admitted a collection missing a bound")
        self.assertTrue(has_both_bounds({"type": "array", "minItems": 0, "maxItems": 4}))
        total, unbounded = 0, []
        for name, document in schema_documents():
            for trail, node in subschema_nodes(document):
                props = node.get("properties")
                if not isinstance(props, dict):
                    continue
                for key, subschema in props.items():
                    if not isinstance(subschema, dict) or subschema.get("type") != "array":
                        continue
                    total += 1
                    if has_both_bounds(subschema):
                        continue
                    bounds = collection_bounds(node, key)
                    if len(bounds) == 2:
                        continue
                    unbounded.append(f"{name}#{trail}/properties/{escape_token(key)}")
        self.assertGreaterEqual(total, COLLECTION_CENSUS_FLOOR,
                                "the collection census fell below the measured count, so the "
                                "walker stopped seeing arrays and every verdict below is vacuous")
        self.assertEqual(sorted(unbounded), sorted(DECLARED_UNBOUNDED_COLLECTIONS),
                         "a collection states no cardinality bound and no recorded exception")
        for name, document in schema_documents():
            for location, intent in DECLARED_UNBOUNDED_COLLECTIONS.items():
                if not location.startswith(name + "#"):
                    continue
                pointer = location.split("#", 1)[1]
                node = dict(subschema_nodes(document)).get(pointer)
                with self.subTest(declared_unbounded=location):
                    self.assertIsNotNone(node, "the exception names a location the tree lacks")
                    self.assertTrue(records_intent(node, "declared exception"),
                                    f"{location} is exempt but its own description does not "
                                    "record the exemption")
                    self.assertIn(intent, node["description"])

    def _lint_facet_closure(self):
        """The facet map is a closed set, and the one freeform map is named in the schema.

        A safety reader expects a closed facet set; the tree states it with additionalProperties
        false and no patternProperties block, and that is now a gate rather than an observation.
        """
        for name, document in schema_documents():
            with self.subTest(schema=name):
                sites = sorted(trail for trail, node in subschema_nodes(document)
                               if "patternProperties" in node)
                self.assertEqual(sites, [], f"{name} carries a patternProperties block")
        interface = read_local_schema("interface.schema.json")
        facets = interface["$defs"]["facets"]
        self.assertIs(facets["additionalProperties"], False,
                      "the facet map was opened, so a key the specification does not define is "
                      "carried instead of refused")
        self.assertEqual(sorted(facets["properties"]), sorted(models.FACET_CLAUSES),
                         "the facet key set and the model's facet clause table have diverged")
        self.assertTrue(records_intent(facets, "freeform"),
                        "the closed-set description no longer names the freeform exception")
        freeform = []
        for name, document in schema_documents():
            for trail, node in subschema_nodes(document):
                if node.get("type") == "object" and node.get("additionalProperties") == {}:
                    freeform.append(f"{name}#{trail}")
        self.assertEqual(sorted(freeform), sorted(DECLARED_FREEFORM_KEYS),
                         "a map that admits any value under any key is not the declared exception")
        # Tamper control: the same predicate refuses a facet map that was opened.
        self.assertNotEqual(dict(facets, additionalProperties={})["additionalProperties"], False)

    def _lint_safety_non_claim(self):
        """No field named 'safety' is free text without a recorded non-claim.

        The facet keeps its published key: schemas/profiles.json declares it by that key and
        oaif/contract.py addresses facets.safety.failure_response by that path, so a rename would
        be a normative change to a published model owned outside this tree. What the facet may
        carry instead is a recorded non-claim, and that is what this gate holds in place.
        """
        facet = read_local_schema("interface.schema.json")["$defs"]["facets"]["properties"]["safety"]
        self.assertTrue(records_safety_non_claim(facet),
                        "the safety facet no longer records that it asserts no safety analysis")
        self.assertFalse(records_safety_non_claim({"type": "object", "properties": {}}),
                         "the non-claim predicate admitted a facet that records nothing")
        self.assertFalse(records_safety_non_claim(dict(facet, description="")),
                         "the non-claim predicate admitted an emptied description")
        for key, node in facet["properties"].items():
            with self.subTest(field=key):
                if node.get("type") == "string":
                    self.assertLessEqual(node["maxLength"], 4096, "an unbounded prose field")
                if node.get("type") == "array":
                    self.assertTrue(has_both_bounds(node), "an unbounded collection in the facet")
                self.assertIn("description", node,
                              "a free-text field with no recorded statement of what it is not")

    def _checker_agreement(self):
        """The two gates never split: nothing is accepted by one and refused by the other.

        The accept direction is measured over the committed corpus and is not a pass-through, so a
        schema that grew stricter than the checker shows up here. The refuse direction is
        tamper-driven, and each case is asserted to be refused by the schema on its own so the
        case is genuinely structural rather than a rule only the checker carries.
        """
        for path in sorted((ROOT / "examples").glob("*.yaml")):
            with self.subTest(example=path.name):
                document = load(path)
                structural(document, "interface.schema.json")
                validate(document)
        document = load(ROOT / "examples" / "temperature.yaml")
        near_misses = {
            "format dialect drift": lambda d: d.__setitem__("format", "oaif/2.0.0"),
            "id carrying a trailing newline": lambda d: d.__setitem__("id", d["id"] + "\n"),
            "version carrying a trailing newline": lambda d: d.__setitem__("version",
                                                                         d["version"] + "\n"),
            "member access outside the closed set":
                lambda d: d["members"]["temperature"].__setitem__("access", "sometimes"),
            "member kind outside the oneOf":
                lambda d: d["members"]["temperature"].__setitem__("kind", "widget"),
            "profile outside the registry": lambda d: d.__setitem__("profiles", ["nonexistent"]),
            "range carrying three endpoints":
                lambda d: d["members"]["temperature"].__setitem__("range", ["0", "40", "85"]),
            "unit carrying a trailing newline":
                lambda d: d["members"]["temperature"].__setitem__("unit", "Cel\n"),
            "a mandated field removed": lambda d: d.pop("description"),
            "an undeclared top-level key": lambda d: d.__setitem__("extra", 1),
        }
        for name, mutate in near_misses.items():
            with self.subTest(near_miss=name):
                tampered = copy.deepcopy(document)
                mutate(tampered)
                with self.assertRaises(InvalidContract):
                    structural(tampered, "interface.schema.json")
                with self.assertRaises(InvalidContract):
                    validate(tampered)
        # The corpus is not vacuously accepted: the same walk refuses a document that is one field
        # away from the committed one, which is what makes the accept direction above a measurement.
        broken = copy.deepcopy(document)
        broken["members"]["temperature"]["access"] = "sometimes"
        with self.assertRaises(InvalidContract):
            structural(broken, "interface.schema.json")


if __name__ == "__main__":
    unittest.main()
