"""Fail-closed wire-plan refusals and bounded bit-exact slice interchange.

This is the wire half of the candidate evidence split. Every check here is offline: no peer
process, socket, or external codec is started, so the suite measures only what the reference
checker itself pins and refuses. Cross-implementation peer bytes and the actual localhost
exchanges stay the claim of ``tests/test_wire_interop.py``; model-syntax and native-ABI
exercise are separate registries with separate evidence, and this file neither imports them
nor borrows their counts. Nothing recorded here is product acceptance: each plan is one
member of one contract under one declared encoding, reviewed only.
"""
import copy
import json
import unittest

from oaif import wire
from oaif.artifacts import REVIEW_VALUE_FORMAT
from oaif.contract import (PRIMITIVES, ROOT, InvalidContract, canonical, check_range,
                           digest, load, validate)

PLAN_SCHEMA = ROOT / "schemas" / "wire-plan.schema.json"
INTERFACE_SCHEMA = ROOT / "schemas" / "interface.schema.json"
CATALOG = ROOT / "bindings" / "catalog.json"
CONTRACT_EXAMPLE = ROOT / "examples" / "bindings" / "observation.yaml"
PLAN_FIELDS = {"format", "profile", "profile_version", "contract", "member", "technology", "scope"}
CATALOG_FIELDS = {"id", "name", "layer", "regions", "reference", "state", "profile",
                  "profile_version", "scope", "qualification", "qualification_state",
                  "exercise_kind", "evidence_basis"}
MQTT_TOPIC_PREFIX = "oaif/synthetic/"
# The edges of the one primitive the slice carries, plus every width at which a declared
# integer representation changes form. All of them are computed from the derived type bound,
# so widening or narrowing the closed-set domain moves this set with it.
DOMAIN = [0, 1, 23, 24, 127, 128, 255, 256, 65535, 65536, 1 << 24, (1 << 31) - 1, 1 << 31,
          wire.MAX_U32 >> 1, (wire.MAX_U32 >> 1) + 1, wire.MAX_U32 - 1, wire.MAX_U32]
# The closed member-kind vocabulary is owned by the interface schema, so each kind the wire
# slice does not select needs its own minimal conformant declaration to be refused for the
# right reason (member selection) and not a schema failure.
KIND_FIXTURES = {
    "operation": {"kind": "operation", "input": "uint32", "output": "uint32",
                  "execution": "sync", "effect": "read_only", "errors": {}},
    "action": {"kind": "action", "input": "uint32", "output": "uint32", "feedback": "uint32",
               "effect": "read_only", "errors": {}},
    "stream": {"kind": "stream", "type": "uint32"},
}
DELIVERY_FACET = {"delivery": {"reliability": "best_effort", "ordering": "per_source",
                               "queue_depth": 4, "history": 0, "overflow": "drop_newest",
                               "deduplication": "none"}}
TRUST_FACET = {"trust": {"identity": "local", "policy_ref": "urn:oaif:policy:we-review",
                         "integrity": True, "confidentiality": False, "audit": False,
                         "revocation": "not_applicable"}}
RESOURCE_FACET = {"resource": {"max_payload_bytes": 16, "max_memory_bytes": 4096,
                               "max_concurrency": 1, "allocation": "static"}}
MANDATORY_EXTENSION = {"org.example.we_note": {
    "specification": {"uri": "urn:oaif:we:spec", "version": "1.0", "sha256": "0" * 64},
    "scope": "all members"}}


