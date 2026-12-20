import copy
import unittest
from oaif.artifacts import REVIEW_VALUE_FORMAT
from oaif.contract import ROOT, InvalidContract, load, validate, compare
from oaif.value import validate_value

EX=ROOT/"examples"
def fixture(n):return load(EX/(n+".yaml"))
def val(t,v):return {"format":REVIEW_VALUE_FORMAT,"type":t,"value":v}
class ValueTests(unittest.TestCase):
    def test_examples(self):
        for contract,name in (("temperature","temperature"),("structured_data","structured")):
            validate_value(fixture(contract),load(EX/"values"/(name+".json")))
    def test_primitives(self):
        d=fixture("temperature")
        for t,v in (("uint64","18446744073709551615"),("int64","-9223372036854775808"),("rational","1/3"),("decimal","-0.125"),("bool",False),("unit",None),("float16","3c00"),("bfloat16","3f80"),("float64","3ff0000000000000")):
            with self.subTest(t=t):validate_value(d,val(t,v))
        for t,v in (("uint64","18446744073709551616"),("int8","128"),("uint8",1),("bool",1),("unit","null"),("rational","2/4"),("rational","0.5"),("decimal","1/3"),("float32","7f800000"),("float32","80000000"),("float32","3F800000"),("float16","000"),("float64","ffffffffffffffff")):
            with self.subTest(t=t,v=v),self.assertRaises(InvalidContract):validate_value(d,val(t,v))
    def test_member_range(self):
        d=fixture("temperature");v=load(EX/"values/temperature.json")
        for bad in ("42c80000", "c2480000"):
            v["value"]=bad
            with self.assertRaises(InvalidContract):validate_value(d,v)
    def test_records(self):
        d=fixture("structured_data")
        original=load(EX/"values/structured.json")
        omitted=copy.deepcopy(original);del omitted["value"]["label"];validate_value(d,omitted)
        cases=[("label",False),("blob","abC"),("items",["256"]),("fixed",["0"]),("metadata",{"x"*17:"x"}),("variant",{"tag":"missing","value":None}),("extra",True)]
        for field,bad in cases:
            v=copy.deepcopy(original);v["value"][field]=bad
            with self.subTest(field=field),self.assertRaises(InvalidContract):validate_value(d,v)
        v=copy.deepcopy(original);del v["value"]["blob"]
        with self.assertRaises(InvalidContract):validate_value(d,v)
    def test_tensor(self):
        d=fixture("ai_perception")
        d["types"]["Image"]["shape"]=[2,{"max":2}]
        for shape,data in (([2,2],["0","1","2","3"]),([2,0],[])):
            validate_value(d,val("Image",{"shape":shape,"data":data}))
        for shape,data in (([2,3],["0"]*6),([2,2],["0"]),([True,2],["0","0"]),([2,2],["256"]*4)):
            with self.assertRaises(InvalidContract):validate_value(d,val("Image",{"shape":shape,"data":data}))
    def test_identity_newline_and_compare_type_distinction(self):
        d=fixture("temperature");bad=copy.deepcopy(d);bad["id"]+="\n"
        with self.assertRaises(InvalidContract):validate(bad)
        a=copy.deepcopy(d);b=copy.deepcopy(d)
        a["extensions"]={"org.example.note":True};b["extensions"]={"org.example.note":1}
        self.assertEqual(compare(a,b)["status"],"NOT_PROVEN")


if __name__ == "__main__":
    unittest.main()
