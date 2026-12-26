"""Exercise the independent 4.0 model and offline representation artifacts.

Folded into the discovery root on 2026-12-23 by owner decision F-6, recorded in
`governance/owner-decisions-2026-12-22.md`, so that the required consolidated verdict executes this
suite instead of leaving it to the collection-scoped workflow. The suite keeps its fixtures ahead of
the dialect directory on `sys.path`, exactly as the collection harness ordered them, and restores the
path once every dialect name is bound: leaving the collection directory on the path would let a bare
`sdk`, `bindings` or `conformance` import elsewhere in the process reach this dialect instead of the
repository's own tree of that name.
"""
import builtins
import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import types

from collection_lane import COMPAT_FORMAT, DIALECT_DIR, DIALECT_FORMAT, FIXTURE_DIR, REVISION
from probe_bounds import run_bounded

ROOT = Path(__file__).resolve().parent.parent
DIALECT = DIALECT_DIR
_PATH_BEFORE = list(sys.path)
sys.path[:0] = [str(FIXTURE_DIR), str(DIALECT)]

from jsonschema import Draft202012Validator
from model import Contract, FORMAT, ModelError, read_json
from project import project
from bindings import encode_json, decode_json, encode_table, decode_table
from sdk import python_sdk, javascript_sdk, rust_sdk
from file_formats import encode_xml, decode_xml
from study_provider import Provider
from conformance import corpus, verify

sys.path[:] = _PATH_BEFORE
HERE = DIALECT

#: The dialect modules this suite loads, named so the independence leg of `test_study_provider` can
#: scan each one rather than trusting that a shared process happens to leave a name unloaded.
DIALECT_MODULES = ("model", "project", "bindings", "sdk", "conformance", "study_provider",
                   "study_math")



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


def oaif_bindings(module):
    """The names in this module's namespace that come from the repository's 3.0 ``oaif`` package.

    A module object is read by its own name and any other value by the module that defined it, so a
    plain ``import oaif.contract`` and a ``from oaif.value import InvalidValue`` are both caught while
    a re-exported dialect symbol is not.
    """
    bound = []
    for attr, value in vars(module).items():
        if attr.startswith("__"):
            continue
        origin = value.__name__ if isinstance(value, types.ModuleType) else getattr(value, "__module__", None)
        if isinstance(origin, str) and (origin == "oaif" or origin.startswith("oaif.")):
            bound.append(f"{module.__name__}.{attr}")
    return sorted(bound)


class DialectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths = sorted((HERE.parent/"contracts").glob("*.json"))
        cls.contracts = [project(read_json(p)) for p in cls.paths]
        cls.schema = Draft202012Validator(read_json(HERE/"schema.json"))
        cls.study = Contract(read_json(HERE/"study-contract.json"))

    def test_collection_projection_and_schema(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        _before, fence, snippet = readme.partition("```json\n")
        self.assertTrue(fence, "README has no normative JSON example")
        raw, end, _after = snippet.partition("\n```")
        self.assertTrue(end, "README's normative JSON example has no closing fence")
        example = json.loads(raw)
        self.assertEqual(example["format"], FORMAT)
        self.assertEqual(FORMAT, self.schema.schema["properties"]["format"]["const"])
        self.schema.validate(example)
        contract = Contract(example)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "readme-contract.json"
            path.write_text(raw, encoding="utf-8")
            result = subprocess.run([sys.executable, str(HERE / "cli.py"), "validate", str(path)],
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), contract.declaration())
            for malformed in ('{"value": NaN}', '{"value": Infinity}', '{"value": -Infinity}',
                              '{"value": 0, "value": 1}'):
                path.write_text(malformed, encoding="utf-8")
                with self.assertRaises(ModelError):
                    read_json(path)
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

    def test_unicode_scalar_and_portable_json_boundaries(self):
        doc = {"format": FORMAT, "identity": "org.example.portability", "revision": REVISION,
               "purpose": "portable value probes",
               "types": {"Text": {"form": "text", "limit": 8},
                         "Items": {"form": "list", "element": "Text", "limit": 3},
                         "Pair": {"form": "array", "element": "Text", "length": 2},
                         "Mapping": {"form": "map", "element": "Text", "limit": 2, "key_limit": 16},
                         "Bytes": {"form": "octets", "limit": 2}},
               "interactions": {"value": {"interaction": "observation", "value": "Text",
                                          "availability": "required", "purpose": "portable probe"}}}
        c = Contract(doc)
        for value in ("", "é", "😀😀", "\ufffe", "\uffff", "\u2028", "\x00", "\r\n"):
            self.assertEqual(c.value("Text", value), value)
            self.assertEqual(decode_xml(c, "Text", encode_xml(c, "Text", value)), value)
            self.assertEqual(decode_json(c, "Text", encode_json(c, "Text", value)), value)
        for bad in ("\ud800", "\udfff", "😀😀x"):
            with self.assertRaises(ModelError):
                c.value("Text", bad)
        with self.assertRaises(ModelError):
            c.value("Mapping", {"\ud800": "valid"})
        for bad in ('"\\ud800"', '"\\udfff"', 'NaN', 'Infinity', '-Infinity', '1e9999'):
            with self.assertRaises(ModelError):
                decode_json(c, "Text", bad)
        with self.assertRaises(ModelError):
            decode_xml(c, "Text", '<!DOCTYPE text [<!ENTITY x "safe">]><text>"&x;"</text>')
        with self.assertRaises(ModelError):
            Contract({**doc, "purpose": "\ud800"})
        for bad in ("000000", "AA", "٠٠", "ab\n"):
            with self.assertRaises(ModelError):
                c.value("Bytes", bad)
        node = shutil.which("node")
        self.assertIsNotNone(node, "Node is required for ECMAScript differential evidence")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            (path / "contract.mjs").write_text(javascript_sdk(c), encoding="utf-8")
            (path / "test.mjs").write_text(r'''import {validateValue} from './contract.mjs';
const good=[['Text',''],['Text','\u00e9'],['Text','\u{1f600}\u{1f600}'],['Text','\ufffe'],
 ['Items',['a','b']],['Pair',['a','b']],['Mapping',JSON.parse('{"__proto__":"a"}')],['Bytes','00ab']];
const bad=[['Text','\ud800'],['Text','\udfff'],['Text','\u{1f600}\u{1f600}x'],['Mapping',{'\ud800':'a'}],
 ['Items',Array(1)],['Pair',Array(2)],['Mapping',new Date()],['Mapping',new Map()],
 ['Mapping',{get a(){return 'a'}}],['Items',Object.assign(['a'],{extra:'x'})],
 ['Items',new (class extends Array {})(1)],['Bytes','000000'],['Bytes','AA'],['Bytes','ab\n']];
for(const [kind,value] of good) validateValue(kind,value);
for(const [kind,value] of bad){let rejected=false;try{validateValue(kind,value)}catch{rejected=true}
 if(!rejected) throw Error('non-JSON or invalid value admitted: '+kind);}
''', encoding="utf-8")
            done = run_bounded([node, str(path / "test.mjs")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)

    def test_portable_enum_codes_and_generator_name_collision(self):
        doc = {"format": FORMAT, "identity": "org.example.enum_code", "revision": REVISION,
               "purpose": "portable enum codes", "types": {"Code": {"form": "enum", "symbols": {"A": -(2**53-1), "B": 2**53-1}}},
               "interactions": {"value": {"interaction": "observation", "value": "Code",
                                          "availability": "required", "purpose": "code probe"}}}
        c = Contract(doc)
        self.schema.validate(doc)
        self.assertIn('9007199254740991', javascript_sdk(c))
        for value in (2**53, -(2**53), 2**53+1):
            invalid = copy.deepcopy(doc)
            invalid["types"]["Code"]["symbols"]["B"] = value
            self.assertFalse(self.schema.is_valid(invalid))
            with self.assertRaises(ModelError):
                Contract(invalid)
        python_collision = copy.deepcopy(doc)
        python_collision["types"]["INTERACTIONS"] = {"form": "text", "limit": 1}
        with self.assertRaises(ModelError):
            python_sdk(Contract(python_collision))
        for name in ("String", "Vec", "Option", "BTreeMap"):
            invalid = copy.deepcopy(doc)
            invalid["types"][name] = {"form": "text", "limit": 1}
            with self.assertRaises(ModelError):
                rust_sdk(Contract(invalid))
        rust_collision = copy.deepcopy(doc)
        rust_collision["types"]["Choice"] = {"form": "choice", "alternatives": {"match": "Code"}}
        with self.assertRaises(ModelError):
            rust_sdk(Contract(rust_collision))

    def test_corpus_fails_closed_on_omission_duplication_and_wrong_contract(self):
        contract = self.study
        source = corpus(contract)
        self.assertEqual(verify(contract, source), 34)
        rows = source.splitlines()
        for perturbed in (rows[:-1], [rows[0]] + rows, [rows[0]], []):
            with self.assertRaises(ModelError):
                verify(contract, "\n".join(perturbed) + "\n")
        first = json.loads(rows[0])
        for key, value in (("revision", "9.9.9"), ("declaration_sha256", "0" * 64), ("unexpected", True)):
            with self.assertRaises(ModelError):
                verify(contract, "\n".join([json.dumps({**first, key: value})] + rows[1:]) + "\n")
        with self.assertRaises(ModelError):
            verify(contract, source.rstrip("\n"))
        different_contract = Contract({**contract.declaration(), "purpose": "Different but same ID and revision"})
        with self.assertRaises(ModelError):
            verify(different_contract, source)
        # JSON's U+2028 line separator is legal inside a string, not a JSON-lines record break.
        text_contract = Contract({"format": FORMAT, "identity": "org.example.text_corpus", "revision": REVISION,
                                  "purpose": "line separator", "types": {"Text": {"form": "text", "limit": 8}},
                                  "interactions": {"value": {"interaction": "observation", "value": "Text", "availability": "required", "purpose": "text"}}})
        records = [json.loads(row) for row in corpus(text_contract).splitlines()]
        records[0]["value"] = "\u2028"
        self.assertEqual(verify(text_contract, "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in records)), 2)

    def test_corpus_handles_nullable_map_and_single_item_unique_list(self):
        doc = {"format": FORMAT, "identity": "org.example.nullable", "revision": REVISION,
               "purpose": "nullable mapping and bounded uniqueness", "types": {
                   "Mapping": {"form": "map", "element": "bool", "limit": 2, "key_limit": 32},
                   "NullableMapping": {"form": "nullable", "element": "Mapping"},
                   "Single": {"form": "list", "element": "bool", "limit": 1, "unique": True}},
               "interactions": {"mapValue": {"interaction": "observation", "value": "NullableMapping", "availability": "required", "purpose": "map"},
                                "single": {"interaction": "observation", "value": "Single", "availability": "required", "purpose": "single"}}}
        contract = Contract(doc)
        self.assertEqual(verify(contract, corpus(contract)), 4)

    def test_boolean_domain_and_rust_edition(self):
        doc = {"format": FORMAT, "identity": "org.example.switches", "revision": REVISION,
               "purpose": "Boolean domain", "types": {
                   "Pair": {"form": "list", "element": "bool", "limit": 4,
                            "unique": True, "min_length": 2},
                   "State": {"form": "struct", "fields": {
                       "gen": {"type": "bool", "presence": "required"}}}},
               "interactions": {"switches": {"interaction": "observation", "value": "Pair",
                                              "availability": "required", "purpose": "states"}}}
        contract = Contract(doc)
        for pair in ([False, True], [True, False]):
            self.assertEqual(contract.value("Pair", pair), pair)
        with self.assertRaises(ModelError):
            contract.value("Pair", [True, True])
        self.assertEqual(verify(contract, corpus(contract)), 2)
        source = rust_sdk(contract)
        self.assertIn("pub r#gen: bool,", source)
        self.assertIn("pub type Pair = Vec<bool>;", source)
        doc["types"]["Pair"]["min_length"] = 3
        with self.assertRaisesRegex(ModelError, "unique boolean"):
            Contract(doc)
        doc["types"]["Pair"]["unique"] = False
        Contract(doc)

    def test_root_validator_canonical_json_and_controlled_yaml(self):
        doc = self.contracts[0].declaration()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "record.json"
            path.write_text(json.dumps(doc), encoding="utf-8")
            def validate(path):
                return run_bounded([sys.executable, "-B", "-X", "utf8", "-m", "oaif", "validate", str(path)],
                                   cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
            result = validate(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout), doc)
            yaml_file = path.with_suffix(".yaml")
            yaml_file.write_text("format: " + FORMAT + "\n" + "".join(
                key + ": " + json.dumps(value, ensure_ascii=False) + "\n"
                for key, value in doc.items() if key != "format"), encoding="utf-8")
            controlled = validate(yaml_file)
            self.assertEqual(controlled.returncode, 0, controlled.stderr)
            self.assertEqual(controlled.stdout, result.stdout)
            doc["types"] = {"Impossible": {"form": "list", "element": "bool", "limit": 3,
                                           "unique": True, "min_length": 3}}
            path.write_text(json.dumps(doc), encoding="utf-8")
            rejected = validate(path)
            self.assertEqual(rejected.returncode, 2)
            self.assertIn("unique boolean", rejected.stderr)

    def test_bad_declarations(self):
        original=self.contracts[0].declaration()
        for change in (
            lambda d:d.update(format=COMPAT_FORMAT),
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
            "format": DIALECT_FORMAT, "identity": "org.example.engineering.cardinality",
            "revision": REVISION, "purpose": "Bounded engineering document fields",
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
            done = run_bounded([node, str(path / "test.mjs")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0,
                             "the node cardinality probe exited " + str(done.returncode)
                             + ": " + (done.stderr or "")[-400:])

    def test_unicode_character_cardinality(self):
        doc = {
            "format": DIALECT_FORMAT, "identity": "org.example.engineering.unicode_length",
            "revision": REVISION, "purpose": "Unicode engineering document labels",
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
            done = run_bounded([node, str(path / "test.mjs")], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0,
                             "the node cardinality probe exited " + str(done.returncode)
                             + ": " + (done.stderr or "")[-400:])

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
            result=run_bounded([node,str(path/"test.mjs")],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,"the node declaration-parity probe exited "
                             + str(result.returncode) + ": " + (result.stderr or "")[-400:])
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
        # Owner decision F-6 kept this leg's claim -- the reference provider reaches no part of the
        # repository's 3.0 package -- but not its mechanism. Written here it read `self.assertNotIn
        # ("oaif.contract", sys.modules)` and the same for `oaif.value`; in one shared discovery process
        # an unrelated suite loads those names first, so a bare absence check passes vacuously or fails
        # for a reason that has nothing to do with the provider. Three checks replace it, together
        # stronger than the pair they replace: no import the provider path performs names `oaif`, which
        # a cached-module import satisfies and a `sys.modules` read cannot see; running the provider
        # loads no new `oaif` module, which is the original check and is what still bites when this
        # module runs alone under `collection/run_checks.py`; and no dialect module binds an
        # `oaif` symbol, which is what still bites when the reach is a module-level import made before
        # any test method ran.
        requested = []
        real_import = builtins.__import__

        def watch(name, *args, **kwargs):
            requested.append(name)
            return real_import(name, *args, **kwargs)

        before = {n for n in sys.modules if n == "oaif" or n.startswith("oaif.")}
        builtins.__import__ = watch
        try:
            provider = Provider()
            import json as _control  # noqa: F401  a name the watcher below must be able to see
            provider.invoke("convert", {"value": "1", "source_unit": "km", "target_unit": "m"})
            provider.invoke("summarize", {"samples": ["1", "2"], "unit": "m"})
        finally:
            builtins.__import__ = real_import
        self.assertIn("json", requested, "the import watcher recorded no import statement at all, so "
                                         "the empty oaif result below would prove nothing")
        self.assertEqual(sorted(n for n in requested if n == "oaif" or n.startswith("oaif.")), [],
                         "the 4.0 reference provider imports the repository's 3.0 package")
        self.assertEqual(
            {n for n in sys.modules if n == "oaif" or n.startswith("oaif.")} - before, set(),
            "running the 4.0 reference provider loaded a module of the repository's 3.0 package")
        bound = []
        for name in DIALECT_MODULES:
            module = sys.modules.get(name)
            self.assertIsNotNone(module, f"{name} is not loaded, so the binding scan below is vacuous")
            bound += oaif_bindings(module)
        self.assertEqual(bound, [], "a dialect module binds a symbol defined by the repository's "
                                    "3.0 package, so the independent dialect is not independent")

        class Legacy:
            pass

        Legacy.__module__ = "oaif.contract"
        holder = types.ModuleType("dialect_independence_control")
        holder.legacy = Legacy
        self.assertEqual(oaif_bindings(holder), ["dialect_independence_control.legacy"],
                         "the binding scan cannot see a 3.0 symbol a module does bind, so the empty "
                         "result above would prove nothing")


if __name__ == "__main__":
    unittest.main(verbosity=2)
