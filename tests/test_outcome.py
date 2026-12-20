"""Outcome vocabulary gate: code, schema and specification/core.md must agree."""
import re
import unittest

from oaif.contract import ROOT, InvalidContract, load, read_local_schema, validate
from oaif.outcome import (ACCEPTANCE, CATEGORIES, COMPLETION, OUTCOME_KINDS, OUTCOMES,
                          check, check_member, reported_at)

EX = ROOT / "examples"
# specification/core.md:77 is the only normative enumeration of the categories.
SENTENCE = re.compile(r"Common outcome categories:[ \t]*([a-z]+(?:,[ \t]*[a-z]+)*)\.")

def spec_categories():
    """Parse the closed list from the specification; never duplicate it in this file."""
    text = (ROOT / "specification" / "core.md").read_text(encoding="utf-8")
    m = SENTENCE.search(text)
    if m is None:
        raise AssertionError("specification/core.md no longer declares the sentence "
                             "'Common outcome categories: ...'; read core section 4 and change the "
                             "vocabulary deliberately instead of letting it drift")
    found = [x.strip() for x in m[1].split(",")]
    if len(found) != len(set(found)):
        raise AssertionError("specification/core.md repeats an outcome category")
    return found

def contract(name):
    return load(EX / (name+".yaml"))

class Vocabulary(unittest.TestCase):
    def test_code_equals_specification(self):
        self.assertEqual(list(CATEGORIES), spec_categories())
    def test_count(self):
        # 12 is kept as a literal on purpose. test_code_equals_specification already binds the code
        # list to the list parsed from specification/core.md, so an edit that removes a category from
        # both halves the vocabulary and keeps that gate green; this figure is the only tripwire for
        # that coordinated shrink. Deriving it from either side would make the check tautological.
        self.assertEqual(len(spec_categories()), 12)
        self.assertEqual(len(CATEGORIES), 12)
        self.assertEqual(len(OUTCOMES), len(CATEGORIES))
    def test_meanings_are_distinct_and_make_no_claims(self):
        self.assertEqual(sorted(OUTCOMES), sorted(spec_categories()))
        meanings = [OUTCOMES[c] for c in spec_categories()]
        self.assertTrue(all(isinstance(m, str) and m for m in meanings))
        self.assertEqual(len(set(meanings)), len(meanings))
        for m in meanings:
            lowered = m.lower()
            for word in ("certif", "accredit", "compliant", "compliance", "independent review"):
                self.assertNotIn(word, lowered)
    def test_schema_agrees_with_code(self):
        s = read_local_schema("interface.schema.json")
        self.assertEqual(s["$defs"]["outcome"]["enum"], list(CATEGORIES))
        for variant in s["$defs"]["member"]["oneOf"]:
            kind = variant["properties"]["kind"]["const"]
            declared = variant["properties"].get("outcomes")
            with self.subTest(kind=kind):
                if kind in OUTCOME_KINDS:
                    self.assertEqual(declared["type"], "array")
                    self.assertEqual(declared["items"], {"$ref": "#/$defs/outcome"})
                    self.assertEqual(declared["minItems"], 1)
                    self.assertEqual(declared["maxItems"], len(CATEGORIES))
                    self.assertTrue(declared["uniqueItems"])
                else:
                    # core.md:74-75: an event is a fact and a stream is samples, so neither
                    # has a request result to declare.
                    self.assertIsNone(declared)
    def test_phases_from_core_section_four(self):
        # core.md:73 names acceptance/rejection and terminal success/failure/cancellation.
        self.assertEqual(len(ACCEPTANCE), 2)
        self.assertEqual(len(COMPLETION), 3)
        self.assertFalse(set(ACCEPTANCE) & set(COMPLETION))
        self.assertTrue(set(ACCEPTANCE) | set(COMPLETION) < set(CATEGORIES))
        for name in CATEGORIES:
            with self.subTest(name=name):
                if name in ACCEPTANCE:
                    self.assertEqual((reported_at(name, "acceptance"), reported_at(name, "completion")), (True, False))
                elif name in COMPLETION:
                    self.assertEqual((reported_at(name, "acceptance"), reported_at(name, "completion")), (False, True))
                else:
                    # core.md:77 leaves the remaining categories unphased.
                    self.assertTrue(reported_at(name, "acceptance") and reported_at(name, "completion"))
    def test_phase_and_kind_rules_stay_spec_anchored(self):
        # If these sentences move, the phase and member-kind rules below need re-derivation.
        text = (ROOT / "specification" / "core.md").read_text(encoding="utf-8")
        for clause in ("async returns acceptance/handle semantics and later terminal outcome",
                       "terminal success/failure/cancellation; distinct acceptance/rejection and completion",
                       "| property | type, access | Read returns a value or error",
                       "Notification of a fact, no implied request/result",
                       "A series of typed samples",
                       "a successful transport response never implies domain success"):
            with self.subTest(clause=clause):
                self.assertIn(clause, text)
        self.assertEqual(sorted(OUTCOME_KINDS), sorted(["action", "operation", "property"]))