class WireEncoding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = load(CONTRACT_EXAMPLE)
        cls.schema = json.loads(PLAN_SCHEMA.read_text(encoding="utf-8"))
        cls.interface = json.loads(INTERFACE_SCHEMA.read_text(encoding="utf-8"))
        cls.catalog = load(CATALOG)

    def member_for(self, profile):
        """The member the registry's own scope says this profile exercises."""
        return "observed" if wire.PROFILES[profile][0] == "event" else "count"

    def plan(self, profile, doc=None, member=None):
        return wire.plan(self.doc if doc is None else doc,
                         self.member_for(profile) if member is None else member, profile)

    def context(self, profile):
        return {"event_id": "we-occurrence-1"} if profile == "cloudevents_u32" else {}

    def refused(self, call, *args, where=None, phrase=None, **kwargs):
        """Assert the call fails closed and name the guard that fired."""
        with self.assertRaises(InvalidContract) as caught:
            call(*args, **kwargs)
        text = str(caught.exception)
        if where is not None:
            self.assertTrue(text.startswith(where + ": "), f"unexpected guard: {text!r}")
        if phrase is not None:
            self.assertIn(phrase, text)
        return text

    def restore(self, name, value):
        """Patch one module-level derived value for the duration of the test only."""
        original = getattr(wire, name)
        self.addCleanup(setattr, wire, name, original)
        setattr(wire, name, value)
        return original

    def patch(self, **values):
        """Patch several derived values together and restore all of them once."""
        originals = {name: getattr(wire, name) for name in values}

        def undo():
            for name, value in originals.items():
                setattr(wire, name, value)

        self.addCleanup(undo)
        for name, value in values.items():
            setattr(wire, name, value)

    # --- OAIF2-037: what the plan pins and the whole refusal surface --------------------

    def test_we_refuses_profile_outside_the_registry(self):
        for bad in ("yaml_u32", "json_u64", "JSON_U32", " json_u32", "json_u32 ", "",
                    "json-u32", None, 1, 0.5, True, [], ["json_u32"], {}, object(),
                    frozenset(["json_u32"])):
            with self.subTest(profile=bad):
                self.refused(wire.plan, self.doc, "count", bad, where="profile",
                             phrase="unknown or unimplemented wire profile")
        for profile in sorted(wire.PROFILES):
            with self.subTest(profile=profile):
                self.assertEqual(self.plan(profile)["profile"], profile)

    def test_we_refuses_registry_profile_without_a_declared_encoding(self):
        # The registry and this slice's plan schema declare the same encoding set. A profile
        # in one and not the other is drift, and drift is refused rather than encoded.
        self.assertEqual(set(wire.DECLARED_ENCODINGS), set(wire.PROFILES))
        self.assertEqual(sorted(self.schema["properties"]["profile"]["enum"]),
                         sorted(wire.PROFILES))
        self.restore("DECLARED_ENCODINGS", frozenset(set(wire.PROFILES) - {"cbor_u32"}))
        self.refused(wire.plan, self.doc, "count", "cbor_u32", where="profile",
                     phrase="profile encoding is not declared in wire-plan.schema.json")
        # The other direction is drift too: an encoding this schema advertises but the slice
        # does not implement, or a declaration this schema stops making, is refused at reading.
        original = wire.read_local_schema
        self.addCleanup(setattr, wire, "read_local_schema", original)
        for label, mutate in (
                ("unimplemented_encoding", lambda s: s["properties"]["profile"]["enum"].append(
                    "org.example.we_unimplemented_u32")),
                ("undeclared_encoding", lambda s: s["properties"]["profile"]["enum"].remove("cbor_u32")),
                ("no_profile_enum", lambda s: s["properties"]["profile"].pop("enum"))):
            schema = copy.deepcopy(self.schema)
            mutate(schema)
            wire.read_local_schema = lambda name, schema=schema: (
                schema if name == "wire-plan.schema.json" else original(name))
            with self.subTest(declaration=label):
                self.refused(wire.declared_encodings,
                             where="schema" if label == "no_profile_enum" else "profile")
        wire.read_local_schema = original
        self.assertEqual(sorted(wire.declared_encodings()), sorted(wire.PROFILES))
        registry = dict(wire.PROFILES)

        def restore_registry():
            wire.PROFILES.clear()
            wire.PROFILES.update(registry)

        self.addCleanup(restore_registry)
        wire.PROFILES["org.example.we_drift_u32"] = ("data", "Derivation drift probe only")
        self.refused(wire.declared_encodings, where="profile",
                     phrase="registry profile has no declared encoding in wire-plan.schema.json")
        self.refused(wire.plan, self.doc, "count", "org.example.we_drift_u32", where="profile",
                     phrase="profile encoding is not declared")

    def test_we_refuses_member_type_outside_the_closed_set(self):
        # The accepted type is a member of the closed primitive set, and exactly that member.
        self.assertIn(wire.WIRE_TYPE, PRIMITIVES)
        accepted = []
        for name in sorted(PRIMITIVES):
            doc = copy.deepcopy(self.doc)
            doc["members"]["count"]["type"] = name
            validate(doc)  # the fixture must stay conformant, never fail for the wrong reason
            try:
                wire.plan(doc, "count", "json_u32")
                accepted.append(name)
            except InvalidContract as exc:
                self.assertTrue(str(exc).startswith("member: "), str(exc))
                self.assertIn(wire.WIRE_TYPE, str(exc))
        self.assertEqual(accepted, [wire.WIRE_TYPE],
                         "the slice must admit exactly the primitive it declares")
        # A named type is refused even when its domain is the declared one: the slice pins the
        # primitive identity, not an equivalent range, and it declares no aggregate, text,
        # nullable or wrapper representation.
        for kind, extra in (("scalar", {"base": "uint32"}), ("nullable", {"value": "uint32"}),
                            ("record", {"fields": {"v": {"type": "uint32", "required": True}}}),
                            ("array", {"items": "uint32", "length": 2}),
                            ("text", {"max_bytes": 8})):
            doc = copy.deepcopy(self.doc)
            doc["types"] = {"WeReading": dict({"kind": kind}, **extra)}
            doc["members"]["count"]["type"] = "WeReading"
            validate(doc)
            with self.subTest(named_type=kind):
                self.refused(wire.plan, doc, "count", "json_u32", where="member",
                             phrase=f"wire slice implements only {wire.WIRE_TYPE} observations")

    def test_we_refuses_member_kind_outside_the_wire_selection(self):
        kinds = [variant["properties"]["kind"]["const"]
                 for variant in self.interface["$defs"]["member"]["oneOf"]]
        # The vocabulary is read from the interface schema, not copied into the slice: the
        # module constant and the schema are the same set, and the slice narrows it.
        self.assertEqual(set(wire.MEMBER_KINDS), set(kinds),
                         "the slice restates the member-kind vocabulary instead of reading it")
        self.assertEqual(wire.WIRE_KINDS, tuple(wire.WIRE_KIND_SELECTION))
        self.assertEqual(set(wire.WIRE_KINDS) - set(kinds), set(),
                         "the slice selects member kinds the closed set does not declare")
        self.assertTrue(set(kinds) - set(wire.WIRE_KINDS),
                        "the wire selection must stay narrower than the closed kind set")
        for kind in sorted(set(KIND_FIXTURES) & set(kinds) - set(wire.WIRE_KINDS)):
            doc = copy.deepcopy(self.doc)
            doc["members"] = {"weMember": copy.deepcopy(KIND_FIXTURES[kind])}
            if kind == "action":
                doc["facets"] = copy.deepcopy(DELIVERY_FACET)
            validate(doc)
            with self.subTest(kind=kind):
                self.refused(wire.plan, doc, "weMember", "json_u32", where="member",
                             phrase="wire slice carries only property/event members")
        # A vocabulary the slice can no longer be drawn from is refused at derivation.
        original = wire.read_local_schema
        self.addCleanup(setattr, wire, "read_local_schema", original)
        for label, phrase, mutate in (
                ("without_event", "selects member kinds interface.schema.json does not declare",
                 lambda i: i["$defs"]["member"].update(
                     oneOf=[v for v in i["$defs"]["member"]["oneOf"]
                            if v["properties"]["kind"]["const"] != "event"])),
                ("property_only", "selects member kinds interface.schema.json does not declare",
                 lambda i: i["$defs"]["member"].update(
                     oneOf=[v for v in i["$defs"]["member"]["oneOf"]
                            if v["properties"]["kind"]["const"] == "property"])),
                ("empty", "declares an empty member-kind vocabulary",
                 lambda i: i["$defs"]["member"].update(oneOf=[])),
                ("no_member_definition", "declares no closed member-kind vocabulary",
                 lambda i: i["$defs"].pop("member")),
                ("no_one_of", "declares no closed member-kind vocabulary",
                 lambda i: i["$defs"]["member"].pop("oneOf")),
                ("kind_unpinned", "declares no closed member-kind vocabulary",
                 lambda i: i["$defs"]["member"]["oneOf"][0]["properties"].pop("kind"))):
            drifted = copy.deepcopy(self.interface)
            mutate(drifted)
            wire.read_local_schema = (lambda name, drifted=drifted:
                                      drifted if name == "interface.schema.json" else original(name))
            with self.subTest(vocabulary=label):
                # Every drift leaves the slice's own selection unjustified, at derivation.
                self.refused(wire.wire_member_kinds, where="schema", phrase=phrase)
                try:
                    vocabulary = wire.declared_member_kinds()
                except InvalidContract as exc:
                    self.assertIn(phrase, str(exc))
                else:
                    self.assertTrue(set(vocabulary) < set(kinds),
                                    "a vocabulary the slice no longer narrows slipped through")
        wire.read_local_schema = original
        self.assertEqual(wire.wire_member_kinds(), ("property", "event"))

    def test_we_profile_scope_selects_the_member_kind(self):
        self.assertEqual({scope for scope, _ in wire.PROFILES.values()}, {"data", "read", "event"},
                         "the registry declares a scope vocabulary this suite no longer covers")
        for profile in sorted(wire.PROFILES):
            scope = wire.PROFILES[profile][0]
            with self.subTest(profile=profile):
                pinned = self.plan(profile)
                self.assertEqual(pinned["scope"], "ONE_MEMBER_REVIEW_ONLY")
                self.assertEqual(pinned["technology"], wire.PROFILES[profile][1])
                if scope == "read":
                    self.refused(wire.plan, self.doc, "observed", profile, where="member",
                                 phrase="requires read-only property")
                elif scope == "event":
                    self.refused(wire.plan, self.doc, "count", profile, where="member",
                                 phrase="requires event")
                else:
                    # A data-scope profile carries either member form, still exactly one.
                    self.assertEqual(self.plan(profile, member="count")["member"], "count")
                    self.assertEqual(self.plan(profile, member="observed")["member"], "observed")

    def test_we_refuses_writable_property_and_unknown_member(self):
        doc = copy.deepcopy(self.doc)
        doc["members"]["count"] = {"kind": "property", "type": "uint32", "access": "read"}
        doc["facets"] = copy.deepcopy(TRUST_FACET)
        # The contract must be conformant before the wire refusal is interesting, and an
        # effectful member requires an attributable audit trail (oaif/contract.py:701).
        doc["facets"]["trust"]["audit"] = True
        validate(doc)  # a conformant contract whose property the wire slice must not exercise
        # Owner fork F-7 narrowed property access to const "read" and removed the non-read guard
        # this test exercised: plan() validates first, so a writable property is refused outright.
        for access in ("write", "readwrite"):
            writable = copy.deepcopy(doc)
            writable["members"]["count"]["access"] = access
            with self.subTest(access=access):
                self.refused(wire.plan, writable, "count", "json_u32",
                             phrase="access: 'read' was expected")
        for member in ("nope", "", "count ", "Count", "count2", None, 1, True, ["count"], {},
                       object()):
            with self.subTest(member=member):
                self.refused(wire.plan, self.doc, member, "json_u32", where="member",
                             phrase="unknown member")
        # A contract with no event member cannot pin an event profile at all.
        stripped = copy.deepcopy(self.doc)
        del stripped["members"]["observed"]
        validate(stripped)
        self.refused(wire.plan, stripped, "count", "cloudevents_u32", where="member",
                     phrase="requires event")

    def test_we_refuses_contract_declaring_profiles_or_facets(self):
        for label, facets in (("trust", TRUST_FACET), ("resource", RESOURCE_FACET)):
            doc = copy.deepcopy(self.doc)
            doc["facets"] = copy.deepcopy(facets)
            validate(doc)
            with self.subTest(facets=label):
                self.refused(wire.plan, doc, "count", "json_u32", where="contract",
                             phrase="wire exercise does not assess specialized facets")
        doc = copy.deepcopy(self.doc)
        doc["profiles"] = ["embedded"]
        doc["facets"] = {**RESOURCE_FACET, **TRUST_FACET}
        validate(doc)
        self.refused(wire.plan, doc, "count", "json_u32", where="contract",
                     phrase="wire exercise does not assess specialized facets")
        # A profile declaration cannot exist without facets, so the plan guard always reaches
        # the same clause; the refusal below comes from the contract checker, not the slice.
        bare = copy.deepcopy(self.doc)
        bare["profiles"] = ["secure"]
        self.refused(wire.plan, bare, "count", "json_u32", where="profiles.secure",
                     phrase="missing facet")
        # An informational extension stays readable: the refusal is about mandatory semantics,
        # never about discarding data the contract declares.
        informational = copy.deepcopy(self.doc)
        informational["extensions"] = {"org.example.we_note": {"note": "kept verbatim"}}
        validate(informational)
        self.assertEqual(wire.plan(informational, "count", "cbor_u32")["technology"], "RFC 8949")
        # A mandatory extension is refused before the slice is consulted, and the reason names
        # the unsupported extension rather than a wire limit.
        mandatory = copy.deepcopy(informational)
        mandatory["required_extensions"] = copy.deepcopy(MANDATORY_EXTENSION)
        self.refused(wire.plan, mandatory, "count", "json_u32", where="required_extensions",
                     phrase="UNSUPPORTED_REQUIRED_EXTENSION")

    def test_we_pins_exactly_one_member_per_plan(self):
        doc = copy.deepcopy(self.doc)
        doc["members"] = {"a": {"kind": "property", "type": "uint32", "access": "read"},
                          "b": {"kind": "property", "type": "uint32", "access": "read"},
                          "c": {"kind": "event", "type": "uint32"}}
        validate(doc)  # a conformant multi-member contract: the plan still names one member
        pinned = wire.plan(doc, "b", "json_u32")
        self.assertEqual(set(pinned), PLAN_FIELDS)
        self.assertEqual(pinned["member"], "b")
        self.assertEqual(pinned["format"], "oaif.wire-plan/" + wire.PROFILE_VERSION)
        self.assertEqual(self.schema["properties"]["format"]["const"], pinned["format"])
        self.assertEqual(pinned["profile_version"], wire.PROFILE_VERSION)
        self.assertEqual(pinned["contract"], {"id": doc["id"], "version": doc["version"],
                                              "sha256": digest(doc)})
        for extra in ({"members": ["a", "b"]}, {"members": {"a": "b"}}, {"member_list": ["a"]},
                      {"member": ["a", "b"]}, {"member": {"name": "b"}}, {"member": 2},
                      {"member": "b b"}, {"member": None}, {"note": "two members"},
                      {"scope": "ANY_MEMBER"}, {"format": "oaif.wire-plan/1.0.0"},
                      {"profile_version": "1.0.0"}, {"technology": ""}, {"contract": {}},
                      {"profile": "json_u64"}):
            candidate = dict(pinned, **extra)
            with self.subTest(plan=sorted(extra)):
                self.refused(wire.check_plan, doc, candidate)
                self.refused(wire.encode, doc, candidate, "1")
                self.refused(wire.decode, doc, candidate, b"1")

    def test_we_refuses_plan_identity_drift(self):
        pinned = self.plan("protobuf_u32")
        self.assertEqual(wire.check_plan(self.doc, pinned), pinned)
        mutated = copy.deepcopy(self.doc)
        mutated["description"] = "Same declared interface, different bytes."
        self.assertEqual(mutated["id"], self.doc["id"])
        self.assertNotEqual(digest(mutated), digest(self.doc))
        for call, args in ((wire.check_plan, (mutated, pinned)),
                           (wire.encode, (mutated, pinned, "1")),
                           (wire.decode, (mutated, pinned, b"\x08\x01"))):
            with self.subTest(call=call.__name__):
                self.refused(call, *args, where="plan",
                             phrase="plan differs from exact supported profile and contract identity")
        for key, bad in (("sha256", "0" * 64), ("id", "org.example.we_other"), ("version", "9.9.9")):
            edited = copy.deepcopy(pinned)
            edited["contract"][key] = bad
            with self.subTest(pin=key):
                self.refused(wire.check_plan, self.doc, edited, where="plan")
        for field, bad in (("technology", "RFC 8259"), ("profile", "json_u32"),
                           ("scope", "ONE_MEMBER_REVIEW_ONLY ")):
            edited = dict(pinned)
            edited[field] = bad
            with self.subTest(field=field):
                self.refused(wire.check_plan, self.doc, edited)
        # ``oaif/__main__.py`` round-trips the pin through JSON, so a re-serialised plan is
        # accepted only while it stays identical to the derived one.
        self.assertEqual(wire.check_plan(self.doc, json.loads(json.dumps(pinned))), pinned)

    def test_we_refuses_event_occurrence_id_outside_the_context(self):
        ce = self.plan("cloudevents_u32")
        self.refused(wire.encode, self.doc, ce, "1", where="event_id",
                     phrase="need explicit bounded event occurrence ID")
        bounded = "x" * wire.BOUNDS["event_id_max_length"]
        self.assertEqual(wire.EVENT_ID.pattern,
                         "[A-Za-z0-9_.-]{1,%d}\\Z" % wire.BOUNDS["event_id_max_length"])
        for bad in ("", " ", "bad id", "bad/id", "bad\\id", bounded + "x", "y" * 200, None, 1,
                    True, ["e"], {}):
            with self.subTest(event_id=bad):
                self.refused(wire.encode, self.doc, ce, "1", event_id=bad, where="event_id")
        decoded = wire.decode(self.doc, ce, wire.encode(self.doc, ce, "7", event_id=bounded))
        self.assertEqual(decoded["event_id"], bounded)
        # The bound is a received-payload check too, not only a producer-side one.
        obj = json.loads(wire.encode(self.doc, ce, "7", event_id=bounded))
        for bad in ("bad id", "y" * 81, ""):
            tampered = json.dumps(dict(obj, id=bad), separators=(",", ":")).encode()
            with self.subTest(received_id=bad):
                self.refused(wire.decode, self.doc, ce, tampered, where="event_id")
        for profile in sorted(set(wire.PROFILES) - {"cloudevents_u32"}):
            with self.subTest(profile=profile):
                self.refused(wire.encode, self.doc, self.plan(profile), "1",
                             event_id="we-occurrence-1", where="event_id",
                             phrase="only CloudEvents carries an event ID")
                self.assertEqual(set(wire.decode(self.doc, self.plan(profile),
                                                 self.produce(profile))), {"document"})
        # MQTT is the other event-scoped profile and carries no occurrence identity at all.
        self.assertTrue(all(wire.PROFILES[p][1].startswith("MQTT") for p in wire.PROFILES
                            if wire.PROFILES[p][0] == "event" and p != "cloudevents_u32"))

    def test_we_refuses_value_outside_the_slice_domain(self):
        p = self.plan("protobuf_u32")
        for bad in ("-1", "-0", "4294967296", str(wire.MAX_U32 + 1), "9" * 20, "01", "1.5",
                    "1e3", "+1", "", " ", " 1", "1 ", "0x1", "1_0", "1.", ".1", "true", "null",
                    True, False, None, [], {}, "0" * 30):
            with self.subTest(value=repr(bad)):
                self.refused(wire.encode, self.doc, p, bad, where="$.value")
        # A bare JSON number token never reaches the domain guard: the review-value
        # representation forbids it structurally first (schemas/value.schema.json), so the
        # refusal is the structural one. Both paths are refused; only the guard differs.
        for bad in (1, 0):
            with self.subTest(value=repr(bad)):
                self.refused(wire.encode, self.doc, p, bad, where="value",
                             phrase="is not of type")
        for bad in (1.0, b"1"):
            with self.subTest(value=repr(bad)):
                self.refused(wire.encode, self.doc, p, bad, where="source",
                             phrase="unsupported structural value")
        self.assertEqual(wire.encode(self.doc, p, "0"), b"\x08\x00")
        self.assertEqual(wire.encode(self.doc, p, str(wire.MAX_U32)), b"\x08" + b"\xff\xff\xff\xff\x0f")
        for blob in (b"\x08\x80\x80\x80\x80\x10", b"\x08\x01\x08\x01", b"\x10\x01", b"\x08",
                     b"\x08\x80\x00", b"\x08" + b"\x80" * 5 + b"\x01", b""):
            with self.subTest(blob=blob.hex()):
                self.refused(wire.decode, self.doc, p, blob, where="wire")

    def test_we_primitive_bound_is_derived_from_the_closed_type_set(self):
        # The slice's numeric domain is the primitive set's own, computed and not restated.
        self.assertEqual(wire.MAX_U32, wire.primitive_maximum(wire.WIRE_TYPE))
        self.assertEqual(wire.MAX_U32, (1 << 32) - 1)
        self.assertEqual(check_range(["0", str(wire.MAX_U32)], wire.WIRE_TYPE, "we"),
                         (0, wire.MAX_U32))
        self.refused(check_range, ["0", str(wire.MAX_U32 + 1)], wire.WIRE_TYPE, "we",
                     where="we", phrase="range not representable by uint32")
        for width, name in ((8, "uint8"), (16, "uint16"), (64, "uint64")):
            self.assertEqual(wire.primitive_maximum(name), (1 << width) - 1)
        for bad in ("int32", "uint", "UINT32", "uint3", "uint08", "uint128", "decimal", "bool",
                    "unit", "not-a-type", None, 1, ["uint32"]):
            with self.subTest(type=bad):
                self.refused(wire.primitive_maximum, bad, where="type",
                             phrase="is not an unsigned primitive of the closed type set")
        # decode refuses an out-of-domain observation even when a producer wrote it faithfully.
        ce = self.plan("cloudevents_u32")
        obj = json.loads(wire.encode(self.doc, ce, "7", event_id="we-1"))
        for data, phrase in ((wire.MAX_U32 + 1, "uint32 out of range"), (-1, "uint32 out of range"),
                             (None, "uint32 out of range"), (True, "uint32 out of range"),
                             ("7", "uint32 out of range"), (1.5, "non-integer JSON number"),
                             (7.0, "non-integer JSON number")):
            tampered = json.dumps(dict(obj, data=data), separators=(",", ":")).encode()
            with self.subTest(data=repr(data)):
                self.refused(wire.decode, self.doc, ce, tampered, where="wire", phrase=phrase)

    # --- OAIF2-038: declared bounds, context variation, bit-exact round trips ------------

    def test_we_slice_bounds_are_derived_from_the_plan_schema(self):
        declared = self.schema["$defs"]["slice_bounds"]["properties"]
        for key in ("payload_min_octets", "payload_max_octets", "event_id_max_length",
                    "member_max_length"):
            self.assertEqual(wire.BOUNDS[key], declared[key]["const"], key)
        self.assertEqual(wire.FIXED_WIDTH_OCTETS,
                         {k: v["const"] for k, v in declared["fixed_width_octets"]["properties"].items()})
        self.assertEqual(wire.MAX_WIDTH_OCTETS,
                         {k: v["const"] for k, v in declared["max_width_octets"]["properties"].items()})
        self.assertEqual(wire.BOUNDS["member_max_length"],
                         self.schema["properties"]["member"]["maxLength"])
        # The three declared width maps partition the registry: exactly one width basis each.
        framed = {k: v["const"] for k, v in
                  declared["octet_bounded_profiles"]["properties"].items()}
        self.assertEqual(wire.FRAMED_WIDTH_PROFILES, framed)
        self.assertEqual(set(wire.FRAMED_WIDTH_PROFILES) | set(wire.FIXED_WIDTH_OCTETS)
                         | set(wire.MAX_WIDTH_OCTETS), set(wire.PROFILES))
        self.assertEqual(set(wire.FIXED_WIDTH_OCTETS) & set(wire.MAX_WIDTH_OCTETS), set())
        self.assertEqual(set(wire.FRAMED_WIDTH_PROFILES) & (set(wire.FIXED_WIDTH_OCTETS)
                                                            | set(wire.MAX_WIDTH_OCTETS)), set())
        self.assertTrue(all(isinstance(basis, str) and basis.strip()
                            for basis in wire.FRAMED_WIDTH_PROFILES.values()))
        # A declared fixed width is a check in both directions, never a documentation value.
        for profile in sorted(wire.FIXED_WIDTH_OCTETS):
            p = self.plan(profile)
            blob = wire.encode(self.doc, p, str(wire.MAX_U32))
            with self.subTest(profile=profile):
                self.assertEqual(len(blob), wire.FIXED_WIDTH_OCTETS[profile])
                self.refused(wire.decode, self.doc, p, blob + b"\x00", where="wire")
                self.refused(wire.decode, self.doc, p, blob[:-1], where="wire")
        # The declared width of a variable representation binds the payload both ways, and the
        # declared fixed width binds it too: a bound in this schema is a check, not prose.
        self.patch(MAX_WIDTH_OCTETS=dict(wire.MAX_WIDTH_OCTETS, json_u32=3),
                   FIXED_WIDTH_OCTETS=dict(wire.FIXED_WIDTH_OCTETS, xml_u32=7))
        p = self.plan("json_u32")
        self.assertEqual(len(wire.encode(self.doc, p, "999")), 3)
        self.refused(wire.encode, self.doc, p, str(wire.MAX_U32), where="wire",
                     phrase="exceeds its declared 3-octet representation width")
        self.refused(wire.decode, self.doc, p, str(wire.MAX_U32).encode(), where="wire",
                     phrase="exceeds its declared 3-octet representation width")
        self.refused(wire.encode, self.doc, self.plan("xml_u32"), "0", where="wire",
                     phrase="xml_u32 is a fixed 7-octet representation")
        # Removing, duplicating, blanking or inverting a declared bound breaks the slice at
        # derivation, not silently. Each case names the guard that has to fire.
        original = wire.read_local_schema
        self.addCleanup(setattr, wire, "read_local_schema", original)

        def limits(schema):
            return schema["$defs"]["slice_bounds"]["properties"]

        for phrase, mutate in (
                ("declares no slice bound",
                 lambda s: limits(s).pop("payload_max_octets")),
                ("declares no slice bound",
                 lambda s: limits(s).pop("member_max_length")),
                ("declares no slice bound",
                 lambda s: limits(s).pop("fixed_width_octets")),
                ("declares no slice bound",
                 lambda s: limits(s).pop("octet_bounded_profiles")),
                ("declares an inverted or empty payload bound",
                 lambda s: limits(s)["payload_min_octets"].update(const=3000)),
                ("declares no representation width basis for: tcp_u32_be",
                 lambda s: limits(s)["fixed_width_octets"]["properties"].pop("tcp_u32_be")),
                ("declares no representation width basis for: cbor_u32",
                 lambda s: limits(s)["max_width_octets"]["properties"].pop("cbor_u32")),
                # A framed profile left out of the third map has no width basis at all.
                ("declares no representation width basis for: json_u32",
                 lambda s: limits(s)["octet_bounded_profiles"]["properties"].pop("json_u32")),
                ("bounds the unknown wire profile",
                 lambda s: limits(s)["fixed_width_octets"]["properties"].update(weNope={"const": 4})),
                ("bounds the unknown wire profile",
                 lambda s: limits(s)["octet_bounded_profiles"]["properties"].update(weNope={"const": "x"})),
                ("bounds the unknown wire profile",
                 lambda s: limits(s)["max_width_octets"]["properties"].update(weNope={"const": 8})),
                # A profile in two width maps has two bases, whichever pair of maps it lands in.
                ("gives a width basis twice",
                 lambda s: limits(s)["max_width_octets"]["properties"].update(tcp_u32_be={"const": 8})),
                # A framed profile that also carries a fixed or capped width is two bases.
                ("gives a width basis twice",
                 lambda s: limits(s)["octet_bounded_profiles"]["properties"].update(tcp_u32_be={"const": "x"})),
                ("declares no fixed width",
                 lambda s: limits(s)["fixed_width_octets"]["properties"]["tcp_u32_be"].update(const=0)),
                ("declares no width cap",
                 lambda s: limits(s)["max_width_octets"]["properties"]["cbor_u32"].update(const=0)),
                ("declares no width basis",
                 lambda s: limits(s)["octet_bounded_profiles"]["properties"]["xml_u32"].update(const=""))):
            schema = copy.deepcopy(self.schema)
            mutate(schema)
            wire.read_local_schema = lambda name: schema
            with self.subTest(bound=phrase):
                self.refused(wire.declared_slice_bounds, where="schema", phrase=phrase)
        wire.read_local_schema = original
        self.assertEqual(wire.declared_slice_bounds()[0], wire.BOUNDS)

    def test_we_round_trips_every_declared_profile_across_the_domain(self):
        for profile in sorted(wire.PROFILES):
            p = self.plan(profile)
            for n in DOMAIN:
                with self.subTest(profile=profile, value=n):
                    blob = wire.encode(self.doc, p, str(n), **self.context(profile))
                    result = wire.decode(self.doc, p, blob)
                    self.assertEqual(result["document"],
                                     {"format": REVIEW_VALUE_FORMAT, "member": p["member"],
                                      "value": str(n)})
                    # Bit-exact in the other direction as well: the same value, the same bytes.
                    self.assertEqual(wire.encode(self.doc, p, result["document"]["value"],
                                                 **self.context(profile)), blob)
                    self.assertGreaterEqual(len(blob), wire.PAYLOAD_MIN_OCTETS)
                    self.assertLessEqual(len(blob), wire.PAYLOAD_MAX_OCTETS)
                    if profile in wire.FIXED_WIDTH_OCTETS:
                        self.assertEqual(len(blob), wire.FIXED_WIDTH_OCTETS[profile])
                    if profile in wire.MAX_WIDTH_OCTETS:
                        self.assertLessEqual(len(blob), wire.MAX_WIDTH_OCTETS[profile])

    def test_we_every_registry_profile_declares_a_producer_and_a_consumer(self):
        # Coverage is pinned by identity against the registry, not by a count of profiles: a
        # registry entry without an encoder or decoder is named, and stays unfixed.
        producing, consuming = set(), set()
        for profile in sorted(wire.PROFILES):
            p = self.plan(profile)
            blob = wire.encode(self.doc, p, "65536", **self.context(profile))
            producing.add(profile)
            if wire.decode(self.doc, p, blob)["document"]["value"] == "65536":
                consuming.add(profile)
        self.assertEqual(producing, set(wire.PROFILES),
                         "a registry profile has no encoder: " + ", ".join(sorted(set(wire.PROFILES) - producing)))
        self.assertEqual(consuming, set(wire.PROFILES),
                         "a registry profile has no decoder: " + ", ".join(sorted(set(wire.PROFILES) - consuming)))
        self.assertEqual(producing, set(self.schema["properties"]["profile"]["enum"]))

    def test_we_endianness_is_a_declared_context(self):
        n = 0x12345678
        le, be, udp = (self.plan(profile) for profile in
                       ("can_payload_u32_le", "tcp_u32_be", "udp_u32_be"))
        little = wire.encode(self.doc, le, str(n))
        big = wire.encode(self.doc, be, str(n))
        self.assertEqual(little.hex(), "78563412")
        self.assertEqual(big.hex(), "12345678")
        self.assertEqual(little, bytes(reversed(big)))
        # The two big-endian profiles are the same representation over different transports.
        self.assertEqual(wire.encode(self.doc, udp, str(n)), big)
        # Octets are never interchangeable: the same bytes are a different observation, and
        # each profile reads back its own declared context.
        swapped = wire.decode(self.doc, le, big)["document"]["value"]
        self.assertEqual(int(swapped), int.from_bytes(big, "little"))
        self.assertNotEqual(swapped, str(n))
        self.assertEqual(wire.decode(self.doc, be, little)["document"]["value"],
                         str(int.from_bytes(little, "big")))
        for width in (0, 3, 5, 6):
            blob = b"\x00" * width
            with self.subTest(width=width):
                for p in (le, be, udp):
                    self.refused(wire.decode, self.doc, p, blob, where="wire")

    def test_we_event_field_order_is_not_semantic_and_producer_bytes_are_canonical(self):
        ce = self.plan("cloudevents_u32")
        produced = wire.encode(self.doc, ce, "305419896", event_id="we-occurrence-1")
        obj = json.loads(produced)
        self.assertEqual(produced, canonical(obj), "the producer emits the canonical sorted-key form")
        self.assertEqual(produced, wire.encode(self.doc, ce, "305419896", event_id="we-occurrence-1"))
        reversed_order = json.dumps(dict(reversed(list(obj.items()))), separators=(",", ":")).encode()
        shuffled = json.dumps({k: obj[k] for k in sorted(obj, key=lambda x: x[::-1])},
                              separators=(",", ":")).encode()
        self.assertNotEqual(shuffled, produced)
        # Member order is not part of the JSON data model and this profile declares it
        # non-semantic, so every permutation of the compact form is the same event.
        for blob, label in ((reversed_order, "reversed"), (shuffled, "shuffled"),
                            (canonical(obj), "canonical")):
            with self.subTest(order=label):
                result = wire.decode(self.doc, ce, blob)
                self.assertEqual(result["document"]["value"], "305419896")
                self.assertEqual(result["event_id"], "we-occurrence-1")
        # Framing is a separate property and is not declared free: the representation this slice
        # names is compact and carries no insignificant whitespace, so a consumer that read an
        # indented or padded event would be accepting a format the declaration does not name.
        for blob, label in ((json.dumps(obj, indent=1).encode(), "indented"),
                            (json.dumps(obj).encode(), "spaced separators"),
                            (b" " + canonical(obj), "leading space"),
                            (canonical(obj) + b" ", "trailing space")):
            with self.subTest(framing=label):
                self.refused(wire.decode, self.doc, ce, blob, where="wire",
                             phrase="noncanonical representation")
        pin = ce["contract"]
        duplicate = (b'{"data":1,"data":1,"datacontenttype":"application/json","dataschema":"'
                     b'urn:oaif:sha256:' + pin["sha256"].encode() + b'","id":"i","id":"j","source":"urn:oaif:'
                     + self.doc["id"].encode() + b'","specversion":"1.0","type":"'
                     + (pin["id"] + "." + ce["member"]).encode() + b'"}')
        self.refused(wire.decode, self.doc, ce, duplicate, where="wire", phrase="duplicate key")
        # Both precise refusals above survive as themselves, so the general syntax guard is shown
        # here to stay reachable beside them rather than to swallow them.
        self.refused(wire.decode, self.doc, ce, b'{"data":1', where="wire", phrase="invalid JSON")
        self.refused(wire.decode, self.doc, ce, b'{"data":1e0}', where="wire",
                     phrase="non-integer JSON number")
        self.refused(wire.decode, self.doc, ce, b"[" + produced + b"]", where="wire",
                     phrase="event must be object")

    def test_we_optional_context_absence_differs_from_mismatch(self):
        ce = self.plan("cloudevents_u32")
        produced = wire.encode(self.doc, ce, "5", event_id="we-1")
        event = wire.decode(self.doc, ce, produced)
        self.assertEqual(set(event), {"document", "event_id", "source"})
        self.assertEqual(event["source"], "urn:oaif:" + self.doc["id"])
        self.assertEqual(event["event_id"], "we-1")
        for profile in sorted(set(wire.PROFILES) - {"cloudevents_u32"}):
            with self.subTest(profile=profile):
                plain = wire.decode(self.doc, self.plan(profile), self.produce(profile))
                # An absent occurrence context is never synthesised into identity evidence.
                self.assertEqual(set(plain), {"document"})
                self.assertNotIn("event_id", plain["document"])
                self.assertNotIn("source", plain["document"])
        # A declared CloudEvents context attribute is not optional: absence is a mismatch, and
        # so is an undeclared attribute or a changed declared one.
        obj = json.loads(produced)
        for key in sorted(obj):
            missing = json.dumps({k: x for k, x in obj.items() if k != key},
                                 separators=(",", ":")).encode()
            with self.subTest(absent=key):
                self.refused(wire.decode, self.doc, ce, missing)
        for extra in ({"role": "driver"}, {"datacontenttype": "text/plain"}, {"specversion": "1.1"},
                      {"source": "urn:oaif:other"}, {"type": "other.member"},
                      {"dataschema": "urn:oaif:sha256:" + "0" * 64}, {"data": "5"}):
            tampered = json.dumps(dict(obj, **extra), separators=(",", ":")).encode()
            with self.subTest(declared_or_extra=sorted(extra)):
                self.refused(wire.decode, self.doc, ce, tampered)
        # Optionality and range live in the contract, not in the representation: the bytes of an
        # optional member are identical, while a declared range narrows what decode accepts.
        doc = copy.deepcopy(self.doc)
        doc["members"]["count"]["availability"] = "optional"
        validate(doc)
        p = wire.plan(doc, "count", "json_u32")
        self.assertEqual(wire.encode(doc, p, "42"), b"42")
        self.assertEqual(wire.decode(doc, p, b"42")["document"]["value"], "42")
        self.refused(wire.plan, doc, "weAbsent", "json_u32", where="member", phrase="unknown member")
        ranged = copy.deepcopy(doc)
        ranged["members"]["count"]["range"] = ["10", "50"]
        validate(ranged)
        rp = wire.plan(ranged, "count", "json_u32")
        self.assertEqual(wire.encode(ranged, rp, "42"), b"42")
        for blob, site in ((b"0", "$.value"), (b"9", "$.value"), (b"10", None), (b"50", None),
                           (b"51", "$.value"), (str(wire.MAX_U32).encode(), "$.value"),
                           (b"010", "wire")):
            with self.subTest(payload=blob, site=site):
                if site is None:
                    self.assertEqual(wire.decode(ranged, rp, blob)["document"]["value"],
                                     blob.decode())
                else:
                    self.refused(wire.decode, ranged, rp, blob, where=site)
        # The OpenAPI view is the one profile whose declared range reaches a published document.
        api = wire.openapi(ranged, wire.plan(ranged, "count", "http_openapi_u32"))
        schema = api["paths"]["/count"]["get"]["responses"]["200"]["content"]["application/json"]["schema"]
        self.assertEqual(schema, {"type": "integer", "minimum": 10, "maximum": 50})
        self.assertEqual(api["x-oaif-contract"], wire.plan(ranged, "count", "http_openapi_u32")["contract"])
        self.refused(wire.openapi, ranged, rp, where="profile", phrase="requires HTTP OpenAPI profile")

    def test_we_payload_bounds_are_enforced_in_both_directions(self):
        for profile in sorted(wire.PROFILES):
            p = self.plan(profile)
            blob = wire.encode(self.doc, p, str(wire.MAX_U32), **self.context(profile))
            width = wire.FIXED_WIDTH_OCTETS.get(profile)
            cap = wire.MAX_WIDTH_OCTETS.get(profile)
            oversized = blob + b"0" * (wire.PAYLOAD_MAX_OCTETS + 1 - len(blob))
            with self.subTest(profile=profile):
                self.assertLessEqual(len(blob), wire.PAYLOAD_MAX_OCTETS)
                self.assertLessEqual(len(blob), (width or cap or wire.PAYLOAD_MAX_OCTETS))
            for bad, phrase in ((b"", "payload must contain"), (oversized, "payload must contain"),
                                (blob + b"0000", None), ("1", "payload must contain"),
                                (1, "payload must contain"), (None, "payload must contain"),
                                ([49], "payload must contain"), (bytearray(blob), "payload must contain")):
                with self.subTest(profile=profile, payload=type(bad).__name__):
                    self.refused(wire.decode, self.doc, p, bad, where="wire", phrase=phrase)
            if width is not None:
                self.assertEqual(len(blob), width, profile)
            if cap is not None:
                self.assertLessEqual(len(blob), cap, profile)
            # Exactly one declared width basis per profile, read from this schema's own block:
            # a fixed width, a cap, or a text/framed basis bounded by the envelope alone.
            basis = wire.FRAMED_WIDTH_PROFILES.get(profile)
            framed = self.schema["$defs"]["slice_bounds"]["properties"]["octet_bounded_profiles"]["properties"]
            self.assertEqual([width is not None, cap is not None, basis is not None].count(True), 1,
                             f"{profile} does not carry exactly one declared width basis")
            if basis is None:
                self.assertNotIn(profile, framed, profile)
            else:
                self.assertIsNone(width, profile)
                self.assertIsNone(cap, profile)
                self.assertEqual(basis, framed[profile]["const"], profile)
                self.assertTrue(basis.strip(), profile)
        # An MQTT topic is bounded by the member identity bound, so the widest conformant
        # member name still leaves the declared packet cap unreached.
        doc = copy.deepcopy(self.doc)
        long_member = "m" * wire.BOUNDS["member_max_length"]
        doc["members"] = {long_member: {"kind": "event", "type": "uint32"}}
        validate(doc)
        p = wire.plan(doc, long_member, "mqtt_publish_u32")
        widest = wire.encode(doc, p, str(wire.MAX_U32))
        self.assertEqual(len(widest), 4 + len(MQTT_TOPIC_PREFIX) + len(long_member)
                         + len(str(wire.MAX_U32)))
        self.assertLess(len(widest), wire.MAX_WIDTH_OCTETS["mqtt_publish_u32"])
        self.assertEqual(wire.decode(doc, p, widest)["document"]["value"], str(wire.MAX_U32))
        self.refused(wire.decode, doc, p, widest + b"0", where="wire",
                     phrase="unsupported MQTT topic, flags or remaining length")
        self.refused(wire.encode, doc, p, "1", event_id="we-1", where="event_id")
        # A profile this schema stops capping is refused on the interchange path, not reached as
        # a failed lookup: the cap is a declaration the encoder and decoder both read.
        self.patch(MAX_WIDTH_OCTETS={k: v for k, v in wire.MAX_WIDTH_OCTETS.items()
                                     if k != "mqtt_publish_u32"})
        self.refused(wire.encode, doc, p, "1", where="schema",
                     phrase="gives 'mqtt_publish_u32' no capped width basis")
        self.refused(wire.decode, doc, p, widest, where="schema",
                     phrase="gives 'mqtt_publish_u32' no capped width basis")
        # The envelope is a producer-side rule too: narrowing it makes encode refuse the bytes it
        # would otherwise emit, so no observation can leave this slice unreadable. It is applied
        # last because every payload in this suite is wider than the narrowed envelope.
        self.patch(PAYLOAD_MAX_OCTETS=3, PAYLOAD_MIN_OCTETS=2)
        p = self.plan("json_u32")
        self.assertEqual(wire.encode(self.doc, p, "42"), b"42")
        self.refused(wire.encode, self.doc, p, str(wire.MAX_U32), where="wire",
                     phrase="encoded payload leaves the declared 2..3 octet bound")
        self.refused(wire.encode, self.doc, p, "4", where="wire",
                     phrase="encoded payload leaves the declared 2..3 octet bound")
        for blob in (str(wire.MAX_U32).encode(), b"4", b""):
            with self.subTest(narrowed=blob):
                self.refused(wire.decode, self.doc, p, blob, where="wire",
                             phrase="payload must contain 2..3 bytes")

    # --- OAIF2-044: the wire half of the evidence distinction ---------------------------

    def test_we_wire_exercise_evidence_is_labelled_wire_alone(self):
        # The published register keeps wire exercise in its own class: a wire profile is never
        # also presented as model-syntax or native-ABI evidence, and the labels are the ones
        # this slice's registry actually implements.
        rows = self.catalog["entries"]
        wire_rows = [e for e in rows if e["exercise_kind"] == "WIRE"]
        remaining = [e for e in rows if e["state"] != "EXECUTABLE_SLICE"]
        labelled = {e["profile"] for e in wire_rows}
        self.assertEqual(labelled, set(wire.PROFILES),
                         "the published record and the wire registry no longer name the same slices")
        self.assertEqual(len({e["id"] for e in wire_rows}), len(wire_rows),
                         "two wire rows share one published identity")
        for kind in ("MODEL", "NATIVE"):
            claimed = {e["profile"] for e in rows if e["exercise_kind"] == kind}
            with self.subTest(kind=kind):
                self.assertEqual(labelled & claimed, set(),
                                 f"a wire profile is also claimed as {kind} exercise evidence")
        self.assertEqual({e["state"] for e in wire_rows}, {"EXECUTABLE_SLICE"})
        self.assertEqual({e["profile_version"] for e in wire_rows}, {wire.PROFILE_VERSION})
        # A wire row states a concrete bounded scope, never the placeholder a planned target
        # carries, and never the authority vocabulary of another exercise class.
        placeholder = {e["scope"] for e in remaining}
        self.assertEqual({e["scope"] for e in rows if e["state"] == "PLANNED_NOT_TESTED"}, placeholder)
        for e in wire_rows:
            with self.subTest(row=e["id"]):
                self.assertEqual(sorted(e), sorted(CATALOG_FIELDS))
                self.assertNotIn(e["scope"], placeholder)
                self.assertEqual(self.plan(e["profile"])["technology"], wire.PROFILES[e["profile"]][1])
                self.assertTrue(e["scope"].strip() and e["qualification"].strip())
        # The register enumerates targets instead of restating one claim: every wire row keeps
        # its own identity, technology name, public reference and concrete scope.
        self.assertEqual(len({e["name"] for e in wire_rows}), len(wire_rows),
                         "two wire rows carry one technology name")
        self.assertEqual(len({e["reference"] for e in wire_rows}), len(wire_rows),
                         "two wire rows carry one public reference")
        self.assertEqual(len({e["scope"] for e in wire_rows}), len(wire_rows),
                         "two wire rows state one scope, so the register stops enumerating targets")
        for e in wire_rows:
            with self.subTest(enumeration=e["id"]):
                self.assertTrue(e["reference"].startswith("https://") and e["regions"],
                                f"{e['id']} enumerates no reachable reference or region")
        self.assertIn("No row implies production certification.", self.catalog["scope"])

    def test_we_wire_slice_evidence_stays_single_member_and_unqualified(self):
        # The wire record states remaining work for every slice and claims no completion for it;
        # the plan it points at carries no authority field either.
        rows = self.catalog["entries"]
        wire_rows = [e for e in rows if e["exercise_kind"] == "WIRE"]
        remaining = [e for e in rows if e["state"] != "EXECUTABLE_SLICE"]
        self.assertTrue(wire_rows and remaining,
                        "the register no longer separates executable slices from planned targets")
        self.assertEqual({e["state"] for e in remaining}, {"PLANNED_NOT_TESTED"})
        self.assertEqual([e["id"] for e in remaining if e["profile"] is not None], [],
                         "a planned target carries an executable profile pin")
        self.assertEqual([e["id"] for e in remaining if e["exercise_kind"] is not None], [],
                         "a planned target claims an exercise class it has not run")
        for e in wire_rows:
            with self.subTest(slice=e["id"]):
                self.assertTrue(e["qualification"].strip(),
                                f"{e['id']} states no remaining wire qualification work")
                self.assertNotIn(e["state"], ("QUALIFIED", "PASSED", "CONFORMANT", "CERTIFIED"))
        tokens = ("approval", "approved", "qualified", "certified", "passed", "signature", "authority")
        self.assertEqual([t for e in wire_rows for t in tokens if t in json.dumps(e).lower()], [])
        self.assertEqual([t for e in wire_rows for t in tokens if t in e["qualification"].lower()], [])
        plan = self.plan("json_u32")
        self.assertEqual(plan["scope"], "ONE_MEMBER_REVIEW_ONLY")
        self.assertEqual(set(plan), PLAN_FIELDS)
        self.assertEqual([t for t in tokens if t in json.dumps(plan, sort_keys=True).lower()], [])

    def produce(self, profile):
        return wire.encode(self.doc, self.plan(profile), str(wire.MAX_U32), **self.context(profile))


if __name__ == "__main__":
    unittest.main()
