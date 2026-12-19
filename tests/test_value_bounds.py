"""Boundary evidence for the portable review-value representation.

Every check here is against the reference checker in oaif/value.py and the structural
schema in schemas/value.schema.json. Nothing encodes a runtime payload: the review
representation is authoring evidence, not a wire format, so no case below asserts a byte
sequence, an endianness or a binding mapping.
"""
import copy
import unittest
from fractions import Fraction

from jsonschema import Draft202012Validator

from oaif.artifacts import validate_review_value
from oaif.contract import ROOT, InvalidContract, load, read_local_schema
from oaif.value import numeric_value, validate_value

EX = ROOT / "examples"


def fixture(name):
    return load(EX / (name + ".yaml"))


def select(kind, value):
    return {"format": "oaif.value/2.0.0", "type": kind, "value": value}


def refuse(fn, *, where=None):
    """Assert the checker refuses with InvalidContract, never an unhandled exception type."""
    try:
        fn()
    except InvalidContract as exc:
        if where is not None:
            assert str(exc).startswith(where), f"{where} expected in {exc!s}"
        return str(exc)
    raise AssertionError("expected InvalidContract")


class NumericBounds(unittest.TestCase):
    def setUp(self):
        self.temperature = fixture("temperature")
        self.structured = fixture("structured_data")

    def test_vb_integer_primitive_domain_edges(self):
        domains = {"int8": (-128, 127), "int16": (-32768, 32767),
                   "int32": (-2147483648, 2147483647),
                   "int64": (-9223372036854775808, 9223372036854775807),
                   "uint8": (0, 255), "uint16": (0, 65535), "uint32": (0, 4294967295),
                   "uint64": (0, 18446744073709551615)}
        self.assertEqual(len(domains), 8, "every signed and unsigned width must be covered")
        for kind, (low, high) in domains.items():
            for token in (str(low), str(high)):
                with self.subTest(kind=kind, edge=token):
                    self.assertIsNone(validate_value(self.temperature, select(kind, token)))
            for token in (str(low - 1), str(high + 1), str(low) + "0"):
                with self.subTest(kind=kind, past_edge=token):
                    refuse(lambda: validate_value(self.temperature, select(kind, token)))

    def test_vb_float_widths_signed_zero_and_nonfinite(self):
        finite = {"float16": ("7bff", "0000", "0001", "fbff"),
                  "bfloat16": ("7f7f", "0000", "0001", "ff7f"),
                  "float32": ("7f7fffff", "00000000", "00000001", "ff7fffff"),
                  "float64": ("7fefffffffffffff", "0000000000000000", "0000000000000001",
                              "ffefffffffffffff")}
        nonfinite = {"float16": ("7c00", "fc00", "7e00"), "bfloat16": ("7f80", "ff80", "7fc0"),
                     "float32": ("7f800000", "ff800000", "7fc00000"),
                     "float64": ("7ff0000000000000", "fff0000000000000", "7ff8000000000000")}
        for kind, patterns in finite.items():
            for token in patterns:
                with self.subTest(kind=kind, finite=token):
                    self.assertIsNone(validate_value(self.temperature, select(kind, token)))
            with self.subTest(kind=kind, negative_zero=True):
                refuse(lambda: validate_value(self.temperature, select(kind, "8" + "0" * (len(patterns[0]) - 1))),
                       where="$.value: negative zero")
            for token in nonfinite[kind]:
                with self.subTest(kind=kind, nonfinite=token):
                    refuse(lambda: validate_value(self.temperature, select(kind, token)),
                           where="$.value: nonfinite float")
            for wrong in (patterns[0] + "0", patterns[0][:-1], patterns[0].upper(), "0" * 3, ""):
                with self.subTest(kind=kind, malformed=wrong):
                    refuse(lambda: validate_value(self.temperature, select(kind, wrong)))

    def test_vb_float_bit_patterns_decode_to_exact_rationals(self):
        vectors = {("float16", "7bff"): Fraction(65504), ("float16", "0001"): Fraction(2) ** -24,
                   ("float16", "3c00"): Fraction(1), ("float16", "fbff"): Fraction(-65504),
                   ("bfloat16", "7f7f"): Fraction(255, 128) * Fraction(2) ** 127,
                   ("bfloat16", "3f80"): Fraction(1),
                   ("float32", "41a00000"): Fraction(20),
                   ("float64", "4330000000000001"): Fraction(2 ** 52 + 1),
                   ("float64", "3ff0000000000000"): Fraction(1),
                   ("float64", "4340000000000001"): Fraction(2 ** 53 + 2)}
        self.assertEqual(len(vectors), 10, "each declared width needs a subnormal, boundary and negative case")
        for (kind, token), expected in vectors.items():
            with self.subTest(kind=kind, token=token):
                got = numeric_value(kind, token, "$.value")
                self.assertEqual(got, expected)
                self.assertIsInstance(got, Fraction)
                self.assertNotIsInstance(got, float)

    def test_vb_decimal_and_rational_never_take_a_float_path(self):
        exact = copy.deepcopy(self.structured)
        exact["types"]["Near"] = {"kind": "scalar", "base": "decimal", "range": ["0", "0.1"]}
        exact["types"]["Third"] = {"kind": "scalar", "base": "rational", "range": ["0", "1/3"]}
        exact["types"]["Sixteen"] = {"kind": "scalar", "base": "rational",
                                     "range": ["0", "0.3333333333333333"]}
        with self.subTest(decimal_boundary=True):
            self.assertIsNone(validate_value(exact, select("Near", "0.1")))
        # A decimal differing from 0.1 only beyond binary64 precision is still out of range.
        # Any float coercion would round both endpoints to the same value and admit it.
        with self.subTest(decimal_beyond_binary64=True):
            refuse(lambda: validate_value(exact, select("Near", "0.10000000000000000000000000000001")))
            refuse(lambda: validate_value(exact, select("Near", "0.10000000000000002")))
        # 1/3 is strictly greater than the sixteen-digit decimal endpoint; a float comparison
        # erases the difference, so the endpoint must stay an exact mathematical limit.
        with self.subTest(rational_endpoint_exactness=True):
            self.assertIsNone(validate_value(exact, select("Third", "1/3")))
            self.assertIsNone(validate_value(exact, select("Sixteen", "1/4")))
            refuse(lambda: validate_value(exact, select("Sixteen", "1/3")))
        # A rational selection never accepts a decimal token, and a decimal never a fraction.
        with self.subTest(lexical_domains_are_disjoint=True):
            refuse(lambda: validate_value(exact, select("Third", "0.3333333333333333")))
            refuse(lambda: validate_value(exact, select("Near", "1/10")))
        self.assertEqual(numeric_value("decimal", "0.1", "$.value"), Fraction(1, 10))
        self.assertNotEqual(numeric_value("decimal", "0.1", "$.value"), Fraction(0.1))
        self.assertEqual(numeric_value("rational", "1/3", "$.value"), Fraction(1, 3))

    def test_vb_nonfloating_numeric_string_length_bound(self):
        in_range = "0." + "0" * 77 + "1"
        self.assertEqual(len(in_range), 80)
        self.assertIsNone(validate_value(self.temperature, select("decimal", in_range)))
        refuse(lambda: validate_value(self.temperature, select("decimal", in_range + "1")),
               where="$.value: numeric value string too long")
        for kind, token in (("uint64", "9" * 81), ("int64", "-" + "9" * 80), ("rational", "1" * 81),
                            ("int8", "9" * 81)):
            with self.subTest(kind=kind, oversized=len(token)):
                refuse(lambda: validate_value(self.temperature, select(kind, token)),
                       where="$.value: numeric value string too long")
        # Exactly at the bound the token reaches the numeric domain check instead.
        refuse(lambda: validate_value(self.temperature, select("uint64", "9" * 80)))

    def test_vb_negative_zero_refused_in_every_numeric_domain(self):
        for kind in ("decimal", "rational", "int8", "int16", "int32", "int64",
                     "uint8", "uint16", "uint32", "uint64"):
            for token in ("-0", "-0.0", "-0/3"):
                with self.subTest(kind=kind, token=token):
                    refuse(lambda: validate_value(self.temperature, select(kind, token)))
        for kind, width in (("float16", 4), ("bfloat16", 4), ("float32", 8), ("float64", 16)):
            with self.subTest(kind=kind, signed_zero=True):
                refuse(lambda: validate_value(self.temperature,
                                              select(kind, "8" + "0" * (width - 1))),
                       where="$.value: negative zero")

    def test_vb_member_range_edges_are_inclusive(self):
        edges = {"-40": "c2200000", "85": "42aa0000"}
        for bound, token in edges.items():
            with self.subTest(endpoint=bound):
                self.assertIsNone(validate_value(self.temperature,
                                                 {"format": "oaif.value/2.0.0",
                                                  "member": "temperature", "value": token}))
        # One binary32 quantum outside each inclusive endpoint refuses; one quantum inside passes.
        for past in ("c2200001", "42aa0001"):
            with self.subTest(past_endpoint=past):
                refuse(lambda: validate_value(self.temperature,
                                              {"format": "oaif.value/2.0.0",
                                               "member": "temperature", "value": past}),
                       where="$.value: numeric value outside declared range")
        for inside in ("c21fffff", "42a9ffff"):
            with self.subTest(inside_endpoint=inside):
                self.assertIsNone(validate_value(self.temperature,
                                                 {"format": "oaif.value/2.0.0",
                                                  "member": "temperature", "value": inside}))
        self.assertEqual(numeric_value("float32", "c2200000", "$.value"), Fraction(-40))
        self.assertEqual(numeric_value("float32", "42aa0000", "$.value"), Fraction(85))


