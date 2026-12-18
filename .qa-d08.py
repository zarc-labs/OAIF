# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""One-off: append oracle_provenance to the d08 golden binary32 fixture."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "test-vectors" / "d08-golden-binary32-v1.json"

CLAUSE = "specifications/draft-binary32-profile.md"
PROFILE = "draft.oaif.binary32-conversion/1 revision 1.0.0"
REFERENCE = ("IEEE 754-2008 and IEEE 754-2019 binary32 interchange format "
             "(sign bit 31, exponent bits 30-23, fraction bits 22-0) and the "
             "signed 32-bit two-complement range -2147483648..2147483647. The "
             "halfway-rounded-up rule of " + PROFILE + " is a deliberate "
             "deviation from the IEEE 754 default roundTiesToEven and from its "
             "roundTiesToAway alternative; no IEEE 754 conformance is claimed.")

# Each expectation is derived from the quoted clause of the profile, by hand,
# from the exact integer form of the bit pattern: no evaluator output was
# captured to produce any value below.
PER_CASE = {
    "boundary-zero": (
        "'Signed zero maps to integer zero', and E=0 with F=0 is magnitude "
        "0 x 2^-149 = 0", "0x00000000"),
    "boundary-negative-zero": (
        "'Signed zero maps to integer zero': the sign is dropped by the integer "
        "rule, so 0x80000000 gives 0 and not a signed zero", "0x80000000"),
    "boundary-smallest-subnormal-rounds-to-zero": (
        "E=0 with F=8388607 is the LARGEST subnormal magnitude, 8388607 x "
        "2^-149 (about 1.18e-38), which is far below one half, so rounding the "
        "magnitude to the nearest integer gives 0. The vector id says 'smallest "
        "subnormal'; the bits are the largest subnormal, and the recorded "
        "expectation follows the bits.", "0x007fffff"),
    "boundary-half-rounds-away-from-zero": (
        "E=126 with F=0 gives exactly (2^23) x 2^-24 = 1/2. 'Halfway cases "
        "rounded up' makes the result 1; IEEE 754 roundTiesToEven would make it "
        "0, so this is the deliberate deviation executed. Note the exponent "
        "field is 126, not 150: 2^23 x 2^-24 is one half.", "0x3f000000"),
    "positive-one": ("E=127 with F=0 gives exactly (2^23) x 2^-23 = 1",
                     "0x3f800000"),
    "positive-negative-one-and-a-half": (
        "Sign bit set, E=129 and F=4194304 give the exact magnitude "
        "(2^23 + 2^22) x 2^-21 = 1.5 x 2^2 = 6, so no rounding occurs and the "
        "sign is applied last: -6. The vector id names the significand "
        "multiple (1.5) rather than the value.", "0xc0c00000"),
    "negative-infinity": (
        "'For E=255 return INVALID': 0x7f800000 has E=255 and F=0, i.e. "
        "positive infinity. The vector id says 'negative' but the sign bit is "
        "clear; the refusal does not depend on the sign.", "0x7f800000"),
    "negative-negative-infinity": (
        "'For E=255 return INVALID': 0xff800000 is negative infinity with "
        "E=255, F=0", "0xff800000"),
    "negative-nan": (
        "'For E=255 return INVALID' covers both NaN classes: 0x7f800001 has "
        "E=255 with a nonzero fraction whose quiet bit (bit 22) is clear, i.e. "
        "a signaling NaN. The payload is neither preserved nor reported, "
        "because a refusal returns no value.", "0x7f800001"),
    "negative-bits-above-range": (
        "'Input is an unsigned 32-bit numerical bit pattern', so 2^32 is "
        "outside the input domain and the input itself is invalid", "4294967296"),
    "negative-bits-below-range": (
        "'Input is an unsigned 32-bit numerical bit pattern', so -1 is not "
        "unsigned and the input itself is invalid", "-1"),
    "boundary-max-normal-overflows": (
        "E=254 with F=8388607 is the largest finite binary32 magnitude "
        "(2^24 - 1) x 2^104, about 3.40e38, which exceeds 2147483647 after "
        "rounding, so 'outside signed 32-bit range return OVERFLOW' applies and "
        "no value is returned", "0x7f7fffff"),
    "boundary-65536-inside-range": (
        "E=150 with F=0 gives exactly (2^23) x 2^0 = 8388608, inside the signed "
        "32-bit range. The vector id says 65536; the recorded result 8388608 "
        "follows the bits.", "0x4b000000"),
    "boundary-50176-inside-range": (
        "E=133 with F=7995392 gives exactly (2^23 + 7995392) x 2^-17 = "
        "16384000 / 131072 = 125 with no rounding, inside the range. The vector "
        "id says 50176; the recorded result 125 follows the bits.",
        "0x42fa0000"),
}


def main():
    document = json.loads(TARGET.read_text(encoding="utf-8"))
    if "oracle_provenance" in document:
        raise SystemExit("oracle_provenance already present")
    ids = [vector["id"] for vector in document["vectors"]]
    if set(ids) != set(PER_CASE):
        raise SystemExit("coverage mismatch: " + repr(
            (sorted(set(ids) - set(PER_CASE)), sorted(set(PER_CASE) - set(ids)))))
    document["oracle_provenance"] = {
        "schema": "oaif.vector-provenance/1",
        "derivation": "SPECIFICATION_CLAUSE",
        "clause": [CLAUSE],
        "reference": REFERENCE,
        "author": "DELEGATED_AGENT",
        "date": "2026-12-18",
        "independent_signoff": "NOT_RECORDED",
        "per_case": {
            case_id: {
                "derivation": "SPECIFICATION_CLAUSE",
                "method": "Bit pattern " + pattern + "; hand-derived from " +
                          reason + ". No evaluator output was captured to "
                          "produce this expectation.",
            }
            for case_id, (reason, pattern) in PER_CASE.items()
        },
        "scope_note": "Appended by the 2026-12-18 remediation campaign without "
                      "altering any other key of this fixture, which another "
                      "review leg owns. Four vector ids misdescribe the bits "
                      "they carry (see the per_case methods); the expectations "
                      "follow the bits, not the ids, and renaming them would "
                      "change bytes this campaign may not touch. The evaluator "
                      "named above (conformance/binary32.py) is digest-pinned "
                      "by governance/semantic-review-integration.json, so its "
                      "NaN payload and rounding behaviour cannot be changed in "
                      "this campaign.",
    }
    TARGET.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8", newline="\n")
    print("appended provenance for", len(PER_CASE), "cases")


if __name__ == "__main__":
    main()
