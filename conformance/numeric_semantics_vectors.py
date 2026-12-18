# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: © 2024-2026 ZARC Labs
"""numeric-semantics numerical and quantity semantics reference evaluator (review only).

Implements the draft.oaif.d03-numeric-semantics/1 vector protocol shared by
the Python, Node ESM, C and C++ evaluators so one normative vector set can be
executed in every supported language. Review only: no normative admission and
no IEEE-754 conformance claim beyond what the executed vectors prove. The four
evaluators were authored in one campaign and each vector file records ONE
specification-derived expectation replicated under four keys, so cross-language
agreement is a consistency check, not independent oracle verification.

Operations (all integer arguments must be in range, else INVALID):

- fixed_scale(value, numerator, denominator, mode): exact rational
  (value * numerator) / denominator rounded to an integer with mode
  half_away | half_even | floor | ceil; OVERFLOW when the rounded result
  leaves the signed 32-bit range.
- q16_mul(value, numerator): fixed-point Q16 scaling, i.e. fixed_scale with
  denominator 65536 and mode half_away (matches conformance/numeric.py).
- sat_add(a, b) / sat_mul(a, b): saturating 32-bit addition/multiplication;
  SATURATED with the clamped bound when the exact result leaves the range.
- f64_exact(n): OK with the big-endian binary64 bits of (double)n when the
  integer n (given as an exact decimal integer string) is representable
  (|n| <= 2^53), else NOT_EXACT.
- celsius_to_fahrenheit(x): binary64 x * 9.0 / 5.0 + 32.0 (x parsed from a
  hexadecimal float string).
- km_to_miles(x): binary64 x / 1.609344. The international mile is defined as
  exactly 1.609344 km, so kilometres to miles DIVIDES by that factor.

Usage:
    python -m conformance.numeric_semantics_vectors [vector-file ...]

With no argument the current revision of every family in CURRENT_VECTOR_FILES is
evaluated. That list is an explicit selection, not a glob: a family that has
published a semantic -v2 revision executes ONLY the -v2 file, because the -v1
file is frozen byte-identical as immutable history (docs/codename-rename-map.md
section 8 step 1) and running both would evaluate one operation twice under two
different expectations. Each vector
prints one line "<id> <STATUS> <value>" where <value> is a decimal integer
(integer operations), 16 lowercase hex digits of the big-endian IEEE 754
binary64 bits (binary64 operations), or "null". Lines starting with "#" are
comments. Exit status is 0 only when every vector agrees with its expected
"python" outcome recorded in the vector file.
"""
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INT32_MIN = -(2**31)
INT32_MAX = 2**31 - 1
INT64_MIN = -(2**63)
INT64_MAX = 2**63 - 1
BINARY64_EXACT_LIMIT = 2**53
ROUNDING_MODES = ("half_away", "half_even", "floor", "ceil")
BINARY64_OPS = frozenset({"f64_exact", "celsius_to_fahrenheit", "km_to_miles"})
# kilometres -> miles divisor: the international mile is EXACTLY 1.609344 km.
MILES_IN_KILOMETRES = 1.609344

# The executed numeric-semantics vector set: exactly ONE revision per family, in
# the sorted order the evaluators have always printed. Families that published a
# semantic -v2 revision execute only the -v2 file; their -v1 file stays in the
# tree as byte-frozen history and is never executed. All six families now carry a
# -v2 revision, so no frozen -v1 file is evaluated any more; each -v2 records the
# oracle_provenance its -v1 file lacks and names the live evaluator paths.
# tests/test_numeric_vector_revision_freeze.py machine-checks this chain, the
# -v1 digests, and the agreement of this tuple with the Node and Python
# selectors in conformance/check-numeric-semantics-vectors.mjs and
# tests/test_numeric_semantics_vectors.py.
CURRENT_VECTOR_FILES = (
    "test-vectors/d03-fixed-point-v2.json",
    "test-vectors/d03-integer-edge-v2.json",
    "test-vectors/d03-precision-boundary-v2.json",
    "test-vectors/d03-rounding-modes-v2.json",
    "test-vectors/d03-saturation-v2.json",
    "test-vectors/d03-unit-conversion-v2.json",
)


def _is_int32(x):
    return type(x) is int and INT32_MIN <= x <= INT32_MAX


def _round(p, d, mode):
    """Round the exact rational p/d (d > 0) to an integer using mode."""
    q, r = divmod(p, d)  # floor semantics: 0 <= r < d
    if mode == "floor":
        return q
    if mode == "ceil":
        return q if r == 0 else q + 1
    twice = 2 * r
    if mode == "half_even":
        if twice < d:
            return q
        if twice > d:
            return q + 1
        return q if q % 2 == 0 else q + 1
    # half_away: ties move away from zero
    if twice < d:
        return q
    if twice > d:
        return q + 1
    return q + 1 if p >= 0 else q


