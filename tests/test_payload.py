"""Exact review payload roundtrips across an independent JSON parser."""
import copy
import subprocess
import unittest

from oaif.artifacts import REVIEW_VALUE_FORMAT
from oaif.contract import ROOT, InvalidContract, load
from oaif.payload import pack, unpack


class PayloadChecks(unittest.TestCase):
    def test_exact_extended_review_payloads(self):
        structured = load(ROOT/"examples/structured_data.yaml")
        value = load(ROOT/"examples/values/structured.json")
        value["value"]["metadata"] = {"\ue000":"bmp","\U00010000":"supplementary","10":"ten","2":"two"}
        image = load(ROOT/"examples/ai_perception.yaml")
        image["types"]["Image"]["shape"] = [2,{"max":2}]
        cases = [(structured,value),
                 (image,{"format":REVIEW_VALUE_FORMAT,"type":"Image","value":{"shape":[2,2],"data":["0","1","2","255"]}})]
        for kind, val in (("uint64","18446744073709551615"),("int64","-9223372036854775808"),
                          ("float64","3ff0000000000000"),("rational","1/3"),("bool",False),("unit",None)):
            cases.append((structured,{"format":REVIEW_VALUE_FORMAT,"type":kind,"value":val}))
        for contract, document in cases:
            with self.subTest(document=document):
                blob = pack(contract,document)
                # Independent canonical JSON encoding, including scalar-order object keys.
                script = """const fs=require('node:fs');
const cmp=(a,b)=>{const x=Array.from(a,c=>c.codePointAt(0)), y=Array.from(b,c=>c.codePointAt(0));
for(let i=0;i<Math.min(x.length,y.length);i++){if(x[i]!==y[i])return x[i]-y[i];}return x.length-y.length;};
const enc=x=>x===null||typeof x!=='object'?JSON.stringify(x):Array.isArray(x)?'['+x.map(enc).join(',')+']':'{'+Object.keys(x).sort(cmp).map(k=>JSON.stringify(k)+':'+enc(x[k])).join(',')+'}';
process.stdout.write(enc(JSON.parse(fs.readFileSync(0,'utf8'))));"""
                peer = subprocess.run(["node","-e",script],input=blob,stdout=subprocess.PIPE,check=True,timeout=10)
                self.assertEqual(peer.stdout,blob)
                self.assertEqual(unpack(contract,blob),document)

    def test_payload_refusal(self):
        contract=load(ROOT/"examples/temperature.yaml")
        document=load(ROOT/"examples/values/temperature.json")
        blob=pack(contract,document)
        altered=copy.deepcopy(contract)
        altered["description"]+=" Modified"
        for other, raw in ((altered,blob),(contract,blob+b"\n"),(contract,b'{"format":"wrong"}'),(contract,b'{"format":1,"format":2}'),
                           (contract,b"x"*1048577),(contract,b"\xff"),(contract,b"["*500)):
            with self.assertRaises(InvalidContract):
                unpack(other,raw)
        # The shared parser reports through this module, not through its own home prefix, and it
        # keeps the guard that fired instead of collapsing every refusal into one syntax complaint.
        for raw, phrase in ((b'{"format":1,"format":2}', "duplicate key 'format'"),
                            (b'{"format"1}', "invalid JSON")):
            with self.subTest(blob=raw):
                with self.assertRaisesRegex(InvalidContract, r"^payload: ") as caught:
                    unpack(contract, raw)
                self.assertIn(phrase, str(caught.exception))


if __name__ == "__main__":
    unittest.main()
