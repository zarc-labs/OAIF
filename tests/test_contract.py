import copy
from pathlib import Path
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator
from oaif.contract import (MAX_DEPTH, MAX_TOKEN, RANGE_TOKEN_RX, ROOT, UNIT_RX, InvalidContract,
                           canonical, check_range, check_tree, check_unit, compare, digest, exact,
                           load, parse_yaml, read_local_schema, scan_json_depth, validate,
                           validate_binding)
# The bounded runner is tried under both spellings: unittest discovery puts tests/ on the path,
# while `python -m unittest tests.test_contract` puts only the repository root there. Every CLI
# probe in this module goes through it so one documented bound governs it (OAIF-QA-020).
try:
    from probe_bounds import CLI_BOUND_SECONDS, ProbeTimeout, run_bounded
except ImportError:
    from tests.probe_bounds import CLI_BOUND_SECONDS, ProbeTimeout, run_bounded

EX = ROOT / "examples"
def fixture(name="temperature"):
    return load(EX / (name+".yaml"))

class Positive(unittest.TestCase):
    def test_schemas(self):
        for name in ("interface.schema.json","binding.schema.json"):
            Draft202012Validator.check_schema(read_local_schema(name))
    def test_profile_registry_alignment_and_coverage(self):
        s = read_local_schema("interface.schema.json")
        p = read_local_schema("profiles.json")["profiles"]
        self.assertEqual(set(s["properties"]["profiles"]["items"]["enum"]),set(p))
        used = set()
        for file in EX.glob("*.yaml"):
            used.update(load(file).get("profiles",[]))
        self.assertEqual(used, set(p))
        for profile in p.values():
            self.assertLessEqual(set(profile["required_facets"]),set(s["$defs"]["facets"]["properties"]))
    def test_all_examples(self):
        for f in sorted(EX.glob("*.yaml")):
            with self.subTest(f=f.name):
                d = validate(load(f))
                self.assertEqual(len(digest(d)),64)
    def test_yaml_json_equivalent(self):
        self.assertEqual(canonical(validate(fixture())),canonical(validate(load(EX/"temperature.json"))))
    def test_canonical_sorting_and_utf8(self):
        self.assertEqual(canonical({"z":1,"a":"é"}), '{"a":"é","z":1}'.encode())
        self.assertEqual(digest({"b":1,"a":2}),digest({"a":2,"b":1}))
    def test_binding_example(self):
        validate_binding(fixture(),load(EX/"temperature.binding.json"))
    def test_comparison(self):
        a=fixture()
        self.assertEqual(compare(a,a)["status"],"IDENTICAL")
        b=copy.deepcopy(a); b["version"]="1.0.1"; b["description"]="Clarify"
        self.assertEqual(compare(a,b)["status"],"SAME_DECLARATION")
        b["members"]["temperature"]["range"]=["0","40"]
        self.assertEqual(compare(a,b)["status"],"NOT_PROVEN")
        b["id"]="org.example.different"
        self.assertEqual(compare(a,b)["status"],"DIFFERENT_ID")
    def test_cli(self):
        def run(*args):
            return run_bounded([sys.executable,"-m","oaif",*args],cwd=ROOT,capture_output=True,
                               text=True,bound=CLI_BOUND_SECONDS)
        for cmd in ("validate","normalize","card"):
            r=run(cmd,"examples/temperature.yaml")
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertTrue(r.stdout)
        self.assertEqual(run("binding","examples/temperature.yaml","examples/temperature.binding.json").returncode,0)
        self.assertEqual(run("compare","examples/temperature.yaml","examples/temperature.json").returncode,0)
        self.assertEqual(run("validate","does-not-exist.yaml").returncode,2)
        # The bound is asserted rather than assumed: a probe that cannot finish has to be
        # cancelled inside its documented bound and report the command and the bound it missed.
        # Without this the runner could be inert and every assertion above would still pass.
        stalled = [sys.executable,"-c","import time; time.sleep(600)"]
        with self.assertRaises(ProbeTimeout) as overrun:
            run_bounded(stalled,cwd=ROOT,capture_output=True,text=True,bound=1)
        report = str(overrun.exception)
        for claim in ("exceeded its 1s bound","import time; time.sleep(600)","child killed and reaped"):
            with self.subTest(claim=claim):
                self.assertIn(claim,report)