def fixed_scale(value, numerator, denominator, mode):
    if (not _is_int32(value) or not _is_int32(numerator)
            or not _is_int32(denominator) or denominator <= 0
            or mode not in ROUNDING_MODES):
        return "INVALID", None
    result = _round(value * numerator, denominator, mode)
    if not INT32_MIN <= result <= INT32_MAX:
        return "OVERFLOW", None
    return "OK", result


def q16_mul(value, numerator):
    return fixed_scale(value, numerator, 65536, "half_away")


def _saturate(total):
    if total < INT32_MIN:
        return "SATURATED", INT32_MIN
    if total > INT32_MAX:
        return "SATURATED", INT32_MAX
    return "OK", total


def sat_add(a, b):
    if not _is_int32(a) or not _is_int32(b):
        return "INVALID", None
    return _saturate(a + b)


def sat_mul(a, b):
    if not _is_int32(a) or not _is_int32(b):
        return "INVALID", None
    return _saturate(a * b)


def _bits(x):
    return struct.pack(">d", x).hex()


def f64_exact(n):
    if type(n) is not int or not INT64_MIN <= n <= INT64_MAX:
        return "INVALID", None
    if -BINARY64_EXACT_LIMIT <= n <= BINARY64_EXACT_LIMIT:
        return "OK", _bits(float(n))
    return "NOT_EXACT", None


def celsius_to_fahrenheit(x):
    return "OK", _bits(x * 9.0 / 5.0 + 32.0)


def km_to_miles(x):
    """Convert a distance in kilometres to international miles.

    The international mile is defined as exactly 1.609344 km, so km -> miles
    divides by that factor. (Multiplying by it converts miles to kilometres.)
    """
    return "OK", _bits(x / MILES_IN_KILOMETRES)


OPERATIONS = {
    "fixed_scale": fixed_scale,
    "q16_mul": q16_mul,
    "sat_add": sat_add,
    "sat_mul": sat_mul,
    "f64_exact": f64_exact,
    "celsius_to_fahrenheit": celsius_to_fahrenheit,
    "km_to_miles": km_to_miles,
}


def evaluate(vector):
    operation = vector["op"]
    if operation not in OPERATIONS:
        raise ValueError("unknown operation: " + operation)
    args = list(vector["args"])
    if operation == "f64_exact":
        # decimal integer strings keep exact values beyond the 2^53 double hinge
        args = [int(arg) for arg in args]
    elif operation in ("celsius_to_fahrenheit", "km_to_miles"):
        args = [float.fromhex(arg) for arg in args]
    return OPERATIONS[operation](*args)


def outcome_line(vector, status, value):
    if value is None:
        rendered = "null"
    elif vector["op"] in BINARY64_OPS:
        rendered = value
    else:
        rendered = str(value)
    return "{} {} {}".format(vector["id"], status, rendered)


def authoritative(vector):
    """The single expectation a vector records, replicated per evaluator key.

    Every d03 vector stores the same specification-derived outcome under the
    four keys "python", "node", "c" and "cpp"; the keys exist so each evaluator
    can be checked against the committed value, not because four independent
    oracles produced it. A vector whose keys disagree is a vector-set defect, so
    the disagreement is reported as a mismatch rather than silently resolved.

    No key is privileged as the reference: the fold starts from the first key in
    sorted order and requires every other key to equal it, so the oracle stays the
    committed value rather than any language's view of it (finding OAIF-C03).
    """
    expected = vector["expected"]
    keys = sorted(expected)
    if not keys:
        return None
    reference = expected[keys[0]]
    for other in keys[1:]:
        if expected[other] != reference:
            return None
    return reference


def run(paths):
    mismatches = []
    count = 0
    for path in paths:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("status") != "REVIEW_ONLY":
            raise ValueError(path + ": fixture must be REVIEW_ONLY")
        for vector in data["vectors"]:
            status, value = evaluate(vector)
            line = outcome_line(vector, status, value)
            print(line)
            expected = authoritative(vector)
            if expected is None:
                mismatches.append((vector["id"], "single authoritative expectation",
                                   "per-language keys disagree"))
                count += 1
                continue
            expected_line = outcome_line(vector, expected["status"], expected["value"])
            if line != expected_line:
                mismatches.append((vector["id"], expected_line, line))
            count += 1
    print("# numeric-semantics Python vectors evaluated: {}".format(count))
    if mismatches:
        for vector_id, expected, actual in mismatches:
            print("# MISMATCH python {}: expected {!r} got {!r}".format(
                vector_id, expected, actual))
        return 1
    print("# numeric-semantics Python vectors verified: {}".format(count))
    return 0


def main(argv):
    # Emit bare LF outcome lines on every platform so the Python, Node, C and
    # C++ evaluator outputs are byte-comparable (Windows text-mode stdout would
    # otherwise translate "\n" to "\r\n").
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(newline="")
    if len(argv) > 1:
        paths = argv[1:]
    else:
        # An explicit current-revision selection, never a d03-*.json glob: a glob
        # would execute a frozen -v1 file alongside its -v2 successor.
        paths = sorted(str(ROOT / name) for name in CURRENT_VECTOR_FILES)
    return run(paths)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))