"""Exact review payload roundtrips across an independent JSON parser."""
import copy
import subprocess
import unittest

from oaif.contract import ROOT, InvalidContract, canonical, load
from oaif.payload import pack, unpack


class PayloadChecks(unittest.TestCase):
    def test_exact_extended_review_payloads(self):
        structured = load(ROOT/"examples/structured_data.yaml")
        value = load(ROOT/"examples/values/structured.json")
        image = load(ROOT/"examples/ai_perception.yaml")
        image["types"]["Image"]["shape"] = [2,{"max":2}]
        cases = [(structured,value),
                 (image,{"format":"oaif.value/2.0.0","type":"Image","value":{"shape":[2,2],"data":["0","1","2","255"]}})]
        for kind, val in (("uint64","18446744073709551615"),("int64","-9223372036854775808"),
                          ("float64","3ff0000000000000"),("rational","1/3"),("bool",False),("unit",None)):
            cases.append((structured,{"format":"oaif.value/2.0.0","type":kind,"value":val}))
        for contract, document in cases:
            with self.subTest(document=document):
                blob = pack(contract,document)
                # Independent JSON parser/serializer; compares the review document, not native runtime semantics.
                peer = subprocess.run(["node","-e","const fs=require('node:fs');const x=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(x.document));"],input=blob,stdout=subprocess.PIPE,check=True,timeout=10)
                import json
                self.assertEqual(json.loads(peer.stdout),document)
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
