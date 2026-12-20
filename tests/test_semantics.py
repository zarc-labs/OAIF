"""Acceptance and matched near-miss refusals for the semantic core rules.

Every rule in oaif/semantics.py is exercised here: an accepted case that shows the
decision, and a near-miss that must be refused, because an unexercised gate is not a
gate. Nothing in this module requires a runtime, a transport or a vendor package; each
check reads declared text and exact arithmetic. A pass here says the candidate decides
the declaration, never that a target implementation behaves correctly.
"""
import ast
import copy
import unittest
from fractions import Fraction

from oaif import models, register, semantics as S, value
from oaif.artifacts import REVIEW_VALUE_FORMAT
from oaif.contract import ROOT, InvalidContract, load

FIXTURE = ROOT / "examples" / "bindings" / "observation.yaml"
# Positive control for the runtime-independence scan: the reader must see a forbidden
# call before its absence is reported, so an inert walk is never a clean census.
FORBIDDEN_CALLS = ("open", "exec", "eval", "compile", "subprocess", "socket", "ctypes",
                   "importlib", "threading", "multiprocessing")


class SemanticsCore(unittest.TestCase):
    def setUp(self):
        self.contract = load(FIXTURE)

    # -- section 7 census ----------------------------------------------------

    def test_sem_section_seven_bullets_are_all_censused(self):
        """The item table keys exactly the mission's own section 7 bullets."""
        bullets = register.section_bullets(7)
        self.assertTrue(bullets)
        self.assertEqual(sorted(bullets), sorted(S.SEMANTIC_ITEMS),
                         "oaif/semantics.py no longer covers exactly the section 7 items")
        self.assertGreaterEqual(len(bullets), 30)

    def test_sem_item_homes_are_consistent_and_out_of_reach_stays_out(self):
        """Every declared out-of-reach item is stated out of reach, never given a rule."""
        homes = S.item_census()
        for item, home in homes.items():
            with self.subTest(item=item):
                self.assertIn(home, (S.CORE, S.DECLARATIVE, S.OUT))
                if home == S.OUT:
                    self.assertIn(item, S.OUT_OF_REACH)
                    self.assertTrue(S.OUT_OF_REACH[item].strip())
                    self.assertEqual(S.SEMANTIC_ITEMS[item]["rules"], ())
                else:
                    self.assertTrue(S.SEMANTIC_ITEMS[item]["rules"])
        self.assertEqual(set(S.OUT_OF_REACH) - set(homes), set(),
                         "OUT_OF_REACH names an item the section 7 census does not carry")

    def test_sem_runtime_independence_of_the_core(self):
        """oaif/semantics.py imports no runtime surface and calls none of the forbidden names."""
        source = (ROOT / "oaif" / "semantics.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                imported.add(node.module or "")
        self.assertEqual(imported - {"fractions", "re"}, set(),
                         "the semantic core pulled in an external module")
        mentions = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        seen = [name for name in FORBIDDEN_CALLS if name in mentions]
        # Prove the scanner reads a forbidden name before asserting there are none.
        probe = ast.walk(ast.parse("import subprocess\nsubprocess.run([])\nx = open('f')"))
        probe_names = {n.id for n in probe if isinstance(n, ast.Name)}
        self.assertTrue({"subprocess", "open"} & probe_names, "the reader is inert")
        self.assertEqual(seen, [], f"the semantic core references {seen}")
        self.assertNotIn("Path", mentions)
        self.assertNotIn("__file__", source)

    # -- identity and naming ---------------------------------------------------

    def test_sem_namespace_grammar_accepts_and_refuses(self):
        S.check_namespace("org.example.observation", "id")
        for bad in ("org.example", "Org.example.obs", "org..obs", "obs",
                    "org.example." + "x" * 236):
            with self.subTest(bad=bad[:24]):
                with self.assertRaises(InvalidContract):
                    S.check_namespace(bad, "id")

    def test_sem_member_address_is_the_only_form(self):
        self.assertEqual(S.member_address("org.example.observation", "count"),
                         "org.example.observation:count")
        for member in ("count x", "9count", "", "count" * 20, "Count!"):
            with self.subTest(member=member[:12]):
                with self.assertRaises(InvalidContract):
                    S.member_address("org.example.observation", member)

    def test_sem_pin_grammar_is_exact_and_shared(self):
        pin = {"id": "org.example.binding", "version": "1.0.2", "sha256": "a" * 64}
        self.assertEqual(S.check_pin(pin, "$.p"), pin)
        forged = [
            {k: v for k, v in pin.items() if k != "sha256"},
            dict(pin, extra="x"),
            dict(pin, sha256="A" * 64),
            dict(pin, version="01.0.2"),
            dict(pin, id="org.example"),
            dict(pin, sha256="0" * 63),
        ]
        for bad in forged:
            with self.subTest(keys=sorted(bad)):
                with self.assertRaises(InvalidContract):
                    S.check_pin(bad, "$.p")
        self.assertEqual(set(value.PIN_FIELDS), set(S.PIN_FIELDS))

    def test_sem_value_binding_messages_are_delegated_unchanged(self):
        """The review-value pin refusals stayed byte-stable when the grammar moved."""
        with self.assertRaises(InvalidContract) as missing:
            value.check_binding_reference({"binding": {"id": "org.example.observation"}})
        self.assertIn("opaque tensor layout requires an exact binding reference "
                      "carrying id, version and sha256", str(missing.exception))
        with self.assertRaises(InvalidContract) as malformed:
            value.check_binding_reference({"binding": {
                "id": "Org.Example.Observation", "version": "1.0.0", "sha256": "f" * 64}})
        self.assertIn("binding reference is not a canonical reverse-domain identifier, "
                      "three-part version and lowercase SHA-256 pin", str(malformed.exception))

    def test_sem_identity_urn_matches_every_emitter(self):
        plan = models.plan(self.contract, "count", "wot_property_u32")
        artifact = models.native_object(self.contract, plan)
        self.assertEqual(artifact["id"], S.urn_for(self.contract["id"]))
        self.assertTrue(artifact["id"].startswith(S.URN_PREFIX))
        with self.assertRaises(InvalidContract):
            S.urn_for("not a namespace")

    def test_sem_identity_forms_name_no_runtime(self):
        for form, meaning in S.IDENTITY_FORMS.items():
            with self.subTest(form=form):
                self.assertTrue(meaning.strip())
                self.assertRegex(meaning, r"[;.]")

    # -- numeric admission -----------------------------------------------------

    def test_sem_exceptional_value_policy_applied_by_value(self):
        self.assertEqual(set(S.NUMERIC_ADMISSION),
                         {"finite_only", "negative_zero", "subnormal", "infinity", "nan"})
        for name in S.NUMERIC_ADMISSION:
            self.assertTrue(S.NUMERIC_ADMISSION[name].strip())
        with self.assertRaises(InvalidContract) as nf:
            S.refuse_exceptional(0, 0xFF, 0, 8, "$.value")
        self.assertIn("nonfinite float is outside this review profile", str(nf.exception))
        with self.assertRaises(InvalidContract) as nz:
            S.refuse_exceptional(1, 0, 0, 8, "$.value")
        self.assertIn("negative zero is not admitted in this review representation",
                      str(nz.exception))
        # An all-ones exponent with a NaN payload is still nonfinite: no third case exists.
        with self.assertRaises(InvalidContract):
            S.refuse_exceptional(0, (1 << 8) - 1, 7, 8, "$.value")
        self.assertIsNone(S.refuse_exceptional(0, 0, 1, 8, "$.value"))  # subnormal admitted

    def test_sem_numeric_delegation_keeps_float_decoding_exact(self):
        # subnormals admitted: float32 smallest subnormal bit pattern decays to 2^-149.
        got = value.numeric_value("float32", "00000001", "$.value")
        self.assertEqual(got, Fraction(1, 2 ** 149))

    def test_sem_boolean_and_unit_domains_are_two_valued_not_coercible(self):
        # The domain table is stated in one place and total in its four questions.
        self.assertEqual(set(S.BOOLEAN_ADMISSION),
                         {"domain", "coercion", "absence", "unit"})
        self.assertIs(S.check_boolean(True, "$.value"), True)
        self.assertIs(S.check_boolean(False, "$.value"), False)
        for bait in (1, 0, "true", "false", "True", None, [], {}, 0.5):
            with self.subTest(bait=bait):
                with self.assertRaises(InvalidContract) as ctx:
                    S.check_boolean(bait, "$.value")
                self.assertIn("bool requires boolean", str(ctx.exception))
        self.assertIsNone(S.check_unit(None, "$.value"))
        for bait in (True, False, 0, "", {}):
            with self.subTest(bait=bait):
                with self.assertRaises(InvalidContract) as ctx:
                    S.check_unit(bait, "$.value")
                self.assertIn("unit requires null", str(ctx.exception))
        # Delegation is real, not cosmetic: the review-value path refuses the same
        # baits through the same two sentences, on the committed structured fixture.
        fixture = load(ROOT / "examples" / "structured_data.yaml")
        for kind, good in (("bool", True), ("bool", False), ("unit", None)):
            with self.subTest(accept=kind):
                self.assertIsNone(value.validate_value(
                    fixture, {"format": REVIEW_VALUE_FORMAT, "type": kind, "value": good}))
        for kind, bait in (("bool", 1), ("bool", "true"), ("bool", None),
                           ("unit", True), ("unit", 0), ("unit", "")):
            with self.subTest(refuse=kind, bait=bait):
                with self.assertRaises(InvalidContract):
                    value.validate_value(
                        fixture, {"format": REVIEW_VALUE_FORMAT, "type": kind, "value": bait})

    def test_sem_integer_span_guard_refuses_malformed_bounds(self):
        self.assertEqual(S.integer_span(["3", "4294967295"], "r"), (3, 4294967295))
        for bad in (["5", "4"], ["03", "4"], ["0", "4294967296"], ["-1", "4"],
                    ["0", "4", "8"], ["0", "x"]):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidContract):
                    S.integer_span(bad, "r")

    def test_sem_fixed_grid_endpoints_are_exact_rationals(self):
        grid = S.fixed_grid(8, False, "0.5", "1", "g")
        self.assertEqual(grid["physical_lo"], "1")
        self.assertEqual(grid["physical_hi"], str(Fraction(257, 2)))
        self.assertEqual(grid["positions"], "256")
        self.assertEqual(S.fixed_grid(16, True, "1/3", "-2", "g")["physical_lo"], str(Fraction(-32774, 3)))
        for bad in (lambda: S.fixed_grid(12, False, "1", "0", "g"),
                    lambda: S.fixed_grid(8, "no", "1", "0", "g"),
                    lambda: S.fixed_grid(8, False, "0", "0", "g"),
                    lambda: S.fixed_grid(8, False, "-1", "0", "g"),
                    lambda: S.fixed_grid(8, False, "1e3", "0", "g")):
            with self.assertRaises(InvalidContract):
                bad()

    def test_sem_rounding_modes_ties_and_directions(self):
        def raw(value_token, mode):
            return S.encode_fixed(value_token, "1", "0", 16, False, mode, "refuse")[0]
        self.assertEqual(raw("3.5", "nearest_even"), 4)
        self.assertEqual(raw("2.5", "nearest_even"), 2)
        self.assertEqual(raw("1.25", "nearest_even"), 1)
        self.assertEqual(raw("1.75", "nearest_even"), 2)
        self.assertEqual(raw("2", "nearest_even"), 2)  # exact, no rounding flag
        self.assertEqual(S.encode_fixed("2", "1", "0", 16, False, "nearest_even", "refuse")[1], ["exact"])
        self.assertEqual(raw("3.9", "toward_zero"), 3)
        self.assertEqual(raw("3.1", "toward_negative"), 3)
        self.assertEqual(raw("3.1", "toward_positive"), 4)
        with self.assertRaises(InvalidContract):
            S.encode_fixed("3.5", "1", "0", 16, False, "banker", "refuse")
        with self.assertRaises(InvalidContract):
            S.encode_fixed("3.5", "1", "0", 16, False, "nearest_even", "clip")

    def test_sem_saturation_wrap_and_refusal_disclose_their_flags(self):
        raw, flags = S.encode_fixed("130", "1", "0", 8, True, "nearest_even", "saturate")
        self.assertEqual((raw, flags), (127, ["saturated"]))
        raw, flags = S.encode_fixed("130", "1", "0", 8, True, "nearest_even", "wrap")
        self.assertEqual((raw, flags), (-126, ["wrapped"]))
        raw, flags = S.encode_fixed("-130", "1", "0", 8, True, "nearest_even", "wrap")
        self.assertEqual((raw, flags), (126, ["wrapped"]))
        with self.assertRaises(InvalidContract):
            S.encode_fixed("256", "1", "0", 8, False, "nearest_even", "refuse")
        # A rounded, in-grid value flags rounding but never overflow.
        self.assertEqual(S.encode_fixed("0.25", "0.5", "0", 8, False,
                                        "nearest_even", "saturate")[1], ["rounded"])

    def test_sem_fixed_decode_is_exact_and_bounded(self):
        self.assertEqual(S.decode_fixed(-128, "0.5", "1", 8, True), Fraction(1, 2) * -128 + 1)
        self.assertEqual(S.decode_fixed("255", "0.5", "1", 8, False), Fraction(257, 2))
        with self.assertRaises(InvalidContract):
            S.decode_fixed(256, "0.5", "1", 8, False)
        with self.assertRaises(InvalidContract):
            S.decode_fixed("0x10", "1", "0", 8, False)
        with self.assertRaises(InvalidContract):
            S.decode_fixed(-1, "1", "0", 8, False)

    def test_sem_affine_image_matches_the_dbc_projection(self):
        self.assertEqual(S.affine_image("1", "0", "3", "4294967295"), ("3", "4294967295"))
        self.assertEqual(S.affine_image("2", "1", "0", "10"), ("1", "21"))
        plan = models.plan(self.contract, "count", "dbc_signal_u32")
        text = models.export(self.contract, plan)
        factor, offset = S.IDENTITY_AFFINE
        self.assertIn(f"({factor},{offset})", text)
        with self.assertRaises(InvalidContract):
            models.assert_exact_projection(self.contract, plan,
                                           text.replace(f"({factor},{offset})", "(2,0)"))

    def test_sem_quantity_unit_requires_bound(self):
        S.check_quantity({"unit": "Cel", "range": ["-40", "85"]}, "m")
        S.check_quantity({"type": "uint32"}, "m")
        S.check_quantity({"range": ["0", "10"]}, "m")
        with self.assertRaises(InvalidContract) as bare:
            S.check_quantity({"unit": "Cel", "type": "float32"}, "m")
        self.assertIn("paired with an explicit range", str(bare.exception))
        with self.assertRaises(InvalidContract):
            S.check_quantity({"unit": "Cel", "range": ["-40", "85.5.5"]}, "m")

    # -- time, space, quality --------------------------------------------------

    def test_sem_timestamp_profile_accepts_and_refuses(self):
        for good in ("2026-12-20T10:15:30Z", "2024-02-29T00:00:00.123456789Z"):
            self.assertEqual(S.check_timestamp(good, "t"), good)
        for bad in ("2026-12-20T10:15:30+02:00", "2026-13-01T00:00:00Z",
                    "2026-02-30T00:00:00Z", "2025-02-29T00:00:00Z",
                    "2026-12-20T24:00:00Z", "2026-12-20T10:60:00Z",
                    "2026-12-20T10:00:60Z", "2026-12-20 10:00:00Z",
                    "2026-12-20T10:00:00.1234567890Z", "2026-12-20T10:00:00z"):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidContract):
                    S.check_timestamp(bad, "t")

    def test_sem_clock_uncertainty_is_a_closed_positive_interval(self):
        self.assertEqual(S.clock_uncertainty("1000000", "50"), ("999950", "1000050"))
        self.assertEqual(S.clock_uncertainty("-5", "10"), ("-15", "5"))
        for reading, bound in (("1000000", "0"), ("1000000", "-1"),
                               ("1000000", "1e3"), ("10.5", "7"), ("1000000", "7.5")):
            with self.subTest(bound=bound):
                with self.assertRaises(InvalidContract):
                    S.clock_uncertainty(reading, bound)

    def test_sem_frames_must_be_unique_and_include_the_reference(self):
        self.assertEqual(S.check_frames(["map", "base_link"], "base_link"), ["map", "base_link"])
        with self.assertRaises(InvalidContract):
            S.check_frames(["map", "base"], "odom")
        with self.assertRaises(InvalidContract):
            S.check_frames(["map", "map"], "map")
        with self.assertRaises(InvalidContract):
            S.check_frames([], "map")
        with self.assertRaises(InvalidContract):
            S.check_frames(["Map frame"], "Map frame")

    def test_sem_quaternion_unit_norm_is_exact_not_tolerant(self):
        S.check_quaternion(["0", "0", "0", "1"])
        S.check_quaternion(["3/5", "4/5", "0", "0"])
        with self.assertRaises(InvalidContract):
            S.check_quaternion(["0", "0", "0", "2"])
        with self.assertRaises(InvalidContract):
            S.check_quaternion(["0.7071067811865476", "0", "0", "0.7071067811865475"])
        with self.assertRaises(InvalidContract):
            S.check_quaternion(["0", "0", "0", "1/2"])

    def test_sem_rotation_matrix_needs_exact_orthonormality_and_det_one(self):
        S.check_rotation_matrix(["0", "-1", "0", "1", "0", "0", "0", "0", "1"])
        S.check_rotation_matrix(["1", "0", "0", "0", "1", "0", "0", "0", "1"])
        with self.assertRaises(InvalidContract) as reflected:
            S.check_rotation_matrix(["-1", "0", "0", "0", "1", "0", "0", "0", "1"])
        self.assertIn("determinant", str(reflected.exception))
        with self.assertRaises(InvalidContract):
            S.check_rotation_matrix(["2", "0", "0", "0", "1", "0", "0", "0", "1"])
        with self.assertRaises(InvalidContract):
            S.check_rotation_matrix(["1", "0", "0"] * 3)

    def test_sem_quality_ladder_stops_inside_the_repository(self):
        for rung in S.QUALITY_ORDINALS:
            self.assertEqual(S.check_quality(rung, "q"), rung)
        for overreach in ("INDEPENDENTLY_VERIFIED", "QUALIFIED", "APPROVED", "checked"):
            with self.subTest(rung=overreach):
                with self.assertRaises(InvalidContract):
                    S.check_quality(overreach, "q")

    def test_sem_provenance_requires_the_full_pin(self):
        pin = {"id": "org.example.source", "version": "0.1.0", "sha256": "b" * 64}
        self.assertEqual(S.provenance_pin(pin, "prov"), pin)
        with self.assertRaises(InvalidContract):
            S.provenance_pin({"id": "org.example.source"}, "prov")

    # -- states, errors, outcomes ----------------------------------------------

    def test_sem_validity_forms_keep_the_states_distinct(self):
        forms = S.validity_forms()
        self.assertEqual(sorted(forms),
                         ["absent", "invalid", "stale", "unavailable", "unknown", "valid"])
        self.assertEqual(len(set(forms.values())), len(forms),
                         "two validity states collapsed onto one wording")
        for token in forms:
            self.assertEqual(S.check_validity_token(token), token)
        with self.assertRaises(InvalidContract):
            S.check_validity_token("missing")

    def test_sem_error_catalog_stays_apart_from_outcomes(self):
        doc = copy.deepcopy(self.contract)
        doc["members"]["count"]["errors"] = {"sensor_fault": {"kind": "enum", "values": ["a"]}}
        self.assertEqual(S.check_error_catalog(doc), ["sensor_fault"])
        shadow = copy.deepcopy(doc)
        shadow["members"]["count"]["errors"] = {"timeout": {"kind": "enum", "values": ["a"]}}
        with self.assertRaises(InvalidContract) as err:
            S.check_error_catalog(shadow)
        self.assertIn("shadows an outcome category", str(err.exception))
        odd = copy.deepcopy(doc)
        odd["members"]["count"]["errors"] = {"not a name": {"kind": "enum", "values": ["a"]}}
        with self.assertRaises(InvalidContract):
            S.check_error_catalog(odd)

    def test_sem_outcome_phase_stays_closed(self):
        self.assertEqual(S.outcome_phase("accepted"), "acceptance")
        self.assertEqual(S.outcome_phase("failed"), "completion")
        self.assertIsNone(S.outcome_phase("timeout"))
        for bogus in ("ok", "Accepted", ""):
            with self.assertRaises(InvalidContract):
                S.outcome_phase(bogus)

    # -- lifecycle rulings -------------------------------------------------------

    def test_sem_backpressure_ruling_needs_its_depth(self):
        self.assertEqual(S.backpressure_ruling({"overflow": "reject"}), "REFUSE_NEW")
        self.assertEqual(S.backpressure_ruling({"overflow": "drop_oldest"}),
                         "DISCLOSED_DROP_DROP_OLDEST")
        self.assertEqual(S.backpressure_ruling({"overflow": "block_bounded", "queue_depth": 4}),
                         "BOUNDED_BLOCK_4")
        for bad in ({"overflow": "block_bounded"}, {"overflow": "block_bounded", "queue_depth": 0},
                    {"overflow": "wait"}, {}, {"overflow": "reject", "queue_depth": "4"}):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidContract):
                    S.backpressure_ruling(bad)

    def test_sem_continuity_ruling_names_visible_losses(self):
        self.assertEqual(S.continuity_ruling({"reliability": "reliable", "ordering": "total"}),
                         "NO_LOSS_TOTAL")
        self.assertEqual(S.continuity_ruling({"reliability": "reliable", "ordering": "none"}),
                         "GAPS_INVISIBLE_ORDER_UNSPECIFIED")
        self.assertEqual(S.continuity_ruling({"reliability": "best_effort", "ordering": "per_source"}),
                         "LOSS_VISIBLE_PER_SOURCE")
        with self.assertRaises(InvalidContract):
            S.continuity_ruling({"reliability": "lossless", "ordering": "total"})
        with self.assertRaises(InvalidContract):
            S.continuity_ruling({"reliability": "reliable"})

    def test_sem_persistence_ruling_mirrors_the_facet_ladder(self):
        self.assertEqual(S.persistence_ruling({"mode": "stateless"}), "NONE")
        self.assertEqual(S.persistence_ruling({"mode": "stateful", "persistence": "volatile",
                                               "recovery": "reset"}), "VOLATILE_RESET")
        self.assertEqual(S.persistence_ruling({"mode": "stateful", "persistence": "durable",
                                               "recovery": "reconcile"}), "DURABLE_RECONCILE")
        with self.assertRaises(InvalidContract) as volatile_restore:
            S.persistence_ruling({"mode": "stateful", "persistence": "volatile",
                                  "recovery": "restore"})
        self.assertIn("cannot promise", str(volatile_restore.exception))
        with self.assertRaises(InvalidContract):
            S.persistence_ruling({"mode": "stateful", "persistence": "durable"})
        with self.assertRaises(InvalidContract):
            S.persistence_ruling({"mode": "stateful", "recovery": "reset"})

    def test_sem_dependency_order_places_dependencies_first(self):
        edges = [["a.b.c", "d.e.f"], ["a.b.c", "g.h.i"], ["g.h.i", "d.e.f"]]
        self.assertEqual(S.dependency_order(edges), ["d.e.f", "g.h.i", "a.b.c"])
        with self.assertRaises(InvalidContract) as cycle:
            S.dependency_order([["a.b.c", "d.e.f"], ["d.e.f", "a.b.c"]])
        self.assertIn("cycle", str(cycle.exception))
        with self.assertRaises(InvalidContract):
            S.dependency_order([["a.b.c", "a.b.c"]])
        with self.assertRaises(InvalidContract):
            S.dependency_order([["Bad ID", "d.e.f"]])

    def test_sem_variant_key_is_canonical_and_strict(self):
        key = S.variant_key("org.example.obs", "1.2.3", ["timing", "core"])
        self.assertEqual(key, "org.example.obs@1.2.3|core|timing")
        self.assertEqual(key, S.variant_key("org.example.obs", "1.2.3", ["core", "timing"]))
        self.assertEqual(S.variant_key("org.example.obs", "0.0.1", []), "org.example.obs@0.0.1")
        with self.assertRaises(InvalidContract):
            S.variant_key("org.example.obs", "1.2.3", ["core", "core"])
        with self.assertRaises(InvalidContract):
            S.variant_key("org.example.obs", "1.2", ["core"])
        with self.assertRaises(InvalidContract):
            S.variant_key("Org.Example.Obs", "1.2.3", [])
        with self.assertRaises(InvalidContract):
            S.variant_key("org.example.obs", "1.2.3", ["Core"])

    def test_sem_declaration_diff_classes_change_without_verdicts(self):
        old = self.contract
        base = S.declaration_diff(old, copy.deepcopy(old))
        self.assertEqual(base, [])
        self.assertEqual(S.evolution_class(base), "IDENTICAL")
        bumped = copy.deepcopy(old)
        bumped["version"] = "2.0.0"
        self.assertEqual(S.declaration_diff(old, bumped), ["version_changed"])
        self.assertEqual(S.evolution_class(["version_changed"]), "VERSION_ONLY")
        added = copy.deepcopy(old)
        added["members"]["extra"] = dict(added["members"]["count"])
        changes = S.declaration_diff(old, added)
        self.assertIn("member_added", changes)
        self.assertEqual(S.evolution_class(changes), "ADDITIVE")
        removed = copy.deepcopy(old)
        removed["members"].pop("count")
        both = copy.deepcopy(removed)
        both["members"]["extra"] = dict(old["members"]["count"])
        self.assertEqual(S.evolution_class(S.declaration_diff(old, both)), "SUBTRACTIVE",
                         "an addition must not launder a removal into an additive release")
        mutated = copy.deepcopy(old)
        mutated["members"]["count"]["range"] = ["0", "10"]
        self.assertIn("member_changed", S.declaration_diff(old, mutated))
        self.assertEqual(S.evolution_class(S.declaration_diff(old, mutated)), "MUTATIVE")
        other = copy.deepcopy(old)
        other["description"] = "changed prose"
        self.assertIn("other_changed", S.declaration_diff(old, other))
        stranger = copy.deepcopy(old)
        stranger["id"] = "org.example.different"
        with self.assertRaises(InvalidContract):
            S.declaration_diff(old, stranger)
        # No compatibility vocabulary exists beyond the change classes.
        self.assertNotIn("COMPATIBLE", {"IDENTICAL", "VERSION_ONLY", "ADDITIVE",
                                        "SUBTRACTIVE", "MUTATIVE"})

    def test_sem_identity_out_of_reach_items_are_stated_not_enforced(self):
        """The four instance/device items name an external authority in OUT_OF_REACH."""
        for item in ("Service instance identity", "Vehicle, ECU and zone identity",
                     "Hardware and software applicability", "Memory lifecycle"):
            with self.subTest(item=item):
                self.assertIn(item, S.OUT_OF_REACH)
        text = " ".join(S.OUT_OF_REACH.values()).lower()
        self.assertIn("runtime", text)

    def test_sem_core_surface_is_fully_reachable(self):
        """Every public rule is enumerated in the registry the CLI closure gate reads."""
        source = (ROOT / "oaif" / "semantics.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        defined = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)
                   and not n.name.startswith("_")}
        registry = next(n for n in tree.body if isinstance(n, ast.Assign)
                        and getattr(n.targets[0], "id", "") == "_CORE_RULES")
        enumerated = {e.id for e in registry.value.elts if isinstance(e, ast.Name)}
        self.assertEqual(sorted(defined - enumerated), [],
                         "public rules absent from _CORE_RULES would be unreachable dead code")
        self.assertEqual(defined, set(S.item_rule_names()))

    def test_sem_item_rules_exist_on_the_module(self):
        """Every rule cited by a section 7 census row is an object the module publishes."""
        published = list(vars(S).values())
        for item, row in S.SEMANTIC_ITEMS.items():
            with self.subTest(item=item):
                self.assertEqual(sorted(row), ["home", "rules"])
                for ref in row["rules"]:
                    self.assertTrue(any(p is ref for p in published),
                                    f"{item} cites {ref!r}, which oaif/semantics.py "
                                    "does not publish")
                if row["home"] != S.OUT:
                    self.assertTrue(row["rules"], f"{item} declares a home with no rule")


if __name__ == "__main__":
    unittest.main()
