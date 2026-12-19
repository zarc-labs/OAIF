"""Synthetic restricted model export/semantic round-trip; no native vendor tool claim."""
import copy,json,subprocess,sys,tempfile
from pathlib import Path
import unittest
from oaif.contract import ROOT,load,InvalidContract
from oaif import models

class ModelBindings(unittest.TestCase):
    def setUp(self):
        self.contract=load(ROOT/"examples/bindings/observation.yaml")
    def test_all_restricted_model_projections(self):
        for profile,(kind,_) in models.PROFILES.items():
            name="count" if kind=="property" else "observed"
            with self.subTest(profile=profile):
                p=models.plan(self.contract,name,profile)
                artifact=models.export(self.contract,p)
                r=models.assert_exact_projection(self.contract,p,artifact)
                self.assertEqual((r["kind"],r["type"],r["member"]),(kind,"uint32",name))
                self.assertEqual(r["native_tool_conformance"],"NOT_ASSESSED")
                with self.assertRaises(InvalidContract):
                    models.assert_exact_projection(self.contract,p,artifact.replace("uint32","uint16") if "uint32" in artifact else artifact+"unexpected")
    def test_checked_in_artifacts_match_exact_projection(self):
        base=ROOT/"examples/bindings/models"
        for profile in models.PROFILES:
            plan_path=base/(profile+".plan.json")
            p=load(plan_path)
            files=[f for f in base.glob(profile+".*") if f!=plan_path]
            self.assertEqual(len(files),1)
            self.assertEqual(files[0].read_text(),models.export(self.contract,p))
            self.assertEqual(models.assert_exact_projection(self.contract,p,files[0].read_text())["status"],"EXACT_RESTRICTED_PROJECTION")
    def test_model_ranges_pin_and_unsupported_units(self):
        d=copy.deepcopy(self.contract);d["members"]["count"]["range"]=["1","5"]
        for profile in ("vss_sensor_u32","wot_property_u32","dbc_signal_u32","yang_leaf_u32"):
            p=models.plan(d,"count",profile)
            self.assertEqual(models.assert_exact_projection(d,p,models.export(d,p))["range"],["1","5"])
            with self.assertRaises(InvalidContract):models.export(self.contract,p)
        d["members"]["count"]["unit"]="m"
        with self.assertRaises(InvalidContract):models.plan(d,"count","vss_sensor_u32")
        d=copy.deepcopy(self.contract);d["members"]["observed"]["range"]=["1","5"]
        with self.assertRaises(InvalidContract):models.plan(d,"observed","ifex_event_u32")
    def test_strict_native_names_and_json_syntax(self):
        d=copy.deepcopy(self.contract)
        d["members"]["interface"]=d["members"].pop("count")
        with self.assertRaises(InvalidContract):
            models.plan(d,"interface","omg_idl_property_u32")
        import yaml
        for profile,name in (("wot_property_u32","count"),("asyncapi_event_u32","observed")):
            p=models.plan(self.contract,name,profile)
            artifact=models.export(self.contract,p)
            with self.assertRaises(InvalidContract):
                models.assert_exact_projection(self.contract,p,yaml.safe_dump(json.loads(artifact)))

    def test_model_cli_vss_roundtrip(self):
        def run(*a):
            r=subprocess.run([sys.executable,"-m","oaif",*map(str,a)],cwd=ROOT,capture_output=True,check=True,text=True,timeout=10)
            return r.stdout
        c=ROOT/"examples/bindings/observation.yaml"
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";p.write_text(run("model-plan",c,"count","vss_sensor_u32"))
            artifact=Path(td)/"observation.vspec";artifact.write_text(run("model-export",c,p))
            r=json.loads(run("model-assess",c,p,artifact))
            self.assertEqual(r["status"],"EXACT_RESTRICTED_PROJECTION")


if __name__ == "__main__":
    unittest.main()