class StructuralBounds(unittest.TestCase):
    def setUp(self):
        self.structured = fixture("structured_data")
        self.fleet = fixture("fleet_events")
        self.perception = fixture("ai_perception")
        self.perception["types"]["Image"]["shape"] = [2, {"max": 2}]
        self.record = load(EX / "values" / "structured.json")

    def with_field(self, name, **changes):
        contract = copy.deepcopy(self.structured)
        contract["types"]["Record"]["fields"][name].update(changes)
        return contract

    def record_value(self, **changes):
        document = copy.deepcopy(self.record)
        for key, value in changes.items():
            if value is Ellipsis:
                del document["value"][key]
            else:
                document["value"][key] = value
        return document

    def test_vb_nullable_optional_are_distinct_in_closed_records(self):
        # A nullable field accepts the sole empty value; omitting it is a different document.
        self.assertIsNone(validate_value(self.structured, self.record_value(label=None)))
        self.assertIsNone(validate_value(self.structured, self.record_value(label=Ellipsis)))
        self.assertIsNone(validate_value(self.structured, self.record_value(label="synthetic")))
        # A required nullable field still cannot be absent: null is a value, not an omission.
        required_nullable = self.with_field("label", required=True)
        self.assertIsNone(validate_value(required_nullable, self.record_value(label=None)))
        refuse(lambda: validate_value(required_nullable, self.record_value(label=Ellipsis)))
        # An optional field whose type is not nullable may be absent but never carries null.
        optional_bytes = self.with_field("blob", required=False)
        self.assertIsNone(validate_value(optional_bytes, self.record_value(blob=Ellipsis)))
        for value in (None, 0, True, "ab c", "abc"):
            with self.subTest(non_nullable=value):
                refuse(lambda: validate_value(self.structured, self.record_value(blob=value)))
        # Absence implies no default for a union or a list either.
        for field in ("items", "fixed", "metadata", "variant"):
            with self.subTest(required_field=field):
                refuse(lambda: validate_value(self.structured, self.record_value(**{field: Ellipsis})))
                refuse(lambda: validate_value(self.structured, self.record_value(**{field: None})))

    def test_vb_fabricated_structural_members_are_refused(self):
        fabricated = [select("Health", "warm"), select("Health", 0), select("Health", True),
                     select("Health", None), select("Health", "OK"),
                     select("NopeDeclaredType", "0"), select("nope", "0"), select("", "0")]
        for document in fabricated:
            with self.subTest(fabricated=document["value"]):
                refuse(lambda: validate_value(self.fleet, document))
        for variant in ({"tag": "nope", "value": "1/3"}, {"tag": "reading"},
                        {"tag": "reading", "value": "1/3", "extra": 1}, {"tag": 0, "value": "1/3"},
                        {"value": "1/3"}, {"tag": "Reading", "value": "1/3"}, "reading",
                        ["reading", "1/3"]):
            with self.subTest(union=variant):
                refuse(lambda: validate_value(self.structured, self.record_value(variant=variant)))
        for fields in ({"unknown": 1}, {}, ["not", "a", "map"]):
            with self.subTest(record=fields):
                refuse(lambda: validate_value(self.structured, select("Record", fields)))
        for member in ("nope", "uint8", "temperature", ""):
            with self.subTest(member=member):
                refuse(lambda: validate_value(self.fleet,
                                              {"format": "oaif.value/2.0.0", "member": member,
                                               "value": "ok"}))
        # Operations and actions are not review-value selections; their declared types are.
        refuse(lambda: validate_value(fixture("stateful_config"),
                                      {"format": "oaif.value/2.0.0", "member": "set_mode",
                                       "value": "standard"}))

    def test_vb_declared_size_bounds_are_inclusive(self):
        bounds = (("Label", "x" * 64, "x" * 65), ("Blob", "ab" * 128, "ab" * 129),
                  ("List", ["0"] * 8, ["0"] * 9), ("Fixed", ["0"] * 3, ["0"] * 4))
        for kind, edge, past in bounds:
            with self.subTest(kind=kind, edge=True):
                self.assertIsNone(validate_value(self.structured, select(kind, edge)))
            with self.subTest(kind=kind, past=True):
                refuse(lambda: validate_value(self.structured, select(kind, past)))
        # UTF-8 byte length, not code-point count, bounds text and map keys.
        emoji = "\U0001f600"
        self.assertIsNone(validate_value(self.structured, select("Label", emoji * 16)))
        refuse(lambda: validate_value(self.structured, select("Label", emoji * 17)))
        self.assertIsNone(validate_value(self.structured, select("Metadata", {"k" * 16: "a"})))
        refuse(lambda: validate_value(self.structured, select("Metadata", {"k" * 17: "a"})))
        refuse(lambda: validate_value(self.structured,
                                      select("Metadata", {emoji + "k" * 13: "a"})))
        self.assertIsNone(validate_value(self.structured,
                                         select("Metadata", {str(n): "a" for n in range(4)})))
        refuse(lambda: validate_value(self.structured,
                                      select("Metadata", {str(n): "a" for n in range(5)})))
        # Exact array length, empty sequence and every tensor axis bound.
        refuse(lambda: validate_value(self.structured, select("Fixed", ["0"] * 2)))
        self.assertIsNone(validate_value(self.structured, select("List", [])))
        for shape, data in ((([2, 0], []), ([2, 2], ["0"] * 4), ([2, 1], ["0"] * 2))):
            with self.subTest(shape=shape):
                self.assertIsNone(validate_value(self.perception, select("Image",
                                                                        {"shape": shape, "data": data})))
        for shape, data in (([2, 3], ["0"] * 6), ([2, 2], ["0"] * 3), ([3, 2], ["0"] * 6),
                            ([1, 2], ["0"] * 2), ([True, 2], ["0"] * 4), ([2, 2], ["256"] * 4),
                            ([2], ["0"] * 4), ([2, 2, 1], ["0"] * 4)):
            with self.subTest(refused=shape):
                refuse(lambda: validate_value(self.perception,
                                              select("Image", {"shape": shape, "data": data})))
        for tensor in ({"shape": [2, 2]}, {"data": ["0"] * 4}, {}, "00", [["0"]]):
            with self.subTest(tensor=tensor):
                refuse(lambda: validate_value(self.perception, select("Image", tensor)))


