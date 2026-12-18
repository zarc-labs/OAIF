import json, collections, glob

EVALS = collections.OrderedDict([
    ("python", "python -m conformance.numeric_semantics_vectors"),
    ("node", "node conformance/check-numeric-semantics-vectors.mjs"),
    ("c", "tests/native/numeric_semantics_vectors.c (gcc -std=c11)"),
    ("cpp", "tests/native/numeric_semantics_vectors.cpp (g++ -std=c++11)"),
])
NOTE = ("The four keys under each vector's expected object carry ONE "
        "specification-derived expectation replicated per evaluator language. "
        "They are not four independent oracle results: the Python, Node ESM, C11 "
        "and C++11 evaluators were authored in one campaign, so their agreement is "
        "a cross-language consistency check, not independent verification. See "
        "oracle_provenance.per_case for how each expectation was produced.")
CLAUSE = ["specifications/draft-numeric-semantics.md#mathematical-contract"]
REFERENCE_INT = ("No external numeric authority is invoked: every expectation is "
                 "exact integer arithmetic over the signed 32-bit two-complement "
                 "interval named by the clause")
REFERENCE_F64 = ("IEEE 754-2019 for the binary64 format and for correctly rounded "
                 "binary64 arithmetic, including the roundTiesToEven default that "
                 "interprets the hexadecimal-float inputs")
REFERENCE_KM = ("International Yard and Pound Agreement (1959): the international "
                "mile is exactly 1609.344 m, hence exactly 1.609344 km; IEEE "
                "754-2019 for the binary64 format and correctly rounded division")

INT_METHOD = ("derived from the clause by exact rational arithmetic (floor quotient "
              "and remainder with the named tie rule); re-derived independently in "
              "the 2026-12-18 remediation campaign and it matched the committed value")
F64_METHOD = ("decimal integer string compared with 2**53 per the clause; the value is "
              "the IEEE 754-2019 binary64 encoding of the integer; re-derived in the "
              "2026-12-18 remediation campaign")
CEF_METHOD = ("the three correctly rounded binary64 steps named by the clause, in order "
              "(x*9, then /5, then +32); re-derived with exact rational arithmetic in "
              "the 2026-12-18 remediation campaign and it matched the committed value")
KTM_METHOD = ("exact rational quotient x / binary64(1.609344) rounded to nearest-even; "
              "RECOMPUTED in the 2026-12-18 remediation campaign, which CHANGED this "
              "expectation because the committed value multiplied by 1.609344 instead "
              "of dividing (1 km is 0.621371 mi, not 1.609344 mi)")
ANCHOR_METHOD = {
    "d03-anchor-one-mile-in-km": ("hand computed: the international mile is exactly "
                                  "1.609344 km, so converting that many kilometres must "
                                  "return exactly 1 mile, and IEEE 754 division of a "
                                  "finite non-zero operand by itself is exactly 1.0"),
    "d03-anchor-hundred-km": ("hand computed: 100 km / 1.609344 km per mile = "
                              "62.1371192237334 mi, correctly rounded to binary64 as an "
                              "exact rational quotient"),
    "d03-anchor-negative-km": ("hand computed: IEEE 754 division sign symmetry means "
                               "-1 km converts to the negation of the 1 km result, so "
                               "the expectation is the 1 km bits with the sign bit set"),
}


