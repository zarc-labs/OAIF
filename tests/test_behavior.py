"""Evidence for 4.0 cooperative actions, series, extended types and offline files.

Folded into the discovery root on 2026-12-23 by owner decision F-6, recorded in
`governance/owner-decisions-2026-12-22.md`, so that the required consolidated verdict executes this
suite instead of leaving it to the collection-scoped workflow. The dialect names this suite needs are
bound once here, with the fixture directory ahead of the dialect directory exactly as the collection
harness ordered them, and `sys.path` is restored afterwards; the `project` name was imported inside a
test method for the same reason and is hoisted with the rest rather than repeated per call.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

from probe_bounds import run_bounded

ROOT = Path(__file__).resolve().parent.parent
DIALECT = ROOT / "collection-4.0.0" / "dialect4"
_PATH_BEFORE = list(sys.path)
sys.path[:0] = [str(ROOT / "collection-4.0.0" / "test_fixtures" / "dialect4"), str(DIALECT)]
from jsonschema import Draft202012Validator
from model import Contract, ModelError, read_json
from project import project
from study_provider import Provider
from behavior import StudyAction, SampleSeries
from file_formats import encode_xml,decode_xml,encode_json_lines,decode_json_lines
from sdk import python_sdk,javascript_sdk,rust_sdk
from conformance import corpus,verify
sys.path[:] = _PATH_BEFORE

HERE=DIALECT


def point():
    return {"index":"1","offset":"-9223372036854775808","axes":["-2147483648","0","2147483647"],
            "estimate":None,"metrics":{"length":"3/2","é":"-1"}}

class BehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.provider=Provider()
        cls.contract=cls.provider.contract

    def goal(self):
        return [{"label":"case1","data":{"samples":["1","3"],"unit":"m"}},
                {"label":"case2","data":{"samples":["2/3"],"unit":"kg"}}]

    def test_action_success_and_replay(self):
        s=StudyAction(self.provider)
        goal=self.goal()
        self.assertEqual(s.start(goal),{"completed":"0","total":"2"})
        goal[0]["data"]["samples"][0]="99"
        self.assertEqual(s.step(),{"completed":"1","total":"2"})
        with self.assertRaises(ModelError):s.result()
        self.assertEqual(s.step(),{"completed":"2","total":"2"})
        self.assertEqual(s.state,"succeeded")
        result=s.result()
        self.assertEqual(result[0]["summary"]["mean"],"2")
        result[0]["summary"]["mean"]="999"
        self.assertEqual(s.result()[0]["summary"]["mean"],"2")
        expected=s.result()
        s.reset();s.start(self.goal());s.step();s.step()
        self.assertEqual(s.result(),expected)

    def test_action_cancel_failure_and_refusal(self):
        s=StudyAction(self.provider)
        for action in (s.step,s.cancel,s.reset,s.result):
            with self.assertRaises(ModelError):action()
        for goal in ([], self.goal()*2, self.goal()*17):
            with self.assertRaises(ModelError):s.start(goal)
            self.assertEqual(s.state,"idle")
        s.start(self.goal());s.step();s.cancel()
        self.assertEqual(s.state,"cancelled")
        with self.assertRaises(ModelError):s.result()
        s.reset()
        s.start([{"label":"x","data":{"samples":[],"unit":"m"}}])
        with self.assertRaises(ModelError):s.step()
        self.assertEqual(s.state,"failed")
        self.assertEqual(s.error,"empty_samples")
        with self.assertRaises(ModelError):s.result()
        s.reset();self.assertEqual(s.state,"idle")

    def test_series_capacity_order_and_copy(self):
        series=SampleSeries(self.contract,"sample_history")
        v=point()
        self.assertEqual(series.append(v),0)
        v["axes"][0]="0"
        self.assertEqual(series.page(0,1)["samples"][0],point())
        for i in range(1,32):
            v=point();v["index"]=str(i+1);self.assertEqual(series.append(v),i)
        with self.assertRaises(ModelError):series.append(point())
        for offset,limit in ((-1,1),(33,1),(0,0),(0,33),(True,1)):
            with self.assertRaises(ModelError):series.page(offset,limit)
        series.close()
        self.assertTrue(series.page(31,1)["end"])
        self.assertTrue(series.page(32,1)["end"])
        with self.assertRaises(ModelError):series.append(point())

    def test_extended_types(self):
        c=self.contract
        c.series_sample("sample_history",point())
        for key,value in (("offset","-9223372036854775809"),("offset","9223372036854775808"),
                          ("axes",["1","2"]),("axes",["2147483648","0","1"]),
                          ("estimate","1/1"),("metrics",{"":"1"}),("metrics",{str(i):"1" for i in range(9)})):
            v=point();v[key]=value
            with self.assertRaises(ModelError):c.series_sample("sample_history",v)
        v=point();v["estimate"]="1/2";c.series_sample("sample_history",v)

    def test_file_roundtrips_all_observations(self):
        # Both spellings: as written this resolved because a script run puts its own directory on
        # `sys.path`, discovery puts `tests/` there, and `python -m unittest tests.test_behavior` puts
        # the repository root there instead. Same dual spelling as `tests/test_evidence_classes.py`.
        try:
            from test_dialect4 import sample
        except ImportError:
            from tests.test_dialect4 import sample
        count=0
        for path in sorted((HERE.parent/"contracts").glob("*.json")):
            c=project(read_json(path));d=c.declaration()
            for interaction in d["interactions"].values():
                typ=interaction["value"];value=sample(d,typ)
                self.assertEqual(decode_xml(c,typ,encode_xml(c,typ,value)),value)
                self.assertEqual(decode_json_lines(c,typ,encode_json_lines(c,typ,[value,value])),[value,value])
                count+=1
        self.assertEqual(count,410)

    def test_file_null_utf8_and_invalid(self):
        c=self.contract;v=point();v["metrics"]={"a\n&é":"1/2"}
        self.assertEqual(decode_xml(c,"SyntheticPoint",encode_xml(c,"SyntheticPoint",v)),v)
        self.assertEqual(decode_json_lines(c,"SyntheticPoint",encode_json_lines(c,"SyntheticPoint",[v])),[v])
        with self.assertRaises(ModelError):decode_xml(c,"MaybeQuantity",'<null>bad</null>')
        with self.assertRaises(ModelError):decode_xml(c,"MaybeQuantity",'<null extra="x"/>')
        with self.assertRaises(ModelError):decode_json_lines(c,"MaybeQuantity","null")
        self.assertEqual(decode_json_lines(c,"MaybeQuantity","null\n"),[None])

    def test_schema_and_sdk_extended(self):
        d=self.contract.declaration();Draft202012Validator(read_json(HERE/"schema.json")).validate(d)
        ns={};exec(compile(python_sdk(self.contract),"generated.py","exec"),ns)
        self.assertEqual(ns["INTERACTIONS"],d["interactions"])
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp);(path/"sdk.mjs").write_text(javascript_sdk(self.contract),encoding="utf-8")
            (path/"sample.json").write_text(json.dumps(point()),encoding="utf-8")
            (path/"test.mjs").write_text("""import * as sdk from './sdk.mjs';
