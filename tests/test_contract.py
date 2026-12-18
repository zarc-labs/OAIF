import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from jsonschema import Draft202012Validator
from oaif.contract import (ROOT, InvalidContract, canonical, compare, digest, load,
                           read_local_schema, validate, validate_binding)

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

if __name__=="__main__":
    unittest.main()