def provenance(vectors):
    ops = {v["op"] for v in vectors}
    if "km_to_miles" in ops:
        reference = REFERENCE_KM
    elif ops & {"f64_exact", "celsius_to_fahrenheit"}:
        reference = REFERENCE_F64
    else:
        reference = REFERENCE_INT
    per = collections.OrderedDict()
    for v in vectors:
        vid, op = v["id"], v["op"]
        if vid in ANCHOR_METHOD:
            per[vid] = collections.OrderedDict([("derivation", "HAND_COMPUTED"),
                                                ("method", ANCHOR_METHOD[vid])])
        elif op == "km_to_miles":
            per[vid] = collections.OrderedDict([("derivation", "AUTHORITATIVE_REFERENCE"),
                                                ("method", KTM_METHOD)])
        elif op == "celsius_to_fahrenheit":
            per[vid] = collections.OrderedDict([("derivation", "SPECIFICATION_CLAUSE"),
                                                ("method", CEF_METHOD)])
        elif op == "f64_exact":
            per[vid] = collections.OrderedDict([("derivation", "SPECIFICATION_CLAUSE"),
                                                ("method", F64_METHOD)])
        else:
            per[vid] = collections.OrderedDict([("derivation", "SPECIFICATION_CLAUSE"),
                                                ("method", INT_METHOD)])
    out = collections.OrderedDict()
    out["schema"] = "oaif.vector-provenance/1"
    out["derivation"] = "SPECIFICATION_CLAUSE"
    out["clause"] = CLAUSE
    out["reference"] = reference
    out["author"] = "DELEGATED_AGENT"
    out["date"] = "2026-12-18"
    out["independent_signoff"] = "NOT_RECORDED"
    out["per_case"] = per
    return out


NEW_KM = {
    "d03-unit-km-zero": "0000000000000000",
    "d03-unit-km-one": "3fe3e245d6aabf84",
    "d03-unit-km-marathon": "403a38007d193a36",
    "d03-unit-km-tenth": "3fafd06fbdddff3a",
    "d03-unit-km-thousand": "40836af833a2bf07",
    "d03-unit-km-half": "3fd3e245d6aabf84",
    "d03-unit-km-large": "40f2ba87dfee6874",
    "d03-precision-km-one-ulp": "3fe3e245d6aabf85",
    "d03-precision-km-near-2048": "4093e245d6aabf83",
}
ANCHORS = [
    ("d03-anchor-one-mile-in-km", "0x1.9bfdf7e8038a0p+0", "3ff0000000000000"),
    ("d03-anchor-hundred-km", "0x1.9000000000000p+6", "404f118d1f6acb3e"),
    ("d03-anchor-negative-km", "-0x1.0000000000000p+0", "bfe3e245d6aabf84"),
]


def repoint(data):
    data["protocol"]["evaluators"] = collections.OrderedDict(EVALS)


def rebase(path, mutate):
    data = json.loads(open(path, encoding="utf-8").read(),
                      object_pairs_hook=collections.OrderedDict)
    mutate(data)
    data["note"] = NOTE
    data["oracle_provenance"] = provenance(data["vectors"])
    open(path, "w", encoding="utf-8", newline="\n").write(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def unit(data):
    repoint(data)
    data["description"] = ("Binary64 quantity conversion: Celsius to Fahrenheit "
                           "(x * 9.0 / 5.0 + 32.0) and kilometres to miles "
                           "(x / 1.609344, because the international mile is exactly "
                           "1.609344 km), inputs given as exact hexadecimal float "
                           "strings so every language parses identical values.")
    for v in data["vectors"]:
        bits = NEW_KM.get(v["id"])
        if bits is not None:
            for lang in v["expected"]:
                v["expected"][lang]["value"] = bits
    for vid, arg, bits in ANCHORS:
        entry = collections.OrderedDict([("id", vid), ("op", "km_to_miles"),
                                         ("args", [arg])])
        entry["expected"] = collections.OrderedDict(
            (lang, collections.OrderedDict([("status", "OK"), ("value", bits)]))
            for lang in ("python", "node", "c", "cpp"))
        data["vectors"].append(entry)


def km(data):
    repoint(data)
    for v in data["vectors"]:
        bits = NEW_KM.get(v["id"])
        if bits is not None:
            for lang in v["expected"]:
                v["expected"][lang]["value"] = bits


rebase("test-vectors/d03-unit-conversion-v1.json", unit)
rebase("test-vectors/d03-precision-boundary-v1.json", km)
for name in ("d03-integer-edge-v1.json", "d03-rounding-modes-v1.json",
             "d03-saturation-v1.json"):
    rebase("test-vectors/" + name, repoint)
for path in sorted(glob.glob("test-vectors/d03-*.json")):
    doc = json.load(open(path, encoding="utf-8"))
    prov = doc.get("oracle_provenance")
    print(path, len(doc["vectors"]), (prov or {}).get("reference", "NONE")[:46])
