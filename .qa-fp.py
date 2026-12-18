# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""One-off fixture annotation helper (deleted before commit)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIXTURE = ROOT / "test-vectors" / "draft-floating-point-model-v1.json"

NOTE = (
    "Each vector records ONE specification-derived expectation for the review "
    "model; the Node and Python implementations are checked against it, not "
    "against each other. Both implementations were authored in the same "
    "2026-12-18 remediation campaign, so their agreement is a cross-language "
    "consistency check and not independent oracle verification. See "
    "oracle_provenance.per_case for how each expectation was produced."
)

NEW_VECTORS = [
    {
        "id": "convert-pos-zero-widen",
        "operation": "convert",
        "args": ["binary16", "0000", "binary64", "exact"],
        "expected": {"status": "OK", "bits": "0000000000000000",
                     "inexact": False, "underflow": False},
    },
    {
        "id": "convert-neg-zero-widen",
        "operation": "convert",
        "args": ["binary16", "8000", "binary32", "exact"],
        "expected": {"status": "OK", "bits": "80000000",
                     "inexact": False, "underflow": False},
    },
    {
        "id": "single-snan",
        "operation": "inspect",
        "args": ["binary32", "7f800001"],
        "expected": {"status": "OK", "kind": "signaling-nan", "negative": False,
                     "fraction": "1"},
    },
    {
        "id": "double-snan",
        "operation": "inspect",
        "args": ["binary64", "7ff0000000000001"],
        "expected": {"status": "OK", "kind": "signaling-nan", "negative": False,
                     "fraction": "1"},
    },
    {
        "id": "double-qnan-full-payload",
        "operation": "inspect",
        "args": ["binary64", "7fffffffffffffff"],
        "expected": {"status": "OK", "kind": "quiet-nan", "negative": False,
                     "fraction": "4503599627370495"},
    },
    {
        "id": "convert-snan64-refused",
        "operation": "convert",
        "args": ["binary64", "7ff0000000000001", "binary32", "nearest-even"],
        "expected": {"status": "NONFINITE"},
    },
    {
        "id": "int-negative-tiny-zero",
        "operation": "toInteger",
        "args": ["binary32", "80000001",
                 {"min": "-2147483648", "max": "2147483647",
                  "rounding": "nearest-away"}],
        "expected": {"status": "OK", "value": "0", "inexact": True},
    },
]

METHODS = {
    "inspect": "decoded by hand from the format parameters in the "
               "'Numerical bit patterns' clause: sign bit, encoded exponent "
               "field, fraction field, then the normal/subnormal magnitude "
               "formula of that clause reduced as an exact rational",
    "fromRational": "quantised once into the target lattice by the "
                    "'Finite conversion' clause and encoded by hand from the "
                    "formula in 'Numerical bit patterns'",
    "convert": "decoded in the source format, then re-encoded once in the "
               "target format under the mode named in the vector, by the "
               "'Finite conversion' clause",
    "toInteger": "rounded once in the exact magnitude and then tested against "
                 "the inclusive caller-selected bounds by the bounded integer "
                 "rule of the 'Finite conversion' clause",
}

