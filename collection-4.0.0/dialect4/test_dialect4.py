"""Exercise the independent 4.0 model and offline representation artifacts."""
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "test_fixtures" / "dialect4"))

from jsonschema import Draft202012Validator
from model import Contract, ModelError, read_json
from project import project
from bindings import encode_json, decode_json, encode_table, decode_table
from sdk import python_sdk, javascript_sdk
from study_provider import Provider
from conformance import corpus, verify

HERE = Path(__file__).resolve().parent



def sample(doc, typ):
    if typ == "bool": return True
    if typ in ("uint32","uint64","rational"): return "1"
    spec = doc["types"][typ]
    f = spec["form"]
    if f == "text": return "sample"
    if f == "octets": return "00"*min(32,spec["limit"])
    if f == "number": return spec["bounds"][0]
    if f == "enum": return next(iter(spec["symbols"]))
    if f == "list": return [sample(doc,spec["element"])]
    if f == "struct":
        return {k:sample(doc,v["type"]) for k,v in spec["fields"].items() if v["presence"]=="required"}
    if f == "choice":
        tag = next(iter(spec["alternatives"]))
        return {"tag":tag, "value":sample(doc,spec["alternatives"][tag])}
    raise AssertionError(f)


class DialectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = sorted((HERE.parent/"contracts").glob("*.json"))
        cls.contracts = [project(read_json(p)) for p in cls.paths]
        cls.schema = Draft202012Validator(read_json(HERE/"schema.json"))
        cls.study = Contract(read_json(HERE/"study-contract.json"))

    def test_collection_projection_and_schema(self):
        self.assertEqual(len(self.contracts),25)
        count=0
        for c in self.contracts:
            d=c.declaration()
            self.schema.validate(d)
            for name, m in d["interactions"].items():
                typ=m["value"]
                v=sample(d,typ)
                c.observation(name,v)
                self.assertEqual(decode_json(c,typ,encode_json(c,typ,v)),v)
                self.assertEqual(decode_table(c,typ,encode_table(c,typ,[v])),[v])
                # Explicit unavailable branch and rejection of an unknown struct field.
                unavailable=copy.deepcopy(v)
                unavailable["content"]={"tag":"unavailable","value":{"reason":"not_assessed"}}
                c.observation(name,unavailable)
                bad={**v,"unexpected":True}
                with self.assertRaises(ModelError):
                    c.observation(name,bad)
                count+=1
        self.assertEqual(count,410)

    def test_portable_collection_contract_fixtures(self):
        count = 0
        for contract in self.contracts:
            text = corpus(contract)
            self.assertEqual(text, corpus(contract))
            count += verify(contract, text)
            first = json.loads(text.splitlines()[0])
            first["role"] = "undeclared"
            with self.assertRaises(ModelError):
                verify(contract, json.dumps(first) + "\n")
        self.assertEqual(count, 820)

    def test_bad_declarations(self):
        original=self.contracts[0].declaration()
        for change in (
            lambda d:d.update(format="oaif/3.0.0"),
            lambda d:d["types"].update(Recursive={"form":"list","element":"Recursive","limit":1}),
            lambda d:d["types"].update(Bad={"form":"enum","symbols":{"a":1,"b":1}}),
            lambda d:d["types"].update(Bad={"form":"number","representation":"rational","bounds":["1","0"]}),
            lambda d:d["types"].update(Bad={"form":"list","element":"Missing","limit":1}),
        ):
            d=copy.deepcopy(original)
            change(d)
            with self.assertRaises(ModelError):
                Contract(d)

    def test_minimum_cardinality(self):
        doc = {
            "format": "oaif/4.0.0", "identity": "org.example.engineering.cardinality",
            "revision": "4.0.0", "purpose": "Bounded engineering document fields",
            "types": {
                "Statement": {"form": "text", "min_length": 2, "limit": 8},
                "Needs": {"form": "list", "element": "Statement", "min_length": 2, "limit": 3},
            },
            "interactions": {"needs": {"interaction": "observation", "value": "Needs",
                                       "availability": "optional", "purpose": "Example needs document"}},
        }
        self.schema.validate(doc)
        c = Contract(doc)
        examples = [(["ab", "cd"], True), (["ab", "cd", "ef"], True),
                    (["a", "cd"], False), (["ab"], False), ([], False),
                    (["ab", "cd", "ef", "gh"], False), (["123456789", "ab"], False),
                    (["\u00e9", "ab"], True)]
        for value, valid in examples:
            if valid:
                c.observation("needs", value)
            else:
                with self.assertRaises(ModelError):
                    c.observation("needs", value)
        for name, minimum in [("Statement", 9), ("Needs", 4), ("Needs", True), ("Statement", -1)]:
            invalid = copy.deepcopy(doc)
            invalid["types"][name]["min_length"] = minimum
            with self.assertRaises(ModelError):
                Contract(invalid)
        self.assertEqual(verify(c, corpus(c)), 2)
        node = shutil.which("node")
        self.assertIsNotNone(node, "Node is required for ECMAScript SDK evidence")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "contract.mjs").write_text(javascript_sdk(c), encoding="utf-8")
            script = "import {validateObservation} from './contract.mjs';\n"
            script += "const cases = " + json.dumps(examples) + ";\n"
            script += "for (const [value, expected] of cases) { let accepted=true; try { validateObservation('needs', value); } catch { accepted=false; } if (accepted!==expected) throw new Error('cardinality mismatch'); }"
            (path / "test.mjs").write_text(script, encoding="utf-8")
            subprocess.run([node, str(path / "test.mjs")], capture_output=True, text=True, check=True)

    def test_unicode_character_cardinality(self):
        doc = {
            "format": "oaif/4.0.0", "identity": "org.example.engineering.unicode_length",
            "revision": "4.0.0", "purpose": "Unicode engineering document labels",
            "types": {"Label": {"form": "text", "min_length": 6, "limit": 8,
                                "min_chars": 2, "max_chars": 2}},
            "interactions": {"label": {"interaction": "observation", "value": "Label",
                                       "availability": "optional", "purpose": "Example label"}},
        }
        self.schema.validate(doc)
        c = Contract(doc)
        examples = [("\U0001f600\u00e9", True), ("\u20ac\u20ac", True),
                    ("\U0001f600\U0001f600", True), ("ab", False),
                    ("\U0001f600", False), ("\u00e9\u00e9\u00e9", False),
                    ("\u20ac\u20ac\u20ac", False)]
        for value, valid in examples:
            if valid:
                c.observation("label", value)
            else:
                with self.assertRaises(ModelError):
                    c.observation("label", value)
        self.assertEqual(verify(c, corpus(c)), 2)
        for changes in ({"min_chars": 3}, {"max_chars": 1}, {"limit": 5}, {"max_chars": True}, {"min_chars": -1}):
            invalid = copy.deepcopy(doc)
            invalid["types"]["Label"].update(changes)
            with self.assertRaises(ModelError):
                Contract(invalid)
        empty = copy.deepcopy(doc)
        empty["types"]["Label"] = {"form": "text", "limit": 8, "max_chars": 0}
        self.assertEqual(verify(Contract(empty), corpus(Contract(empty))), 2)
        node = shutil.which("node")
        self.assertIsNotNone(node, "Node is required for ECMAScript SDK evidence")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "contract.mjs").write_text(javascript_sdk(c), encoding="utf-8")
            script = "import {validateObservation} from './contract.mjs';\n"
            script += "const cases = " + json.dumps(examples) + ";\n"
            script += "for (const [value, expected] of cases) { let accepted=true; try { validateObservation('label', value); } catch { accepted=false; } if (accepted!==expected) throw new Error('character cardinality mismatch'); }"
            (path / "test.mjs").write_text(script, encoding="utf-8")
            subprocess.run([node, str(path / "test.mjs")], capture_output=True, text=True, check=True)

    def test_loss_refusal(self):
        d=read_json(self.paths[0])
        d["profiles"]=["unknown"]
        with self.assertRaises(ModelError): project(d)

    def test_value_errors(self):
        c=self.study
        for token in ("-0","01","2/4","1/1",1,"1/0"):
            with self.assertRaises((ModelError,ValueError)):
                c.calculation_request("convert",{"value":token,"source_unit":"m","target_unit":"m"})
        with self.assertRaises(ModelError): decode_json(c,"Quantity",'"1/0"')
        with self.assertRaises(ModelError): decode_json(c,"SummaryInput",'{"samples":[],"samples":["1"],"unit":"m"}')
        with self.assertRaises(ModelError): decode_table(c,"SummaryInput","unit,samples\n")
        with self.assertRaises(ModelError): decode_table(c,"SummaryInput","samples,unit\n[]\n")

    def test_python_sdk(self):
        for c in self.contracts+[self.study]:
            code=python_sdk(c)
            ns={}
            exec(compile(code,"generated.py","exec"),ns)
            self.assertEqual(ns["INTERACTIONS"],c.declaration()["interactions"])

    def test_javascript_sdk(self):
        node=shutil.which("node")
        self.assertIsNotNone(node,"Node is required for ECMAScript SDK evidence")
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)
            modules=[]
            fixtures={}
            for i,c in enumerate(self.contracts+[self.study]):
                filename=f"contract{i}.mjs"
                (path/filename).write_text(javascript_sdk(c),encoding="utf-8")
                modules.append(filename)
                d=c.declaration()
                fixtures[filename]={k:sample(d,m["value"]) for k,m in d["interactions"].items() if "value" in m}
            (path/"fixtures.json").write_text(json.dumps(fixtures),encoding="utf-8")
            script="const modules = "+json.dumps(modules)+";\n"
            script+="import {readFileSync} from 'node:fs'; const fixtures=JSON.parse(readFileSync(new URL('./fixtures.json',import.meta.url))); for (const name of modules) { const m=await import('./'+name); for (const k of Object.keys(m.declaration.interactions)) { if (JSON.stringify(m.interaction(k)) !== JSON.stringify(m.declaration.interactions[k])) throw new Error(k); if (Object.hasOwn(fixtures[name],k)) { const v=fixtures[name][k]; m.validateObservation(k,v); let rejected=false; try { m.validateObservation(k,{...v,unexpected:true}); } catch { rejected=true; } if (!rejected) throw new Error('invalid observation admitted'); } } }\nconsole.log(modules.length);\n"
            (path/"test.mjs").write_text(script,encoding="utf-8")
            result=subprocess.run([node,str(path/"test.mjs")],capture_output=True,text=True,check=True)
            self.assertEqual(result.stdout.strip(),"26")

    def test_study_provider(self):
        self.schema.validate(self.study.declaration())
        p=Provider()
        self.assertEqual(p.invoke("convert",{"value":"1","source_unit":"km","target_unit":"m"}),{"value":"1000","unit":"m"})
        self.assertEqual(p.invoke("summarize",{"samples":["1","2"],"unit":"m"})["mean"],"3/2")
        self.assertEqual(p.invoke("compare",{"baseline":"2","candidate":"1","unit":"kg"})["difference"],"-1")
        self.assertEqual(p.invoke("coverage",{"planned":["a","b"],"observed":["a"]})["fraction"],"1/2")
        with self.assertRaises(ModelError):p.invoke("convert",{"value":"1","source_unit":"m","target_unit":"g"})
        with self.assertRaisesRegex(ModelError, "empty_samples"):
            p.invoke("summarize", {"samples": [], "unit": "m"})
        with self.assertRaisesRegex(ModelError, "out_of_range"):
            p.invoke("convert", {"value": "1000000000000", "source_unit": "km", "target_unit": "m"})
        with self.assertRaisesRegex(ModelError, "duplicate_label"):
            p.invoke("coverage", {"planned": ["a", "a"], "observed": []})
        self.assertNotIn("oaif.contract", sys.modules)
        self.assertNotIn("oaif.value", sys.modules)


if __name__=="__main__":
    unittest.main(verbosity=2)