class Categories(unittest.TestCase):
    def test_accept_every_category(self):
        for name in spec_categories():
            with self.subTest(category=name):
                self.assertIn(name, OUTCOMES)
                self.assertEqual(check(name, "$.outcomes"), name)
    def test_refuse_unknown_category(self):
        for bad in ("magic", "Accepted", "accept", "succeded", "success", "ok", "timeout ", "conflicts"):
            with self.subTest(category=bad):
                self.assertRaises(InvalidContract, check, bad, "$.outcomes")
    def test_refuse_wrong_type(self):
        for bad in (7, True, 1.5, ["accepted"], {"category": "accepted"}, b"accepted"):
            with self.subTest(category=repr(bad)):
                self.assertRaises(InvalidContract, check, bad, "$.outcomes")
    def test_refuse_missing_category(self):
        for bad in (None, "", " "):
            with self.subTest(category=repr(bad)):
                self.assertRaises(InvalidContract, check, bad, "$.outcomes")
    def test_refuse_unlisted_phase_lookup(self):
        self.assertRaises(InvalidContract, reported_at, "magic", "acceptance")

class Declarations(unittest.TestCase):
    def test_property_may_declare_the_whole_set(self):
        d = contract("temperature")
        d["members"]["temperature"]["outcomes"] = list(CATEGORIES)
        doc = validate(d)
        self.assertEqual(doc["members"]["temperature"]["outcomes"], list(CATEGORIES))
    def test_synchronous_operation_needs_a_terminal_category(self):
        # core.md:72: "sync caller awaits terminal outcome".
        d = contract("agent_catalog")
        d["members"]["describe"]["outcomes"] = ["accepted", "succeeded", "invalid"]
        self.assertTrue(validate(d))
        d = contract("agent_catalog")
        d["members"]["describe"]["outcomes"] = ["accepted", "rejected"]
        self.assertRaises(InvalidContract, validate, d)
    def test_asynchronous_member_needs_both_phases(self):
        # core.md:73: an action has "distinct acceptance/rejection and completion".
        d = contract("simulator")
        d["members"]["run"]["outcomes"] = ["accepted", "succeeded", "cancelled", "timeout"]
        self.assertTrue(validate(d))
        for declaration in (["succeeded", "failed"], ["accepted", "rejected"]):
            d = contract("simulator")
            d["members"]["run"]["outcomes"] = declaration
            with self.subTest(outcomes=declaration):
                self.assertRaises(InvalidContract, validate, d)
    def test_async_operation_declaration(self):
        # The simulator action is re-projected as an asynchronous operation so the
        # execution:async branch is reached with the delivery facet it requires.
        d = contract("simulator")
        member = d["members"]["run"]
        member["kind"] = "operation"
        member["execution"] = "async"
        del member["feedback"]
        member["outcomes"] = ["rejected", "succeeded"]
        self.assertTrue(validate(d))
    def test_refuse_unlisted_declaration(self):
        bad_declarations = ([], ["accepted", "superseded"], ["accepted", "accepted"], "accepted",
                            [None], ["Accepted"], list(CATEGORIES)+["magic"],
                            ["succeeded", "succeeded"])
        for declaration in bad_declarations:
            d = contract("temperature")
            d["members"]["temperature"]["outcomes"] = declaration
            with self.subTest(outcomes=repr(declaration)[:60]):
                self.assertRaises(InvalidContract, validate, d)
    def test_refuse_declaration_on_event_and_stream(self):
        for name, member in (("fleet_events", "health"), ("embedded_speed", "speed")):
            d = contract(name)
            d["members"][member]["outcomes"] = ["accepted", "succeeded"]
            with self.subTest(contract=name):
                self.assertRaises(InvalidContract, validate, d)
    def test_module_guards_hold_without_the_schema(self):
        self.assertIsNone(check_member({"kind": "operation"}, "members.m"))
        refusals = (
            ({"kind": "operation", "execution": "sync", "outcomes": []}, "empty declaration"),
            ({"kind": "operation", "execution": "sync", "outcomes": "accepted"}, "non-list declaration"),
            ({"kind": "operation", "execution": "sync", "outcomes": ["accepted", "accepted"]}, "duplicate"),
            ({"kind": "operation", "execution": "sync", "outcomes": ["accepted", "magic"]}, "unlisted"),
            ({"kind": "event", "outcomes": ["accepted", "succeeded"]}, "event member"),
            ({"kind": "operation", "execution": "sync", "outcomes": ["accepted", "rejected"]}, "no terminal"),
            ({"kind": "action", "outcomes": ["succeeded", "failed"]}, "no acceptance"),
        )
        for member, why in refusals:
            with self.subTest(reason=why):
                self.assertRaises(InvalidContract, check_member, member, "members.m")
        self.assertEqual(check_member({"kind": "action", "outcomes": ["accepted", "succeeded"]}, "members.m"),
                         ("accepted", "succeeded"))
    def test_examples_only_use_the_closed_set(self):
        for path in sorted(EX.glob("*.yaml")):
            with self.subTest(example=path.name):
                for member in validate(load(path))["members"].values():
                    for declared in member.get("outcomes", []):
                        self.assertIn(declared, OUTCOMES)

if __name__ == "__main__":
    unittest.main()
