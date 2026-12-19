import unittest
import subprocess
import sys
import json
from jsonschema import Draft202012Validator
from oaif.catalog import summary,ALL_PROFILES
from oaif.contract import read_local_schema
from oaif.contract import ROOT,load
from oaif.wire import PROFILES,PROFILE_VERSION

class CatalogChecks(unittest.TestCase):
    def test_catalog_exact_executable_coverage(self):
        entries=load(ROOT/"bindings/catalog.json")["entries"]
        self.assertEqual(len({e["id"] for e in entries}),len(entries))
        self.assertEqual({e["profile"] for e in entries if e["state"]=="EXECUTABLE_SLICE"},set(ALL_PROFILES))
        self.assertEqual(len([e for e in entries if e["state"]=="EXECUTABLE_SLICE"]),len(ALL_PROFILES))
        for e in entries:
            with self.subTest(id=e["id"]):
                self.assertTrue(e["reference"].startswith("https://"))
                self.assertTrue(e["regions"] and e["scope"] and e["qualification"])
                if e["state"]=="EXECUTABLE_SLICE":
                    self.assertEqual(e["profile_version"],PROFILE_VERSION)
                    self.assertEqual(e["exercise_kind"],ALL_PROFILES[e["profile"]])
                else:
                    self.assertIsNone(e["exercise_kind"])
                    self.assertEqual(e["state"],"PLANNED_NOT_TESTED")
                    self.assertIsNone(e["profile"])
                    self.assertIsNone(e["profile_version"])

    def test_completion_gate_and_schemas(self):
        for name in ("wire-plan.schema.json","model-plan.schema.json","native-plan.schema.json","binding-catalog.schema.json"):
            Draft202012Validator.check_schema(read_local_schema(name))
        r=summary()
        self.assertEqual(r["completion"],"BLOCKED")
        self.assertEqual(r["fully_qualified"],0)
        self.assertEqual(r["executable_slices"],len(ALL_PROFILES))
        self.assertEqual(len(summary(include_remaining=True)["remaining"]),r["planned_not_tested"])
        cmd=[sys.executable,"-m","oaif","binding-catalog","--require-complete"]
        run=subprocess.run(cmd,cwd=ROOT,capture_output=True,text=True,timeout=10)
        self.assertEqual(run.returncode,2,run.stderr)
        self.assertEqual(json.loads(run.stdout)["completion"],"BLOCKED")
