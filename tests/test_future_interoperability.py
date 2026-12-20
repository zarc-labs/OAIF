"""Regression cases for extension boundaries and heterogeneous composition."""
import copy
import json
import sys
import unittest
from jsonschema import Draft202012Validator
from oaif.artifacts import REVIEW_VALUE_FORMAT
from oaif.contract import (ROOT, InvalidContract, canonical, digest, inspect, load,
                           read_local_schema, validate, validate_binding)
from oaif.composition import validate_composition
from oaif.value import validate_value
# Both spellings are tried because discovery and `python -m unittest tests.<mod>` put different
# directories on the path. The CLI probes below are bounded (OAIF-QA-020).
try:
    from probe_bounds import CLI_BOUND_SECONDS, run_bounded
except ImportError:
    from tests.probe_bounds import CLI_BOUND_SECONDS, run_bounded

EX = ROOT / "examples"
def fixture(name):
    return load(EX / (name+".yaml"))

class FutureInteroperability(unittest.TestCase):
    def test_external_schema(self):
        d = fixture("external_observation")
        self.assertEqual(inspect(d)["external_semantics"], "NOT_ASSESSED")
        self.assertEqual(inspect(d)["external_types"], ["ExternalObservation"])
        self.assertEqual(canonical(validate(d)), canonical(d))
        for field in ("uri","version","sha256"):
            broken=copy.deepcopy(d)
            del broken["types"]["ExternalObservation"]["artifact"][field]
            with self.subTest(field=field),self.assertRaises(InvalidContract):
                validate(broken)
        with self.assertRaisesRegex(InvalidContract,"independently admitted"):
            validate_value(d,{"format":REVIEW_VALUE_FORMAT,"member":"observation","value":"00"})
    def test_required_extension(self):
        d=fixture("temperature")
        key="org.example.future_semantics"
        d["extensions"]={key:{"new_kind":"synthetic"}}
        self.assertEqual(validate(d)["extensions"],d["extensions"])
        d["required_extensions"]={key:{"specification":{"uri":"urn:example:future","version":"1","sha256":"a"*64},"scope":"New semantics for temperature interaction"}}
        r=inspect(d)
        self.assertEqual(r["status"],"UNSUPPORTED_REQUIRED_EXTENSION")
        self.assertEqual(r["unadmitted_required_extensions"],[key])
        with self.assertRaisesRegex(InvalidContract,"UNSUPPORTED_REQUIRED_EXTENSION"):
            validate(d)
        with self.assertRaises(InvalidContract):
            validate_binding(d,load(EX/"temperature.binding.json"))
        del d["extensions"]
        with self.assertRaises(InvalidContract):
            inspect(d)
    def test_required_and_optional_mapping(self):
        d=fixture("temperature")
        b=load(EX/"temperature.binding.json")
        r=validate_binding(d,b)
        self.assertEqual(r["disposition"],"REQUIRED_MAPPING_BLOCKED")
        self.assertEqual(r["blocked_required_members"],["temperature"])
        d["members"]["temperature"]["availability"]="optional"
        b["contract"]["sha256"]=digest(d)
        r=validate_binding(d,b)
        self.assertEqual(r["disposition"],"REVIEW_REQUIRED")
        self.assertEqual(r["degraded_optional_members"],["temperature"])
        self.assertEqual(r["wire_equivalence"],"NOT_ASSESSED")
        b["members"]["temperature"].update(classification="exact",target="target",losses=[],evidence_refs=["unverified-reference"])
        self.assertEqual(validate_binding(d,b)["disposition"],"REVIEW_REQUIRED")
    def test_optional_transition_refused(self):
        d=fixture("simulator")
        trigger=next(t["trigger"] for t in d["facets"]["state"]["transitions"] if t["trigger"] in d["members"])
        d["members"][trigger]["availability"]="optional"
        with self.assertRaisesRegex(InvalidContract,"optional member"):
            validate(d)
    def composition(self):
        return load(EX/"compositions/mixed_system.json"), [fixture(n) for n in ("embedded_speed","ai_perception","fleet_events","external_observation")]
    def test_composition_schema_and_example(self):
        Draft202012Validator.check_schema(read_local_schema("composition.schema.json"))
        graph, docs=self.composition()
        r=validate_composition(graph,docs)
        self.assertEqual(r["status"],"VALID_REVIEW_GRAPH")
        self.assertEqual(r["deployment_eligibility"],"NOT_ASSESSED")
    def test_composition_missing_and_wrong_connections(self):
        graph,docs=self.composition()
        graph["connections"].pop(0)
        self.assertEqual(validate_composition(graph,docs)["unresolved"],[{"consumer":"Compute","contract":"Speed"}])
        graph["connections"][0]["provider"]="Sensor"
        with self.assertRaises(InvalidContract):
            validate_composition(graph,docs)
    def test_composition_exact_pin(self):
        graph,docs=self.composition()
        docs[0]["description"]="Changed"
        with self.assertRaises(InvalidContract):
            validate_composition(graph,docs)
        graph,docs=self.composition()
        with self.assertRaises(InvalidContract):
            validate_composition(graph,docs[:-1])
        with self.assertRaises(InvalidContract):
            validate_composition(graph,docs+[docs[0]])
        graph["contracts"]["Other"]=dict(graph["contracts"]["Speed"],sha256="0"*64)
        with self.assertRaisesRegex(InvalidContract,"conflicting digests"):
            validate_composition(graph,docs)
    def test_composition_cli(self):
        r=run_bounded([sys.executable,"-m","oaif","composition","examples/compositions/mixed_system.json",
                          *["examples/"+n+".yaml" for n in ("embedded_speed","ai_perception","fleet_events","external_observation")]],
                      cwd=ROOT, capture_output=True,text=True,bound=CLI_BOUND_SECONDS)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["status"],"VALID_REVIEW_GRAPH")
    def test_inspect_cli(self):
        r=run_bounded([sys.executable,"-m","oaif","inspect","examples/external_observation.yaml"],
                      cwd=ROOT,capture_output=True,text=True,bound=CLI_BOUND_SECONDS)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["external_semantics"],"NOT_ASSESSED")


if __name__ == "__main__":
    unittest.main()