class Rejections(unittest.TestCase):
    def refuse(self, d):
        with self.assertRaises(InvalidContract):
            validate(d)
    def test_bad_source(self):
        cases=[
            (".json",'{"id":"a","id":"b"}'),(".json",'{"a":1.1}'),(".json",'{"a":NaN}'),
            (".json",'{"a":9007199254740992}'),(".json",'{"a":-0}'),
            (".json",'{"a":"\\ud800"}'),(".yaml","a: 1\na: 2"),(".yaml","a: &x [1]\nb: *x"),
            (".yaml","a: !!str 3"),(".yaml","a: 1.2"),(".yaml","a:\n"),
            (".yaml","a: 1\n---\nb: 2"),(".yaml","%YAML 1.2\n---\na: 1"),
            (".yaml","true: a"),(".yaml","a: .nan"),(".yaml","a: 0001"),
            (".json","["*100+"0"+"]"*100)
        ]
        for suff, src in cases:
            with self.subTest(src=src[:80]), tempfile.TemporaryDirectory() as td:
                p=Path(td)/("input"+suff);p.write_text(src)
                with self.assertRaises(InvalidContract):load(p)
    def test_oversize(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"large.yaml"; p.write_bytes(b"a: "+b"x"*1048576)
            with self.assertRaises(InvalidContract):load(p)
    def test_structural_errors(self):
        for key,value in (("id","bad"),("version","01.0.0"),("format","oaif/1.0.0"),("members",{}),("profiles",["magic"]),("unexpected",1)):
            with self.subTest(key=key):
                d=fixture();d[key]=value;self.refuse(d)
    def test_type_errors(self):
        d=fixture();d["members"]["temperature"]["type"]="Unresolved";self.refuse(d)
        d=fixture();d["types"]={"Loop":{"kind":"nullable","value":"Loop"}};self.refuse(d)
        d=fixture();d["types"]={"uint8":{"kind":"text","max_bytes":1}};self.refuse(d)
        d=fixture();d["types"]={"E":{"kind":"enum","values":{"a":1,"b":1}}};self.refuse(d)
        d=fixture();d["types"]={"T":{"kind":"tensor","element":"text","shape":[2],"layout":"row_major"}};self.refuse(d)
    def test_exact_ranges(self):
        for rng in (["2","1"],["-0","1"],["0","1.50"],["0","2/4"],["0","1/1"],["0","1/0"],[0,1]):
            with self.subTest(rng=rng):
                d=fixture();d["members"]["temperature"]["range"]=rng;self.refuse(d)
        d=fixture();d["members"]["temperature"].update(type="uint8",range=["0","256"]);self.refuse(d)
        d=fixture();d["members"]["temperature"].update(type="uint8",range=["0","1/2"]);self.refuse(d)
        d=fixture();d["members"]["temperature"].update(type="bool");self.refuse(d)
        d=fixture();d["types"]={"Temp":{"kind":"scalar","base":"float32","unit":"Cel","range":["0","10"]}}
        d["members"]["temperature"].update(type="Temp",range=["0","11"]);self.refuse(d)
        d["members"]["temperature"].update(range=["0","10"],unit="K");self.refuse(d)
    def test_profile_conflict(self):
        d=fixture();d["profiles"]=["ai"];self.refuse(d)
        d=fixture("agent_catalog");d["profiles"].append("stateful");self.refuse(d)
        d=fixture("embedded_speed");d["facets"]["resource"]["allocation"]="dynamic";self.refuse(d)
        d=fixture("embedded_speed");d["facets"]["timing"]["class"]="best_effort";self.refuse(d)
        d=fixture("embedded_speed");d["facets"]["timing"]["jitter_ns"]="10000001";self.refuse(d)
        d=fixture("embedded_speed");d["facets"]["delivery"]["history"]=9;self.refuse(d)
    def test_lifecycle_and_adapt(self):
        d=fixture("simulator");d["facets"]["state"]["initial"]="missing";self.refuse(d)
        d=fixture("simulator");d["facets"]["state"]["transitions"][0]["trigger"]="missing";self.refuse(d)
        d=fixture("simulator");d["facets"]["state"]["transitions"].append({"from":"idle","trigger":"run","to":"done"});self.refuse(d)
        d=fixture("simulator");d["facets"]["simulation"]["time_mode"]="real";self.refuse(d)
        d=fixture("adaptive_provider");d["facets"]["adaptation"]["allowed_changes"]=[];self.refuse(d)
        d=fixture("adaptive_provider");d["facets"]["adaptation"]["mode"]="static";self.refuse(d)
    def test_trust_and_effects(self):
        d=fixture();d["members"]["temperature"]["access"]="write";self.refuse(d)
        d=fixture();d["members"]["temperature"]["effect"]="logical_write";self.refuse(d)
        d=fixture("stateful_config");d["members"]["set_mode"]["effect"]="physical";self.refuse(d)
        d=fixture("stateful_config");d["facets"]["trust"]["integrity"]=False;self.refuse(d)
        d=fixture("agent_catalog");d["members"]["describe"]["effect"]="logical_write";self.refuse(d)
        d=fixture("agent_catalog");d["facets"]["agent"]["exposed_members"]=["missing"];self.refuse(d)
        d=fixture("simulator");del d["facets"]["delivery"];self.refuse(d)
    def test_buffer_and_frames(self):
        d=fixture("ai_perception");d["facets"]["compute"]["synchronization"]="none";self.refuse(d)
        d=fixture("robot_observation");d["facets"]["robotics"]["reference_frame"]="missing";self.refuse(d)
    def test_hard_realtime_discovery(self):
        d=fixture("embedded_speed");d["facets"]["distribution"]=fixture("adaptive_provider")["facets"]["distribution"];self.refuse(d)
        d=fixture("embedded_speed");d["facets"]["distribution"]=fixture("iot_offline")["facets"]["distribution"];self.refuse(d)
    def test_binding_errors(self):
        for mutation in ("digest","missing","target","conditional","lossy"):
            b=load(EX/"temperature.binding.json")
            m=b["members"]["temperature"]
            if mutation=="digest":b["contract"]["sha256"]="1"*64
            elif mutation=="missing":b["members"]={}
            elif mutation=="target":m["target"]="unverified"
            elif mutation=="conditional":m.update(classification="conditional",target="target")
            elif mutation=="lossy":m.update(classification="lossy",target="target",losses=[])
            with self.subTest(mutation=mutation),self.assertRaises(InvalidContract):validate_binding(fixture(),b)

    def test_source_nesting_bound_agrees_across_the_three_guards(self):
        # The JSON scanner, the YAML event walk and the post-parse tree check count depth from
        # different origins; 48 containers stay admissible and 49 are refused by all three.
        for depth in (MAX_DEPTH, MAX_DEPTH + 1):
            value = None
            for _ in range(depth):
                value = {"a": value}
            flow = "[" * depth + "]" * depth
            with self.subTest(containers=depth):
                if depth == MAX_DEPTH:
                    check_tree(value)
                    scan_json_depth(flow)
                    self.assertIsInstance(parse_yaml(flow), list)
                else:
                    with self.assertRaises(InvalidContract):
                        check_tree(value)
                    with self.assertRaises(InvalidContract):
                        scan_json_depth(flow)
                    with self.assertRaises(InvalidContract):
                        parse_yaml(flow)

TYPE_LIMIT = 64

def type_chain(length):
    """A record chain whose deepest path from the first node is exactly `length` levels."""
    return {"T%d" % i: {"kind": "record",
                        "fields": {"x": {"type": "T%d" % (i+1) if i+1 < length else "uint8",
                                         "required": True}}}
            for i in range(length)}


class ReferenceIntegrity(unittest.TestCase):
    """Closed type system and reference integrity (OAIF2-006).

    test_type_errors drives one unresolved name and one self-referential type. These cases
    walk every reference slot contract.references reads, both cycle lengths the depth-first
    walk can meet, and the declared path bound as a boundary (one path at the limit passes,
    one beyond it is refused) rather than an accidental rejection.
    """
    def refuse(self, d, phrase):
        with self.assertRaisesRegex(InvalidContract, phrase):
            validate(d)

    def test_cs_unresolved_reference_vectors(self):
        for name, spec in (("record field", {"A": {"kind": "record", "fields": {"x": {"type": "Gone", "required": True}}}}),
                           ("sequence item", {"A": {"kind": "sequence", "items": "Gone", "max_items": 4}}),
                           ("map value", {"A": {"kind": "map", "values": "Gone", "max_items": 4, "max_key_bytes": 8}}),
                           ("union variant", {"A": {"kind": "union", "variants": {"a": "Gone"}}}),
                           ("nullable inner", {"A": {"kind": "nullable", "value": "Gone"}})):
            with self.subTest(slot=name):
                d = fixture(); d["types"] = spec
                self.refuse(d, "unresolved type Gone")

    def test_cs_member_type_slots_resolve(self):
        for slot in ("input", "output", "feedback"):
            d = fixture("simulator"); d["members"]["run"][slot] = "Gone"
            with self.subTest(slot=slot):
                self.refuse(d, "unresolved type Gone")
        d = fixture("simulator"); d["members"]["run"]["errors"] = {"bad": "Gone"}
        self.refuse(d, "unresolved type Gone")
        d = fixture("simulator")
        d["types"] = dict(d.get("types", {}),
                          Outcome={"kind": "record", "fields": {"code": {"type": "uint8", "required": True}}})
        d["members"]["run"]["output"] = "Outcome"
        self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_self_reference_refused(self):
        for name, spec in (("record", {"A": {"kind": "record", "fields": {"x": {"type": "A", "required": True}}}}),
                           ("union", {"A": {"kind": "union", "variants": {"a": "A", "b": "uint8"}}}),
                           ("nullable", {"A": {"kind": "nullable", "value": "A"}}),
                           ("map", {"A": {"kind": "map", "values": "A", "max_items": 2, "max_key_bytes": 4}})):
            with self.subTest(kind=name):
                d = fixture(); d["types"] = spec
                self.refuse(d, "recursive type A")

    def test_cs_two_node_cycle_refused(self):
        d = fixture()
        d["types"] = {"A": {"kind": "record", "fields": {"x": {"type": "B", "required": True}}},
                      "B": {"kind": "record", "fields": {"y": {"type": "A", "required": True}}}}
        self.refuse(d, "recursive type")
        d = fixture()
        d["types"] = {"A": {"kind": "array", "items": "B", "length": 2},
                      "B": {"kind": "map", "values": "A", "max_items": 2, "max_key_bytes": 4}}
        self.refuse(d, "recursive type")

    def test_cs_three_node_cycle_refused(self):
        d = fixture()
        d["types"] = {"A": {"kind": "nullable", "value": "B"},
                      "B": {"kind": "array", "items": "C", "length": 1},
                      "C": {"kind": "record", "fields": {"a": {"type": "A", "required": True}}}}
        self.refuse(d, "recursive type")
        # A shared acyclic subgraph must pass, so the refusal above detects a cycle and not
        # merely a node visited more than once.
        d = fixture()
        d["types"] = {"A": {"kind": "record", "fields": {"x": {"type": "T", "required": True},
                                                          "y": {"type": "T", "required": True}}},
                      "T": {"kind": "scalar", "base": "uint8"}}
        self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_type_path_limit_boundary(self):
        d = fixture(); d["types"] = type_chain(TYPE_LIMIT)
        self.assertEqual(len(digest(validate(d))), 64, "a path of exactly the limit must pass")
        for over in (1, 8):
            d = fixture(); d["types"] = type_chain(TYPE_LIMIT + over)
            with self.subTest(length=TYPE_LIMIT + over):
                self.refuse(d, "type graph depth exceeds")

    def test_cs_primitive_name_shadowing_refused(self):
        for name in ("uint8", "bool", "float32", "decimal", "bfloat16"):
            with self.subTest(name=name):
                d = fixture(); d["types"] = {name: {"kind": "scalar", "base": "uint8"}}
                self.refuse(d, "primitive name reserved")

    def test_cs_closed_type_vocabulary(self):
        # The named-type variant list is closed: an unknown kind, a field no variant declares
        # and a scalar base outside the primitive enum are each refused at the type node.
        for name, spec in (("unknown kind", {"A": {"kind": "nope"}}),
                           ("undeclared field", {"A": {"kind": "record", "extra": 1,
                                                       "fields": {"x": {"type": "uint8", "required": True}}}}),
                           ("primitive base", {"A": {"kind": "scalar", "base": "Gone"}}),
                           ("empty variant set", {"A": {"kind": "union", "variants": {}}}),
                           ("zero-length array", {"A": {"kind": "array", "items": "uint8", "length": 0}})):
            with self.subTest(case=name):
                d = fixture(); d["types"] = spec
                self.refuse(d, r"types\.A")
        d = fixture(); d["types"] = {"A": {"kind": "record",
                                           "fields": {"x": {"type": "uint8", "required": True}}}}
        self.assertEqual(len(digest(validate(d))), 64)

    def test_cs_external_format_pin_required(self):
        base = fixture("external_observation")
        self.assertEqual(len(digest(validate(base))), 64)
        cases = (("digest", "does not match", lambda a: a["artifact"].__setitem__("sha256", "z" * 64)),
                 ("uri", "artifact.uri", lambda a: a["artifact"].__setitem__("uri", "not a uri")),
                 ("version", "ExternalObservation", lambda a: a["artifact"].pop("version")),
                 ("selector", "ExternalObservation", lambda a: a.pop("selector")),
                 ("media_type", "ExternalObservation", lambda a: a.__setitem__("media_type", "")),
                 ("max_bytes", "ExternalObservation", lambda a: a.pop("max_bytes")))
        for name, phrase, mutate in cases:
            d = copy.deepcopy(base); mutate(d["types"]["ExternalObservation"])
            with self.subTest(pinned_field=name):
                self.refuse(d, phrase)


class PublishedGrammarAgreement(unittest.TestCase):
    """The published lexical grammar and the reference checker must decide every token form alike.

    A schema looser than the checker advertises an acceptance it never grants, which is how a
    `1.0` range endpoint reached `oaif/contract.py` only to be refused there; a schema tighter than
    the checker refuses a contract the reference implementation admits. Both directions are asserted
    over one table per grammar, and the schema side is read from the published file rather than
    restated here, so either surface drifting fails this gate.
    """

    # Endpoint forms core.md section 3 describes: "canonical decimal integer/decimal string (no
    # plus, leading zeros, negative zero or redundant trailing fractional zeros) or reduced rational
    # string numerator/positive denominator greater than one".
    ENDPOINTS = (
        ["0", "1", "-1", "127", "-128", "0.5", "-0.5", "0.1", "-0.1", "3.14159", "0.000001",
         "100000000000000000000000", "-99999999999999999999999999999", "0.100000000000000000000001",
         "1" * MAX_TOKEN, "9" * MAX_TOKEN, "-40", "85",
         "1/2", "-1/2", "3/4", "-3/7", "10/3", "1/1000000", "13421773/134217728",
         "-2147483648/3"],
        ["", "-", "/", ".", "one", "null", "true", "-0", "0.10", "1.0", "-1.0", "1.50", "-1.500",
         ".5", "5.", "+1", "+0.5", "007", "-007", "1e3", "1E3", "1e0", "0x10", "0b1", "1_000",
         "1/1", "1/0", "0/3", "-0/1", "1/2/3", "-1/-2", "01/2", "1,5", "1.2.3", "--1", "- -1", "1-",
         " 1", "1 ", "\n1", "1\n", "1\t", "m", "1 m", "١٢٣", "1٢", "(1)", "[1]", "{1}", '"1"',
         "1" * (MAX_TOKEN + 1), "9" * (MAX_TOKEN + 1), "-" * 2, "0" * 2])

    # Unit forms: core.md section 3 pins no registry, so this vocabulary bounds a token to what a
    # unit code is written with and refuses prose, whitespace, non-ASCII text and dangling operators.
    UNITS = (
        ["m", "Cel", "K", "s", "1", "0", "100", "%", "kg", "km/h", "m/s", "1/s", "m2", "m^2", "m.s",
         "kg.m/s2", "mol/m3", "s-1", "10*6", "[in]", "[lb_av]", "ft_us", "m_2", "deg", "Ohm",
         "{tab}", "kg/(m.s2)", "a/b/c", "x" * MAX_TOKEN, "%/s", "2*Pi*r"],
        ["", " ", "  ", " m", "m ", "deg C", "degrees Celsius", "°C", "µm", "cél",
         "m/", "/m", "*m", "m*", "-m", "m-", "+m", "m+", ".m", "m.", "m\t", "m\n",
         "\nm", "m/s\n", "Cel ", "cel*", "m/s*", ")", "]", "}", "*", "/", "-", "+", ".",
         "x" * (MAX_TOKEN + 1), "m/s/kg-", "100 [ft]\"", "m'"])

    def interface(self):
        return read_local_schema("interface.schema.json")

    def schema_admits(self, node, value):
        """Validate through the $defs as published, so a change to the file changes the verdict."""
        root = {"$defs": self.interface()["$defs"]}
        return not list(Draft202012Validator({**root, **node}).iter_errors(value))

    def checker_admits(self, probe, token):
        """The reference checker's own verdict, read from whether it raises InvalidContract."""
        try:
            probe(token)
        except InvalidContract:
            return False
        return True

    def scalar_document(self, endpoints, unit="Cel"):
        d = fixture()
        d["types"] = {"Temp": {"kind": "scalar", "base": "float32", "unit": unit,
                               "range": list(endpoints)}}
        d["members"]["temperature"] = dict(d["members"]["temperature"], type="Temp")
        d["members"]["temperature"].pop("range", None)
        d["members"]["temperature"].pop("unit", None)
        return d

    def test_tc_endpoint_grammar_and_schema_agree(self):
        accepted, refused = self.ENDPOINTS
        self.assertGreaterEqual(len(accepted), 20)
        self.assertGreaterEqual(len(refused), 40)
        node = self.interface()["$defs"]["exactEndpoint"]
        # One length bound and one pattern text, asserted rather than assumed by both surfaces.
        self.assertEqual(node["maxLength"], MAX_TOKEN)
        self.assertEqual(node["minLength"], 1)
        self.assertEqual(node["pattern"], RANGE_TOKEN_RX.pattern)
        forms = accepted + refused + [0, 1.5, True, None, [], {}, ["1"]]
        for token in forms:
            with self.subTest(token=repr(token)):
                schema_verdict = self.schema_admits(node, token)
                checker_verdict = self.checker_admits(
                    lambda v: check_range([v, v], "decimal", "$.range"), token)
                self.assertEqual(schema_verdict, checker_verdict,
                                 "schema and checker must decide an endpoint form identically")
        # The table is not accidental: every clause of the core.md section 3 sentence is sampled in
        # both directions, so a grammar that stops covering one of them fails here.
        self.assertEqual(sum(1 for t in accepted if "/" in t), 8, "rational forms must be sampled")
        self.assertEqual(sum(1 for t in refused if t.startswith("-0")), 3)
        self.assertEqual(sum(1 for t in refused if "." in t), 10)

    def test_tc_exact_bounds_the_token_before_the_grammar_scans_it(self):
        # The ceiling belongs to exact(), not to each caller. check_range and numeric_value guard
        # their own sites, but range_endpoints and the interop bound reader reach exact() directly,
        # so a bound kept only in the callers is a convention rather than a rule. A non-string is
        # refused the same way, keeping the failure an InvalidContract instead of a TypeError
        # escaping the checker's error discipline.
        for token in ("1" * (MAX_TOKEN + 1), "-" + "9" * (MAX_TOKEN + 1),
                      "1/" + "3" * (MAX_TOKEN + 1)):
            with self.subTest(token=token[:10] + "…"):
                with self.assertRaises(InvalidContract) as caught:
                    exact(token, "$.range")
                self.assertIn(f"exact endpoint exceeds {MAX_TOKEN} characters", str(caught.exception))
        for value in (0, 1.5, True, None, [], {}, ["1"], b"1"):
            with self.subTest(value=repr(value)):
                with self.assertRaises(InvalidContract) as caught:
                    exact(value, "$.range")
                self.assertIn("exact endpoint must be a quoted string", str(caught.exception))
        self.assertEqual(exact("1" * MAX_TOKEN, "$.range"), int("1" * MAX_TOKEN))
        self.assertEqual(float(exact("1/2", "$.range")), 0.5)

    def test_tc_unit_grammar_and_schema_agree(self):
        accepted, refused = self.UNITS
        self.assertGreaterEqual(len(accepted), 25)
        self.assertGreaterEqual(len(refused), 30)
        node = self.interface()["$defs"]["unit"]
        self.assertEqual(node["maxLength"], MAX_TOKEN)
        self.assertEqual(node["pattern"], UNIT_RX.pattern)
        forms = accepted + refused + [0, 1.5, True, None, [], {}]
        for token in forms:
            with self.subTest(unit=repr(token)):
                self.assertEqual(self.schema_admits(node, token),
                                 self.checker_admits(lambda v: check_unit(v, "$.unit"), token),
                                 "schema and checker must decide a unit form identically")
        # core.md section 3 pins no unit registry and asks only for lexical presence, so this
        # vocabulary is not a UCUM parser and not a name blacklist: the tokens below pass both
        # surfaces, which is a stated limit rather than an oversight. Refusing a single-word name
        # such as "Celsius" would need a code set, which is exactly what section 3 declines to pin.
        for token in ("m..s", "m//s", "(m", "m)", "m}", "{m", "[m", "Celsius", "metre"):
            with self.subTest(looseness=token):
                self.assertTrue(self.schema_admits(node, token))
                self.assertTrue(self.checker_admits(lambda v: check_unit(v, "$.unit"), token))

    def test_tc_published_document_agrees_on_endpoint_and_unit_forms(self):
        # The $def above is the unit of reuse; this proves the same verdicts through the published
        # document shape, which is what a contract author validates a real file against.
        schema = self.interface()
        cases = ((["0", "85"], "Cel", True), (["-40", "85"], "Cel", True),
                 (["0", "0.1"], "Cel", True), (["0", "1/2"], "Cel", True),
                 (["0", "1.0"], "Cel", False), (["0", "-0"], "Cel", False),
                 (["0", "1.50"], "Cel", False), (["0", "01"], "Cel", False),
                 (["0", "1e2"], "Cel", False), (["0", "1/1"], "Cel", False),
                 (["0", "0" * 81], "Cel", False), (["0", "85"], "x" * 81, False),
                 (["0", "85"], "m/s", True), (["0", "85"], "deg C", False),
                 (["0", "85"], "µm", False), (["0", "85"], "m/", False))
        for endpoints, unit, admitted in cases:
            d = self.scalar_document(endpoints, unit)
            structural = not list(Draft202012Validator(schema).iter_errors(d))
            try:
                validate(d)
                semantic = True
            except InvalidContract:
                semantic = False
            with self.subTest(endpoints=endpoints, unit=unit):
                self.assertEqual(structural, semantic,
                                 f"{endpoints} {unit!r}: schema {structural}, checker {semantic}")
                self.assertEqual(structural, admitted, "the sampled verdict itself moved")

    def test_tc_schema_routes_every_range_and_unit_slot_through_one_def(self):
        schema = self.interface()
        slots = {"range": [], "unit": []}

        def walk(node, path):
            if isinstance(node, dict):
                for key, value in node.items():
                    if key in slots and isinstance(value, dict) and path != "/$defs":
                        slots[key].append((path, value))
                    walk(value, path + "/" + key)
            elif isinstance(node, list):
                for index, value in enumerate(node):
                    walk(value, f"{path}/{index}")

        walk(schema, "")
        self.assertTrue(slots["range"] and slots["unit"])
        for path, node in slots["range"]:
            with self.subTest(range=path):
                self.assertEqual(node["type"], "array")
                self.assertEqual(node["items"], {"$ref": "#/$defs/exactEndpoint"})
                self.assertEqual((node["minItems"], node["maxItems"]), (2, 2))
                self.assertIs(node["uniqueItems"], False)
        for path, node in slots["unit"]:
            with self.subTest(unit=path):
                self.assertEqual(node, {"$ref": "#/$defs/unit"})
        self.assertEqual({p for p, _ in slots["range"]}, {p for p, _ in slots["unit"]},
                         "every declaration site that takes a range also takes its unit")

    def test_tc_the_two_irreducible_gaps_stay_named_and_one_directional(self):
        schema = self.interface()
        # (1) Fraction reduction is arithmetic, not lexical: no regular pattern can decide it, so
        # the schema admits `2/4` and only the checker refuses it. (2) JSON Schema 2020-12 cannot
        # compare two array items, so it admits reversed endpoints and only the checker refuses.
        # Both gaps point the same way: the schema is the looser surface, never the stricter one.
        for value in ([["2/4", "2/4"], ["6/3", "6/3"], ["2", "1"], ["85", "-40"]]):
            d = self.scalar_document(value)
            with self.subTest(endpoints=value):
                self.assertTrue(not list(Draft202012Validator(schema).iter_errors(d)))
                self.assertRaises(InvalidContract, validate, d)
        # uniqueItems: false is correct, not a looseness: identical endpoints name one admissible
        # value, which core.md section 3 states as an inclusive pair. Both surfaces admit it.
        d = self.scalar_document(["5", "5"])
        self.assertTrue(not list(Draft202012Validator(schema).iter_errors(d)))
        self.assertEqual(len(validate(d)["types"]["Temp"]["range"]), 2)
        # A float domain rounds its own endpoints outward, so the checker is the looser surface
        # there and the schema still only bounds the lexical form of what the author wrote.
        d = self.scalar_document(["0", "0.1"])
        self.assertTrue(not list(Draft202012Validator(schema).iter_errors(d)))
        self.assertEqual(len(validate(d)["types"]["Temp"]["range"]), 2)


if __name__ == "__main__":
    unittest.main()
