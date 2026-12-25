"""Boundary evidence for the portable review-value representation.

Every check here is against the reference checker in oaif/value.py and the structural
schema in schemas/value.schema.json. Nothing encodes a runtime payload: the review
representation is authoring evidence, not a wire format, so no case below asserts a byte
sequence, an endianness or a binding mapping.
"""
import copy
import json
import re
import unittest
from unittest.mock import patch
from fractions import Fraction

from jsonschema import Draft202012Validator

from oaif.artifacts import REVIEW_VALUE_FORMAT, validate_review_value
from oaif.contract import (MAX_TOKEN, ROOT, InvalidContract, check_range, load, read_local_schema,
                           validate)
from oaif.value import (FLOATS, float_at, float_ceil, float_floor, float_last, float_span,
                        numeric_value, range_endpoints, validate_value)

EX = ROOT / "examples"

# The numeric primitive domain is declared once, by the interface schema, and is read back here
# rather than restated as a count: a base added to the normative domain must arrive with an edge
# case instead of passing untested, and a base removed must take its case with it. The bounds each
# case asserts stay literals, because the schema declares the domain's MEMBERSHIP and only this
# suite states the arithmetic edge of a width.
SCALAR_BASES = (read_local_schema("interface.schema.json")["$defs"]["namedType"]["oneOf"][0]
                ["properties"]["base"]["enum"])
INTEGER_BASES = sorted(b for b in SCALAR_BASES if re.fullmatch(r"u?int(?:8|16|32|64)", b))
FLOAT_BASES = sorted(b for b in SCALAR_BASES if b in FLOATS)


def fixture(name):
    return load(EX / (name + ".yaml"))


def select(kind, value):
    return {"format": REVIEW_VALUE_FORMAT, "type": kind, "value": value}


