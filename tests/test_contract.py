import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator
from oaif.contract import (MAX_DEPTH, ROOT, InvalidContract, canonical, check_tree, compare,
                           digest, load, parse_yaml, read_local_schema, scan_json_depth,
                           validate, validate_binding)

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
            return subprocess.run([sys.executable,"-m","oaif",*args],cwd=ROOT,capture_output=True,text=True)
        for cmd in ("validate","normalize","card"):
            r=run(cmd,"examples/temperature.yaml")
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertTrue(r.stdout)
        self.assertEqual(run("binding","examples/temperature.yaml","examples/temperature.binding.json").returncode,0)
        self.assertEqual(run("compare","examples/temperature.yaml","examples/temperature.json").returncode,0)
        self.assertEqual(run("validate","does-not-exist.yaml").returncode,2)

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
        d["members"]["temperature"]["effect"]="logical_write";self.refuse(d)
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


if __name__ == "__main__":
    unittest.main()