CLAUSE_BY_RULE = {
    "half-pos-zero": "Zero is 0/1 with explicit sign",
    "half-neg-zero": "Zero is 0/1 with explicit sign",
    "half-subnormal": "subnormal magnitude is F * 2^(1-bias-p)",
    "half-min-normal": "Normal magnitude is (2^p + F) * 2^(E-bias-p)",
    "half-max": "largest finite magnitude of the format",
    "half-inf": "Inspect distinguishes ... infinity",
    "half-neg-inf": "Inspect distinguishes ... infinity, preserving sign",
    "half-qnan": "Inspect distinguishes ... quiet NaN, preserving the full "
                 "fraction field",
    "half-snan": "Inspect distinguishes ... signaling NaN, preserving the full "
                 "fraction field",
    "double-subnormal": "subnormal magnitude is F * 2^(1-bias-p)",
    "double-one": "Normal magnitude is (2^p + F) * 2^(E-bias-p)",
    "double-negative-nan": "preserving sign and full NaN fraction field in "
                           "inspection",
    "double-max": "largest finite magnitude of the format",
    "widen-half": "Rounding occurs once in the target lattice; an exact "
                  "widening is neither inexact nor underflow",
    "widen-single": "Rounding occurs once in the target lattice; an exact "
                    "widening is neither inexact nor underflow",
    "narrow-double": "nearest-even once in the target lattice",
    "single-subnormal": "subnormal magnitude is F * 2^(1-bias-p)",
    "malformed-width": "accepts exactly 4, 8 or 16 lowercase hex characters",
    "malformed-case": "accepts exactly 4, 8 or 16 lowercase hex characters",
    "invalid-format": "unknown formats refuse",
    "number-bits": "representing numerical bits, not memory bytes",
    "rational-zero": "Signed zero is preserved in ... rational encoding",
    "rational-neg-zero": "Signed zero is preserved in ... rational encoding",
    "rational-one": "exact integer encoded once in the target lattice",
    "rational-tenth": "nearest-even once in the target lattice",
    "rational-tenth64": "nearest-even once in the target lattice",
    "half-max-exact": "exact mode over the largest finite magnitude",
    "rational-tenth-exact": "exact (reject nonrepresentable)",
    "half-tie-even": "nearest-even",
    "half-odd-tie-even": "nearest-even",
    "half-tie-away": "nearest-away (deliberate deviation from the IEEE 754 "
                     "default roundTiesToEven)",
    "half-directed-positive": "toward-positive",
    "half-directed-negative": "toward-negative",
    "half-directed-zero": "toward-zero",
    "half-directed-positive-negative": "toward-positive",
    "carry": "Rounding occurs once in the target lattice",
    "half-min-sub-exact": "An exactly representable subnormal is not "
                          "underflow in this profile",
    "half-underflow-even": "Underflow means an inexact result that is zero or "
                           "subnormal after rounding",
    "half-underflow-away": "Underflow means an inexact result that is zero or "
                           "subnormal after rounding",
    "half-underflow-negative": "Underflow ... tininess after rounding, with "
                               "the sign preserved",
    "half-subnormal-to-normal": "Rounding occurs once ... including the "
                                "subnormal range",
    "half-domain-overflow": "a magnitude above the target's largest finite "
                            "value returns OVERFLOW before rounding in every "
                            "mode",
    "double-min-sub-exact": "An exactly representable subnormal is not "
                            "underflow in this profile",
    "double-tiny": "Underflow means an inexact result that is zero or "
                   "subnormal after rounding",
    "double-large-int": "nearest-even once in the target lattice",
    "bad-rational": "unreduced values ... refuse",
    "zero-denom": "zero denominators ... refuse",
    "negative-magnitude": "Negative magnitudes ... refuse",
    "bool-magnitude": "coercions ... refuse",
    "bad-mode": "unknown ... refuse",
    "narrow-inexact": "Exact-mode inexactness refuses without a value",
    "convert-negative-zero": "Signed zero is preserved in format conversion",
    "convert-infinity": "NONFINITE refuses infinity",
    "convert-nan": "NONFINITE refuses ... both NaN classes",
    "convert-overflow": "OVERFLOW before rounding ... no infinity or "
                        "saturation is returned",
    "int-half-even": "nearest-even",
    "int-half-away": "nearest-away",
    "int-negative-half-away": "nearest-away with the sign applied after the "
                              "single rounding step",
    "int-negative-directed": "toward-negative",
    "int-positive-directed": "toward-positive",
    "int-exact-refusal": "Exact-mode inexactness refuses without a value",
    "int-min": "inclusive decimal min",
    "int-overflow": "no wrapping/clamping",
    "int-zero": "integer zero is unsigned in mathematical meaning",
    "int-u64-exact": "exact mode over a representable integer",
    "int-nan": "NONFINITE refuses ... both NaN classes",
    "int-bad-range": "min/max bounds must be ordered",
    # Cases added by the 2026-12-18 remediation campaign.
    "convert-pos-zero-widen": "Signed zero is preserved in format conversion",
    "convert-neg-zero-widen": "Signed zero is preserved in format conversion",
    "single-snan": "Inspect distinguishes ... signaling NaN, preserving the "
                   "full fraction field",
    "double-snan": "Inspect distinguishes ... signaling NaN, preserving the "
                   "full fraction field",
    "double-qnan-full-payload": "preserving sign and full NaN fraction field "
                                "in inspection",
    "convert-snan64-refused": "NONFINITE refuses ... both NaN classes; NaN "
                              "payload conversion is not specified",
    "int-negative-tiny-zero": "integer zero is unsigned in mathematical "
                              "meaning",
}


def main():
    document = json.loads(FIXTURE.read_text(encoding="utf-8"))
    existing = {vector["id"] for vector in document["vectors"]}
    for vector in NEW_VECTORS:
        if vector["id"] in existing:
            raise SystemExit("vector id already present: " + vector["id"])
        document["vectors"].append(vector)
    per_case = {}
    for vector in document["vectors"]:
        case_id = vector["id"]
        rule = CLAUSE_BY_RULE.get(case_id)
        if rule is None:
            raise SystemExit("no clause mapping for " + case_id)
        base = METHODS[vector["operation"]]
        per_case[case_id] = {
            "derivation": "SPECIFICATION_CLAUSE",
            "method": "Clause: " + rule + ". Method: " + base,
        }
    document["note"] = NOTE
    document["oracle_provenance"] = {
        "schema": "oaif.vector-provenance/1",
        "derivation": "SPECIFICATION_CLAUSE",
        "clause": [
            "specifications/draft-floating-point-model.md#numerical-bit-patterns",
            "specifications/draft-floating-point-model.md#finite-conversion",
            "specifications/draft-floating-point-model.md#verification",
        ],
        "reference": "Format parameters and the roundTiesToEven default come "
                     "from IEEE 754-2008 and IEEE 754-2019; the ties-away mode "
                     "and the OVERFLOW-before-rounding policy are deliberate "
                     "deviations declared by this review model and are NOT IEEE "
                     "754 arithmetic behaviour. Subclause numbers are not "
                     "quoted because the normative IEEE text is paywalled and "
                     "was not verifiable in this environment.",
        "author": "DELEGATED_AGENT",
        "date": "2026-12-18",
        "independent_signoff": "NOT_RECORDED",
        "per_case": per_case,
    }
    FIXTURE.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                       encoding="utf-8", newline="\n")
    print("vectors now", len(document["vectors"]), "provenanced", len(per_case))


if __name__ == "__main__":
    main()