def refuse(fn, *, where):
    """Assert the checker refuses, and that it refuses where `where` says it must.

    ``where`` is mandatory. It used to be an optional keyword, so a call that omitted it
    accepted a refusal from *any* guard: a boundary refused by the length bound passed a case
    that meant to pin the range bound, and the negative evidence said nothing about which rule
    fired. Omitting it is now a ``TypeError`` at the call site rather than a silent widening.

    The value is the prefix ``oaif.contract.fail`` builds (``"<where>: <message>"``), so a call
    pins either the JSON location (``"$.value"``, which also matches every nested location under
    it) or the location plus the reason clause (``"$.value: negative zero"``). Prefer the longer
    form whenever one guard is the only one that may fire; fall back to the location alone only
    where the case legitimately spans several refusals, and say so at the call site.
    """
    try:
        fn()
    except InvalidContract as exc:
        if not str(exc).startswith(where):
            raise AssertionError(f"{where} expected in {exc!s}")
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
        self.assertEqual(sorted(domains), INTEGER_BASES,
                         "the integer edge cases and the schema-declared integer domain diverged")
        for kind, (low, high) in domains.items():
            for token in (str(low), str(high)):
                with self.subTest(kind=kind, edge=token):
                    self.assertIsNone(validate_value(self.temperature, select(kind, token)))
            for token in (str(low - 1), str(high + 1), str(low) + "0"):
                with self.subTest(kind=kind, past_edge=token):
                    # Two guards may legitimately fire here: str(low)+"0" is "00" on every
                    # unsigned width, which the canonical-integer rule refuses before the range
                    # rule is reached, while the past-edge tokens reach the range rule. The
                    # location is what this case pins; the reason family is per-token.
                    refuse(lambda: validate_value(self.temperature, select(kind, token)),
                           where="$.value")

    def test_vb_float_widths_signed_zero_and_nonfinite(self):
        finite = {"float16": ("7bff", "0000", "0001", "fbff"),
                  "bfloat16": ("7f7f", "0000", "0001", "ff7f"),
                  "float32": ("7f7fffff", "00000000", "00000001", "ff7fffff"),
                  "float64": ("7fefffffffffffff", "0000000000000000", "0000000000000001",
                              "ffefffffffffffff")}
        nonfinite = {"float16": ("7c00", "fc00", "7e00"), "bfloat16": ("7f80", "ff80", "7fc0"),
                     "float32": ("7f800000", "ff800000", "7fc00000"),
                     "float64": ("7ff0000000000000", "fff0000000000000", "7ff8000000000000")}
        # Membership is derived from the schema-declared domain on both maps: an unlisted width
        # would otherwise be accepted or refused without any case here ever naming it.
        self.assertEqual(sorted(finite), FLOAT_BASES,
                         "the finite-pattern map no longer covers the declared float domain")
        self.assertEqual(sorted(nonfinite), FLOAT_BASES,
                         "the nonfinite map no longer covers the declared float domain")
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
                    # Every malformed token below fails the width rule before any of the others,
                    # so the location is pinned and the reason names the width in the message.
                    refuse(lambda: validate_value(self.temperature, select(kind, wrong)),
                           where="$.value")

    def test_vb_float_bit_patterns_decode_to_exact_rationals(self):
        vectors = {("float16", "7bff"): Fraction(65504), ("float16", "0001"): Fraction(2) ** -24,
                   ("float16", "3c00"): Fraction(1), ("float16", "fbff"): Fraction(-65504),
                   ("bfloat16", "7f7f"): Fraction(255, 128) * Fraction(2) ** 127,
                   ("bfloat16", "3f80"): Fraction(1),
                   ("float32", "41a00000"): Fraction(20),
                   # float32 carried a single row while the gate's own message claimed a subnormal,
                   # a boundary and a negative case per width. The derived per-width floor found it;
                   # these three rows make the stated rule true instead of the count merely equal.
                   ("float32", "00000001"): Fraction(2) ** -149,
                   ("float32", "3f800000"): Fraction(1),
                   ("float32", "ff7fffff"): -Fraction(2 ** 24 - 1, 2 ** 23) * Fraction(2) ** 127,
                   ("float64", "4330000000000001"): Fraction(2 ** 52 + 1),
                   ("float64", "3ff0000000000000"): Fraction(1),
                   ("float64", "4340000000000001"): Fraction(2 ** 53 + 2)}
        # Three gates, because one number could not say all three things. The kind set is bound
        # exactly to the schema-declared domain, so a width cannot be dropped from the decode
        # evidence; the per-width floor says what the old message claimed but did not measure, that
        # each declared width carries more than one case; the absolute floor keeps the historic
        # volume as a floor rather than an exact figure, so adding a case for a new width no longer
        # breaks the suite. None of the three is derived from ``vectors`` itself, so none can be
        # satisfied by editing this map alone.
        self.assertEqual(sorted({kind for kind, _ in vectors}), FLOAT_BASES,
                         "a declared float width carries no decode vector at all")
        for kind in FLOAT_BASES:
            with self.subTest(width=kind):
                self.assertGreaterEqual(sum(1 for k, _ in vectors if k == kind), 2,
                                        f"{kind} needs a subnormal plus a boundary or negative case")
        self.assertGreaterEqual(len(vectors), 10,
                                "the decode evidence may not thin below the recorded volume")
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
            refuse(lambda: validate_value(exact, select("Near", "0.10000000000000000000000000000001")),
                   where="$.value: numeric value outside declared range")
            refuse(lambda: validate_value(exact, select("Near", "0.10000000000000002")),
                   where="$.value: numeric value outside declared range")
        # 1/3 is strictly greater than the sixteen-digit decimal endpoint; a float comparison
        # erases the difference, so the endpoint must stay an exact mathematical limit.
        with self.subTest(rational_endpoint_exactness=True):
            self.assertIsNone(validate_value(exact, select("Third", "1/3")))
            self.assertIsNone(validate_value(exact, select("Sixteen", "1/4")))
            refuse(lambda: validate_value(exact, select("Sixteen", "1/3")),
                   where="$.value: numeric value outside declared range")
        # A rational selection never accepts a decimal token, and a decimal never a fraction.
        with self.subTest(lexical_domains_are_disjoint=True):
            refuse(lambda: validate_value(exact, select("Third", "0.3333333333333333")),
                   where="$.value: rational requires canonical integer or reduced fraction")
            refuse(lambda: validate_value(exact, select("Near", "1/10")),
                   where="$.value: decimal requires canonical decimal string")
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
        # Exactly at the bound the token reaches the numeric domain check instead, where the
        # width rule answers before the declared range does.
        refuse(lambda: validate_value(self.temperature, select("uint64", "9" * 80)),
               where="$.value: range not representable by uint64")

    def test_vb_negative_zero_refused_in_every_numeric_domain(self):
        for kind in ("decimal", "rational", "int8", "int16", "int32", "int64",
                     "uint8", "uint16", "uint32", "uint64"):
            for token in ("-0", "-0.0", "-0/3"):
                with self.subTest(kind=kind, token=token):
                    # "-0" is not a canonical integer, "-0.0" is not a canonical rational and
                    # "-0/3" is not reduced, so three lexical rules refuse before any zero rule
                    # is reached. The location is what this case pins.
                    refuse(lambda: validate_value(self.temperature, select(kind, token)),
                           where="$.value")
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
                                                 {"format": REVIEW_VALUE_FORMAT,
                                                  "member": "temperature", "value": token}))
        # One binary32 quantum outside each inclusive endpoint refuses; one quantum inside passes.
        for past in ("c2200001", "42aa0001"):
            with self.subTest(past_endpoint=past):
                refuse(lambda: validate_value(self.temperature,
                                              {"format": REVIEW_VALUE_FORMAT,
                                               "member": "temperature", "value": past}),
                       where="$.value: numeric value outside declared range")
        for inside in ("c21fffff", "42a9ffff"):
            with self.subTest(inside_endpoint=inside):
                self.assertIsNone(validate_value(self.temperature,
                                                 {"format": REVIEW_VALUE_FORMAT,
                                                  "member": "temperature", "value": inside}))
        self.assertEqual(numeric_value("float32", "c2200000", "$.value"), Fraction(-40))
        self.assertEqual(numeric_value("float32", "42aa0000", "$.value"), Fraction(85))

    def bound_contract(self, kind, endpoints):
        """Declare `endpoints` on the float domain `kind` three ways: on a scalar alias, on a
        property whose type is the primitive and on a property whose type is that alias, so every
        range comparison in oaif/value.py has to resolve the same width."""
        contract = copy.deepcopy(self.temperature)
        alias = "Bound" + kind.replace("bfloat", "Bf").replace("float", "F")
        contract["types"] = {alias: {"kind": "scalar", "base": kind, "range": list(endpoints)}}
        contract["members"]["direct"] = {"kind": "property", "type": kind, "access": "read",
                                         "range": list(endpoints)}
        contract["members"]["aliased"] = {"kind": "property", "type": alias, "access": "read",
                                          "range": list(endpoints)}
        return contract, alias

    def admit(self, contract, alias, token):
        """Every one of the three declarations must accept the same review value."""
        self.assertIsNone(validate_value(contract, select(alias, token)))
        for member in ("direct", "aliased"):
            self.assertIsNone(validate_value(contract, {"format": REVIEW_VALUE_FORMAT,
                                                        "member": member, "value": token}))

    def reject(self, contract, alias, token):
        for document in (select(alias, token),
                         {"format": REVIEW_VALUE_FORMAT, "member": "direct", "value": token},
                         {"format": REVIEW_VALUE_FORMAT, "member": "aliased", "value": token}):
            refuse(lambda: validate_value(contract, document),
                   where="$.value: numeric value outside declared range")

    def test_vb_float_range_endpoints_round_outward_to_the_grid(self):
        # specification/core.md:63 declares endpoints as "two quoted exact endpoints ... inclusive"
        # and leaves "float representability/rounding at the boundary" to the binding, which for
        # this reference checker must be a stated rule rather than silence. The rule is: an
        # endpoint on a float domain admits the representable values that straddle it at that
        # width, and no others.
        #
        # Without it a declared bound refuses its own nearest value: the nearest float32 to 0.1 is
        # bits 3dcccccd, the exact rational 13421773/134217728, which is strictly greater than
        # 1/10, so range ["0","0.1"] refused the value a float32 encoder lands on. The float32 and
        # float64 rows were cross-checked against the platform encoder struct.pack(">f"/">d", 0.1);
        # 0.1 is not representable at any admitted width, so every row has straddling values.
        # Rows are (kind, below, above, one step further above, neg above, neg below,
        # one step further below).
        rows = {"float16": ("2e66", "2e67", "2e68", "ae66", "ae67", "ae68"),
                "bfloat16": ("3dcc", "3dcd", "3dce", "bdcc", "bdcd", "bdce"),
                "float32": ("3dcccccc", "3dcccccd", "3dccccce",
                            "bdcccccc", "bdcccccd", "bdccccce"),
                "float64": ("3fb9999999999999", "3fb999999999999a", "3fb999999999999b",
                            "bfb9999999999999", "bfb999999999999a", "bfb999999999999b")}
        self.assertEqual(set(rows), set(FLOATS), "every declared float width must be covered")
        for kind, (below, above, past, neg_above, neg_below, neg_past) in rows.items():
            tenth = numeric_value(kind, above, "$.value")
            with self.subTest(kind=kind, side="upper"):
                # The straddling pair is admitted and the next representable value is not.
                contract, alias = self.bound_contract(kind, ["0", "0.1"])
                self.admit(contract, alias, below)
                self.admit(contract, alias, above)
                self.reject(contract, alias, past)
                # The admitted upper bound is exactly one grid step past the declared limit.
                lo, hi = range_endpoints(kind, ["0", "0.1"], "$.value")
                self.assertEqual((lo, hi), (Fraction(0), tenth))
                self.assertGreater(tenth, Fraction(1, 10))
                self.assertLess(numeric_value(kind, below, "$.value"), Fraction(1, 10))
                self.assertGreater(numeric_value(kind, past, "$.value"), tenth)
            with self.subTest(kind=kind, side="lower"):
                floor_step = numeric_value(kind, neg_below, "$.value")
                contract, alias = self.bound_contract(kind, ["-0.1", "0"])
                self.admit(contract, alias, neg_above)
                self.admit(contract, alias, neg_below)
                self.reject(contract, alias, neg_past)
                lo, hi = range_endpoints(kind, ["-0.1", "0"], "$.value")
                self.assertEqual((lo, hi), (floor_step, Fraction(0)))
                self.assertLess(floor_step, Fraction(-1, 10))
                self.assertGreater(numeric_value(kind, neg_above, "$.value"), Fraction(-1, 10))
                self.assertLess(numeric_value(kind, neg_past, "$.value"), floor_step)
        self.assertEqual(numeric_value("float32", "3dcccccd", "$.value"), Fraction(13421773, 134217728))

    def test_vb_outward_rounding_moves_at_most_one_representable_step(self):
        # The widening is bounded by the grid, not by an epsilon: a representable endpoint is a
        # fixed point in both directions and the midpoint of a step widens to exactly that step's
        # two endpoints. Indices are drawn from the subnormal range, around zero and from the top
        # of the finite domain, where the step size changes.
        for kind in FLOATS:
            last = float_last(kind)
            self.assertGreater(last, 0, kind + " must have a non-empty finite domain")
            for index in sorted({0, 1, 2, 3, -1, -2, 1023, 1024, 1025, 4096, last // 2,
                                 last - 1, last, -last, -last + 1}):
                value = float_at(kind, index)
                with self.subTest(kind=kind, index=index):
                    self.assertEqual((float_floor(kind, value), float_ceil(kind, value)),
                                     (value, value),
                                     "a representable endpoint must not move at all")
                    self.assertEqual(float_span(kind, value, value), (value, value))
                    if index >= last:
                        continue
                    step = float_at(kind, index + 1)
                    self.assertGreater(step, value)
                    midpoint = (value + step) / 2
                    self.assertEqual((float_floor(kind, midpoint), float_ceil(kind, midpoint)),
                                     (value, step),
                                     "the widening may reach no value beyond the adjacent step")
                    token = str(midpoint)
                    if len(token) > MAX_TOKEN:
                        # Most float64 midpoints need more characters than an endpoint may occupy,
                        # so the outward step is reachable from a published record only where the
                        # exact form is short enough to declare. The bound refuses the encoding,
                        # not the arithmetic, which the two assertions above already settled.
                        refuse(lambda: range_endpoints(kind, [token, token], "$"),
                               where="$: exact endpoint exceeds %d characters" % MAX_TOKEN)
                        continue
                    self.assertEqual(range_endpoints(kind, [token, token], "$"),
                                     (value, step))

    def test_vb_outward_rounding_stops_at_the_finite_domain_edges(self):
        # The all-ones exponent is nonfinite, so the domain ends at the largest finite magnitude:
        # an endpoint beyond it has no outward value and stays the exact limit it was declared as.
        beyond = {"float16": ("65505", "7bff", "65504"), "bfloat16": ("338953138925153547590470800371487866881",
                            "7f7f", "338953138925153547590470800371487866880"),
                  "float32": ("340282346638528859811704183484516925441", "7f7fffff",
                              "340282346638528859811704183484516925440")}
        self.assertEqual(set(beyond), set(FLOATS) - {"float64"},
                         "binary64 is handled separately below, not skipped")
        for kind, (token, largest, decimal_value) in beyond.items():
            with self.subTest(kind=kind, edge="above the finite domain"):
                self.assertEqual(float_ceil(kind, Fraction(token)), None,
                                 "no representable value may be invented past the finite domain")
                self.assertEqual(float_floor(kind, -Fraction(token)), None)
                self.assertEqual(float_span(kind, Fraction(0), Fraction(token))[1], Fraction(token))
                contract, alias = self.bound_contract(kind, ["0", token])
                self.admit(contract, alias, largest)
                self.assertEqual(numeric_value(kind, largest, "$.value"), Fraction(decimal_value))
        # Below the smallest subnormal the outward step is that subnormal itself, so a bound
        # thousands of times smaller than the grid admits it and nothing above it.
        for kind in FLOATS:
            half = float_at(kind, 1) / 2
            token = str(half)
            with self.subTest(kind=kind, edge="below the subnormal floor"):
                self.assertLess(half, float_at(kind, 1))
                self.assertEqual(float_ceil(kind, half), float_at(kind, 1))
                self.assertEqual(float_floor(kind, -half), -float_at(kind, 1))
                if len(token) > MAX_TOKEN:
                    # This width's half-subnormal needs more characters than an endpoint may occupy:
                    # the length bound, not the grid, is what refuses that declaration on both sides.
                    refuse(lambda: check_range(["0", token], kind, "$"),
                           where="$: range endpoint exceeds %d characters" % MAX_TOKEN)
                    continue
                self.assertLessEqual(len(token), MAX_TOKEN)
                contract, alias = self.bound_contract(kind, ["0", token])
                self.admit(contract, alias, self.hexbits(kind, 1))
                self.reject(contract, alias, self.hexbits(kind, 2))
                self.assertGreater(float_at(kind, 2), float_at(kind, 1))
        # binary64's largest finite value is about 1.8e308, so every exact endpoint past it needs
        # more characters than the grammar allows: that domain edge is unreachable from the lexical
        # side, and the ceiling rule still invents nothing when asked for a value above it.
        edge = float_at("float64", float_last("float64"))
        self.assertGreater(len(str(edge + 1)), MAX_TOKEN)
        self.assertEqual(float_ceil("float64", edge + 1), None)
        self.assertEqual(float_span("float64", Fraction(0), edge + 1)[1], edge + 1)
        self.assertEqual(float_span("float64", Fraction(0), edge), (Fraction(0), edge))

    def width_of(self, kind):
        exponent, fraction = FLOATS[kind]
        return (exponent + fraction + 1) // 4

    def hexbits(self, kind, index):
        """The review-value token of grid position `index`, which is a float pattern, not a decimal."""
        return format(index, "0%dx" % self.width_of(kind))

    def test_vb_widened_bounds_never_admit_negative_zero_or_a_nonfinite_pattern(self):
        nonfinite = {"float16": ("7c00", "fc00", "7e00"), "bfloat16": ("7f80", "ff80", "7fc0"),
                     "float32": ("7f800000", "ff800000", "7fc00000"),
                     "float64": ("7ff0000000000000", "fff0000000000000", "7ff8000000000000")}
        for kind in FLOATS:
            contract, alias = self.bound_contract(kind, ["-0.1", "0.1"])
            with self.subTest(kind=kind, widening="negative zero"):
                refuse(lambda: validate_value(contract, select(alias,
                                                              "8" + "0" * (self.width_of(kind) - 1))),
                       where="$.value: negative zero is not admitted in this review representation")
            for token in nonfinite[kind]:
                with self.subTest(kind=kind, widening="nonfinite", token=token):
                    refuse(lambda: validate_value(contract, select(alias, token)),
                           where="$.value: nonfinite float")
            # An outward-rounded upper bound cannot reach the nonfinite patterns either.
            enormous, alias = self.bound_contract(kind, ["0", "9" * 20])
            for token in nonfinite[kind]:
                with self.subTest(kind=kind, bound="enlarged", token=token):
                    refuse(lambda: validate_value(enormous, select(alias, token)),
                           where="$.value: nonfinite float")

    def test_vb_only_a_float_domain_takes_the_outward_rounding_path(self):
        # Widening is a property of a domain that has a representable grid. The identical lexical
        # bounds stay exact mathematical limits on decimal, rational and every integer width, which
        # is also what test_vb_decimal_and_rational_never_take_a_float_path needs to stay true.
        contract = copy.deepcopy(self.structured)
        contract["types"] = dict(contract["types"])
        for name, base in (("DecimalBound", "decimal"), ("RationalBound", "rational")):
            contract["types"][name] = {"kind": "scalar", "base": base, "range": ["0", "0.1"]}
            contract["types"][name + "R"] = {"kind": "scalar", "base": base, "range": ["0", "1/10"]}
        for width in (8, 16, 32, 64):
            contract["types"]["Int" + str(width)] = {"kind": "scalar", "base": "int" + str(width),
                                                     "range": ["0", "10"]}
        # 0.100000001 sits between the declared limit and the float32 value the widening admits, so
        # admitting it on a non-float domain would mean the grid had leaked into the lexical domains.
        # Both tokens are asserted against all four bound types. The previous filter kept only
        # the pair whose lexical form matched the declared base, so two of the four rows were
        # lexical refusals that never reached the range rule this comment describes; the grid
        # below asserts every pairing and names the guard that answers it.
        lexical = {"decimal": "decimal requires canonical decimal string",
                   "rational": "rational requires canonical integer or reduced fraction"}
        between = (("0.100000001", "decimal"), ("100000001/1000000000", "rational"))
        for name, base in (("DecimalBound", "decimal"), ("RationalBound", "rational"),
                           ("DecimalBoundR", "decimal"), ("RationalBoundR", "rational")):
            for token, family in between:
                with self.subTest(type=name, token=token):
                    refuse(lambda: validate_value(contract, select(name, token)),
                           where="$.value: " + (lexical[base] if family != base
                                                else "numeric value outside declared range"))
        self.assertIsNone(validate_value(contract, select("DecimalBound", "0.1")))
        self.assertIsNone(validate_value(contract, select("RationalBoundR", "1/10")))
        for width in (8, 16, 32, 64):
            with self.subTest(int_width=width):
                self.assertIsNone(validate_value(contract, select("Int" + str(width), "10")))
                refuse(lambda: validate_value(contract, select("Int" + str(width), "11")),
                       where="$.value: numeric value outside declared range")
        # Derived statement of the same rule: the endpoints of a non-float range are returned
        # exactly as declared, while the float domains are the only ones that move.
        for base in ("decimal", "rational", "int8", "int16", "int32", "int64",
                     "uint8", "uint16", "uint32", "uint64"):
            self.assertEqual(range_endpoints(base, ["0", "0.1"], "$.value"),
                             (Fraction(0), Fraction(1, 10)), base + " must keep exact endpoints")
        self.assertEqual(range_endpoints("float32", ["0", "0.1"], "$.value"),
                         (Fraction(0), Fraction(13421773, 134217728)))
        for kind in FLOATS:
            self.assertEqual(float_span(kind, Fraction(0), Fraction(1, 3))[1],
                             float_ceil(kind, Fraction(1, 3)))
            self.assertGreater(float_ceil(kind, Fraction(1, 3)), Fraction(1, 3))
            self.assertLess(float_floor(kind, Fraction(1, 3)), Fraction(1, 3))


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
        refuse(lambda: validate_value(required_nullable, self.record_value(label=Ellipsis)),
               where="$.value: record has unknown or missing required field")
        # An optional field whose type is not nullable may be absent but never carries null.
        optional_bytes = self.with_field("blob", required=False)
        self.assertIsNone(validate_value(optional_bytes, self.record_value(blob=Ellipsis)))
        for value in (None, 0, True, "ab c", "abc"):
            with self.subTest(non_nullable=value):
                refuse(lambda: validate_value(self.structured, self.record_value(blob=value)),
                       where="$.value.blob: expected bounded lowercase hexadecimal octets")
        # Absence implies no default for a union or a list either.
        for field in ("items", "fixed", "metadata", "variant"):
            with self.subTest(required_field=field):
                refuse(lambda: validate_value(self.structured, self.record_value(**{field: Ellipsis})),
                       where="$.value: record has unknown or missing required field")
                # Each of these refuses one level down, at the field's own location, and the
                # guard that fires depends on the declared kind (list, map or union).
                refuse(lambda: validate_value(self.structured, self.record_value(**{field: None})),
                       where="$.value")

    def test_vb_fabricated_structural_members_are_refused(self):
        # Two guards answer fabrications and they answer differently: an undeclared *type* is
        # refused by the type lookup at ``$.type``, while a declared type carrying a value its
        # domain does not hold is refused at ``$.value``. The loop used to assert only that some
        # InvalidContract fired, so either answer satisfied it.
        for document in (select("Health", "warm"), select("Health", True),
                         select("Health", None), select("Health", "OK")):
            with self.subTest(fabricated=document["value"]):
                refuse(lambda: validate_value(self.fleet, document),
                       where="$.value: unknown enum symbol")
        for document in (select("Health", 0),):
            # A JSON number is refused by the structural schema before the enum rule is reached.
            with self.subTest(fabricated=document["value"]):
                refuse(lambda: validate_value(self.fleet, document), where="value:")
        for document in (select("NopeDeclaredType", "0"), select("nope", "0")):
            with self.subTest(fabricated=document["type"]):
                refuse(lambda: validate_value(self.fleet, document), where="$.type: unknown type")
        with self.subTest(fabricated=""):
            refuse(lambda: validate_value(self.fleet, select("", "0")), where="type:")
        for variant in ({"tag": "nope", "value": "1/3"}, {"tag": "reading"},
                        {"tag": "reading", "value": "1/3", "extra": 1}, {"tag": 0, "value": "1/3"},
                        {"value": "1/3"}, {"tag": "Reading", "value": "1/3"}, "reading",
                        ["reading", "1/3"]):
            with self.subTest(union=variant):
                refuse(lambda: validate_value(self.structured, self.record_value(variant=variant)),
                       where="$.value.variant: union requires known tag and exactly one value")
        for fields in ({"unknown": 1}, {}, ["not", "a", "map"]):
            with self.subTest(record=fields):
                refuse(lambda: validate_value(self.structured, select("Record", fields)),
                       where="$.value")
        for member in ("nope", "uint8", "temperature"):
            with self.subTest(member=member):
                refuse(lambda: validate_value(self.fleet,
                                              {"format": REVIEW_VALUE_FORMAT, "member": member,
                                               "value": "ok"}),
                       where="$.member: unknown member")
        with self.subTest(member=""):
            # The empty name never reaches the member lookup: the schema's identifier pattern
            # refuses it first, at the ``member`` location rather than at ``$.member``.
            refuse(lambda: validate_value(self.fleet,
                                          {"format": REVIEW_VALUE_FORMAT, "member": "",
                                           "value": "ok"}),
                   where="member:")
        # Operations and actions are not review-value selections; their declared types are.
        refuse(lambda: validate_value(fixture("stateful_config"),
                                      {"format": REVIEW_VALUE_FORMAT, "member": "set_mode",
                                       "value": "standard"}),
               where="$.member: select type for request/action values")

    def test_vb_declared_size_bounds_are_inclusive(self):
        bounds = (("Label", "x" * 64, "x" * 65), ("Blob", "ab" * 128, "ab" * 129),
                  ("List", ["0"] * 8, ["0"] * 9), ("Fixed", ["0"] * 3, ["0"] * 4))
        for kind, edge, past in bounds:
            with self.subTest(kind=kind, edge=True):
                self.assertIsNone(validate_value(self.structured, select(kind, edge)))
            with self.subTest(kind=kind, past=True):
                # Four kinds, four bounds: text bytes, hex octets, sequence length and array
                # length. The location is pinned; the reason clause is per-kind.
                refuse(lambda: validate_value(self.structured, select(kind, past)),
                       where="$.value")
        # A payload outside the declared byte bound must be refused before lexical scanning.
        with patch("oaif.value._lowercase_hex", side_effect=AssertionError("oversized octets were scanned")):
            refuse(lambda: validate_value(self.structured, select("Blob", "ab" * 129)),
                   where="$.value: expected bounded lowercase hexadecimal octets")
        for invalid in ("AB", "0g", "０a", "a"):
            refuse(lambda: validate_value(self.structured, select("Blob", invalid)),
                   where="$.value: expected bounded lowercase hexadecimal octets")
        # UTF-8 byte length, not code-point count, bounds text and map keys.
        emoji = "\U0001f600"
        self.assertIsNone(validate_value(self.structured, select("Label", emoji * 16)))
        refuse(lambda: validate_value(self.structured, select("Label", emoji * 17)),
               where="$.value: text exceeds UTF-8 byte limit or is not text")
        self.assertIsNone(validate_value(self.structured, select("Metadata", {"k" * 16: "a"})))
        refuse(lambda: validate_value(self.structured, select("Metadata", {"k" * 17: "a"})),
               where="$.value: map key exceeds byte limit")
        refuse(lambda: validate_value(self.structured,
                                      select("Metadata", {emoji + "k" * 13: "a"})),
               where="$.value: map key exceeds byte limit")
        self.assertIsNone(validate_value(self.structured,
                                         select("Metadata", {str(n): "a" for n in range(4)})))
        refuse(lambda: validate_value(self.structured,
                                      select("Metadata", {str(n): "a" for n in range(5)})),
               where="$.value: expected bounded object map")
        # Exact array length, empty sequence and every tensor axis bound.
        refuse(lambda: validate_value(self.structured, select("Fixed", ["0"] * 2)),
               where="$.value: array/sequence length violation")
        self.assertIsNone(validate_value(self.structured, select("List", [])))
        for shape, data in ((([2, 0], []), ([2, 2], ["0"] * 4), ([2, 1], ["0"] * 2))):
            with self.subTest(shape=shape):
                self.assertIsNone(validate_value(self.perception, select("Image",
                                                                        {"shape": shape, "data": data})))
        for shape, data in (([2, 3], ["0"] * 6), ([2, 2], ["0"] * 3), ([3, 2], ["0"] * 6),
                            ([1, 2], ["0"] * 2), ([True, 2], ["0"] * 4), ([2, 2], ["256"] * 4),
                            ([2], ["0"] * 4), ([2, 2, 1], ["0"] * 4)):
            with self.subTest(refused=shape):
                # Axis bound, rank and data count all answer here depending on the shape.
                refuse(lambda: validate_value(self.perception,
                                              select("Image", {"shape": shape, "data": data})),
                       where="$.value")
        for tensor in ({"shape": [2, 2]}, {"data": ["0"] * 4}, {}, "00", [["0"]]):
            with self.subTest(tensor=tensor):
                refuse(lambda: validate_value(self.perception, select("Image", tensor)),
                       where="$.value: tensor requires shape and flat data arrays")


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
        # OAIF-QA-002 MOVED THE FIRST REFUSAL IN THIS METHOD FROM THE DOCUMENT TO THE CONTRACT.
        # At base `oaif/contract.py` never read a tensor layout: validate() accepted a contract
        # declaring `layout: opaque`, and both old diagnostics surfaced only while `oaif/value.py`
        # walked a value document -- "$.binding: ..." from check_binding_reference at value.py:119
        # and "$.value: opaque layout needs a binding-specific value checker" at value.py:226.
        # core.md section 3 states "a declaration naming no binding is not an admitted opaque
        # layout", and the interface schema gives a tensor declaration no binding field to name
        # (kind, element, shape, layout under additionalProperties: false), so the contract is now
        # refused outright. value.py:156 runs validate(contract) BEFORE it reads any document, which
        # is precisely why the pins below carry a `types.<name>.layout` path instead of `$.binding`.
        contract_refusal = ("types.Image.layout: opaque tensor layout requires an exact binding "
                            "reference")
        # The contract-side guard needs no value document at all: the declaration alone is refused.
        # This is the guard owning a decision, not a document-side one arriving earlier.
        refuse(lambda: validate(opaque), where=contract_refusal)
        # Without a contract-side binding the contract is incomplete; the document's missing
        # reference is no longer the diagnostic that answers it.
        refuse(lambda: validate_value(opaque, select("Image", value)), where=contract_refusal)
        # A named binding in the document cannot repair the contract half. The pre-OAIF-QA-002 pin
        # here was "$.value: opaque layout needs a binding-specific value checker", raised by the
        # opaque limb in value.py; that limb is no longer reached through validate_value, because
        # the contract that would first have to be sound is refused. The refusal is unchanged in
        # kind -- the layout stays unevaluated -- only its owner and its path moved.
        refuse(lambda: validate_value(opaque, dict(select("Image", value), binding=good)),
               where=contract_refusal)
        # No document-side binding shape selects past the contract: absent, malformed, forged and
        # non-object references all stop at the same contract-side pin. Each pin was previously a
        # bare "refuses" with no path, so this narrows what the suite accepts, never widens it.
        for forged in ({}, {"id": good["id"]}, dict(good, extra=1), dict(good, id="Short"),
                       dict(good, id="org.example.Bad"), dict(good, version="01.0.0"),
                       dict(good, version="1.0"), dict(good, sha256="A" * 64),
                       dict(good, sha256="a" * 63), dict(good, id=None), [], None, 1):
            with self.subTest(forged=forged):
                refuse(lambda: validate_value(opaque, dict(select("Image", value), binding=forged)),
                       where=contract_refusal)
        # A reference attached to a selection with no layout obligation is refused too, and it is
        # STILL refused document-side: these three contracts carry no opaque layout, so the new
        # guard does not fire and value.py's orphan limb stays the first diagnostic.
        for contract, document in ((self.perception, dict(select("Image", value), binding=good)),
                                   (self.temperature, dict(select("float32", "41a00000"),
                                                           binding=good)),
                                   (self.structured, dict(select("bool", True), binding=good))):
            with self.subTest(orphan=document["type"]):
                refuse(lambda: validate_value(contract, document),
                       where="$.binding: a binding reference is only meaningful")
            with self.subTest(binding_independent_contract=document["type"]):
                # The same contract without the orphan reference validates: the guard is keyed on a
                # binding-dependent layout, not on tensors or on the presence of a binding pin.
                self.assertIs(validate(contract), contract)
        # The obligation is reached through nesting as well as through the selection, and the
        # contract-side refusal names the type that DECLARES the layout, not the type selected.
        # The pre-OAIF-QA-002 pin here was the document path "$.binding: opaque tensor layout
        # requires an exact binding reference", reached only after the contract had been accepted.
        nested = copy.deepcopy(self.structured)
        nested["types"]["Opaque"] = {"kind": "tensor", "element": "uint8",
                                     "shape": [2], "layout": "opaque"}
        nested["types"]["Holder"] = {"kind": "record",
                                     "fields": {"data": {"type": "Opaque", "required": True}}}
        nested_refusal = ("types.Opaque.layout: opaque tensor layout requires an exact binding "
                          "reference")
        refuse(lambda: validate(nested), where=nested_refusal)
        refuse(lambda: validate_value(nested, select("Holder", {"data": {"shape": [2],
                                                                      "data": ["0", "1"]}})),
               where=nested_refusal)
        # A binding-independent layout in the same tensor position stays admitted, so the new guard
        # owns exactly the binding-dependent case.
        self.assertIsNone(validate_value(self.perception, select("Image", value)))


    def test_vb_value_schema_refuses_unquoted_structural_numbers(self):
        validator = Draft202012Validator(self.schema)
        # Two guards answer an unquoted number, not one: a float is refused by the structural
        # reader at ``source`` before the schema is consulted, while an integer reaches the
        # schema's type rule at ``value``. Asserting only "some InvalidContract" let either
        # stand in for the other, so each case now names the location that answered it.
        #
        # Each case is a distinct JSON source token rather than a Python literal. As a dict key
        # the literal ``-0`` collapsed onto ``0`` (Ruff F601), so the negative-zero spelling was
        # declared but never exercised, and the loop tuple fed the same duplicate pair twice
        # (main-review #411). ``json.loads`` also parses ``-0`` to the integer zero, which is the
        # behaviour being pinned: the answering guard is chosen by the parsed kind, so both zero
        # spellings are carried separately with their own expected location.
        cases = (("1", "value:"), ("0", "value:"), ("-0", "value:"), ("1.5", "source:"),
                 ("-0.0", "source:"))
        for token, where in cases:
            document = json.loads('{"format": "%s", "type": "uint8", "value": %s}'
                                  % (REVIEW_VALUE_FORMAT, token))
            parsed = document["value"]
            with self.subTest(number_token=token):
                self.assertFalse(validator.is_valid(document),
                                 "a review value must be a quoted exact string, not a JSON number")
                refuse(lambda: validate_review_value(document), where=where)
        # The two zero spellings are only distinct as source text, so the collapse is asserted
        # rather than assumed: were that ever to change, the case list above stops being a
        # description of two paths and would need re-deriving.
        self.assertEqual(json.loads('{"v": -0}')["v"], 0)
        self.assertIsInstance(json.loads('{"v": -0.0}')["v"], float)
        for value in ("1", True, None, "3c00", {}, [], "0x1f"):
            document = {"format": REVIEW_VALUE_FORMAT, "type": "uint8", "value": value}
            with self.subTest(allowed=value):
                self.assertTrue(validator.is_valid(document))
        # The second key of a oneOf branch and an unknown property are both root-level schema
        # failures; a malformed identifier is refused at that identifier's own location. The
        # expected location is stated per case rather than assumed to be one guard.
        for key, where in (({"member": "temperature "}, "member:"),
                           ({"type": "uint8", "member": "temperature"}, "$:"),
                           ({"type": ""}, "type:"),
                           ({"type": "uint8 "}, "type:"),
                           ({"type": "1uint"}, "type:"),
                           ({"type": "u" * 81}, "type:"),
                           ({"binding": {"id": "org.example.b", "version": "1.0",
                                         "sha256": "a" * 64}}, "$:"),
                           ({"unknown": 1}, "$:")):
            document = {"format": REVIEW_VALUE_FORMAT, "value": "1"}
            document.update(key)
            with self.subTest(refused=key):
                self.assertFalse(validator.is_valid(document))
                refuse(lambda: validate_review_value(document), where=where)


if __name__ == "__main__":
    unittest.main()