import {readFileSync} from 'node:fs';
const v=JSON.parse(readFileSync(new URL('./sample.json',import.meta.url)));
sdk.validateSeriesSample('sample_history',v);
sdk.validateActionValue('analyze_batch','feedback',{completed:'1',total:'2'});
for(const change of [{offset:'9223372036854775808'},{axes:['1','2']},{estimate:'1/1'},{metrics:{'':'1'}}]) {
 let refused=false;try{sdk.validateSeriesSample('sample_history',{...v,...change})}catch{refused=true}
 if(!refused)throw Error('invalid sample admitted');
}
""",encoding="utf-8")
            node=shutil.which("node");self.assertIsNotNone(node)
            done=run_bounded([node,str(path/"test.mjs")],cwd=str(path),capture_output=True)
            self.assertEqual(done.returncode,0,
                             f"the node series-sample probe exited {done.returncode}: "
                             f"{(done.stderr or b'').decode('utf-8','replace')!r}")

    def test_rust_sdk_and_portable_corpus(self):
        text=corpus(self.contract)
        self.assertEqual(verify(self.contract,text),34)
        self.assertEqual(text,corpus(self.contract))
        rust=shutil.which("rustc");self.assertIsNotNone(rust)
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/"sdk.rs";path.write_text(rust_sdk(self.contract),encoding="utf-8")
            done=run_bounded([rust,"--edition=2021","--crate-type=lib","-Dwarnings",str(path),
                              "-o",str(Path(temp)/"liboaif4.rlib")],capture_output=True)
            self.assertEqual(done.returncode,0,
                             "rustc refused the emitted sdk: "
                             + (done.stderr or b"").decode("utf-8", "replace")[-400:])

if __name__ == "__main__":unittest.main(verbosity=2)