class ReviewValueContract(unittest.TestCase):
    def setUp(self):
        self.temperature = fixture("temperature")
        self.structured = fixture("structured_data")
        self.fleet = fixture("fleet_events")
        self.perception = fixture("ai_perception")
        self.perception["types"]["Image"]["shape"] = [2, {"max": 2}]
        self.schema = read_local_schema("value.schema.json")

    def test_vb_documented_review_representations_all_validate(self):
        documented = [(self.structured, select("bool", False)),
                      (self.structured, select("unit", None)),
                      (self.structured, select("uint64", "18446744073709551615")),
                      (self.structured, select("int64", "-9223372036854775808")),
                      (self.structured, select("decimal", "-0.125")),
                      (self.structured, select("rational", "-1/3")),
                      (self.structured, select("float16", "3c00")),
                      (self.structured, select("bfloat16", "3f80")),
                      (self.structured, select("float32", "41a00000")),
                      (self.structured, select("float64", "3ff0000000000000")),
                      (self.structured, select("Reading", "1/3")),
                      (self.structured, select("Label", "synthetic")),
                      (self.structured, select("Blob", "abcd")),
                      (self.structured, select("MaybeLabel", None)),
                      (self.structured, select("List", ["0", "255"])),
                      (self.structured, select("Fixed", ["-32768", "0", "32767"])),
                      (self.structured, select("Metadata", {"source": "synthetic"})),
                      (self.structured, select("Variant", {"tag": "reading", "value": "1/3"})),
                      (self.structured, select("Variant", {"tag": "empty", "value": None})),
                      (self.structured, load(EX / "values" / "structured.json")),
                      (self.fleet, select("Health", "degraded")),
                      (self.perception, select("Image", {"shape": [2, 2],
                                                         "data": ["0", "1", "2", "255"]})),
                      (self.temperature, load(EX / "values" / "temperature.json"))]
        self.assertGreaterEqual(len(documented), 22, "every review-values.md table row must be exercised")
        for contract, document in documented:
            with self.subTest(document=document.get("type") or document.get("member")):
                # Validation returns no artefact: no encoded bytes, no runtime representation.
                self.assertIsNone(validate_value(contract, document))

    def test_vb_opaque_selection_requires_exact_binding_reference(self):
        opaque = copy.deepcopy(self.perception)
        opaque["types"]["Image"]["layout"] = "opaque"
        value = {"shape": [2, 2], "data": ["0", "1", "2", "3"]}
        good = {"id": "org.example.opaque_layout", "version": "1.0.0", "sha256": "a" * 64}
        # Without the reference the document itself is incomplete, not merely unevaluable.
        refuse(lambda: validate_value(opaque, select("Image", value)),
               where="$.binding: opaque tensor layout requires an exact binding reference")
        # A named binding still does not make the layout evaluable by this checker.
        refuse(lambda: validate_value(opaque, dict(select("Image", value), binding=good)),
               where="$.value: opaque layout needs a binding-specific value checker")
        for forged in ({}, {"id": good["id"]}, dict(good, extra=1), dict(good, id="Short"),
                       dict(good, id="org.example.Bad"), dict(good, version="01.0.0"),
                       dict(good, version="1.0"), dict(good, sha256="A" * 64),
                       dict(good, sha256="a" * 63), dict(good, id=None), [], None, 1):
            with self.subTest(forged=forged):
                refuse(lambda: validate_value(opaque, dict(select("Image", value), binding=forged)))
        # A reference attached to a selection with no layout obligation is refused too.
        for contract, document in ((self.perception, dict(select("Image", value), binding=good)),
                                   (self.temperature, dict(select("float32", "41a00000"),
                                                           binding=good)),
                                   (self.structured, dict(select("bool", True), binding=good))):
            with self.subTest(orphan=document["type"]):
                refuse(lambda: validate_value(contract, document),
                       where="$.binding: a binding reference is only meaningful")
        # The layout obligation is reached through nesting as well as through the selection.
        nested = copy.deepcopy(self.structured)
        nested["types"]["Opaque"] = {"kind": "tensor", "element": "uint8",
                                     "shape": [2], "layout": "opaque"}
        nested["types"]["Holder"] = {"kind": "record",
                                     "fields": {"data": {"type": "Opaque", "required": True}}}
        refuse(lambda: validate_value(nested, select("Holder", {"data": {"shape": [2],
                                                                      "data": ["0", "1"]}})),
               where="$.binding: opaque tensor layout requires an exact binding reference")

    def test_vb_value_schema_refuses_unquoted_structural_numbers(self):
        validator = Draft202012Validator(self.schema)
        for value in (1, 1.5, -0, 0):
            document = {"format": "oaif.value/2.0.0", "type": "uint8", "value": value}
            with self.subTest(number=value):
                self.assertFalse(validator.is_valid(document),
                                 "a review value must be a quoted exact string, not a JSON number")
                refuse(lambda: validate_review_value(document))
        for value in ("1", True, None, "3c00", {}, [], "0x1f"):
            document = {"format": "oaif.value/2.0.0", "type": "uint8", "value": value}
            with self.subTest(allowed=value):
                self.assertTrue(validator.is_valid(document))
        for key in ({"member": "temperature "}, {"type": "uint8", "member": "temperature"},
                    {"type": ""},
                    {"type": "uint8 "}, {"type": "1uint"}, {"type": "u" * 81},
                    {"binding": {"id": "org.example.b", "version": "1.0", "sha256": "a" * 64}},
                    {"unknown": 1}):
            document = {"format": "oaif.value/2.0.0", "value": "1"}
            document.update(key)
            with self.subTest(refused=key):
                self.assertFalse(validator.is_valid(document))
                refuse(lambda: validate_review_value(document))


if __name__ == "__main__":
    unittest.main()
