# Draft D03 numeric and quantity semantics: cross-language vector protocol

Status: REVIEW PROPOSAL, not normative or an approved API/ABI.
Provisional identifier: `draft.oaif.d03-numeric-semantics/1`, revision 1.0.0.
Independent semantic and rights review remain pending. This proposal registers
the Programme D track D03 semantics that are already implemented and executed
by four independent evaluators (Python, Node ESM, C11, C++11); no product
implementation is copied or re-licensed and no existing product authority is
changed.

## Mathematical contract

All integer arguments must be within the signed 32-bit interval
[-2147483648, 2147483647]; any out-of-range argument yields INVALID and no
result. The reference evaluator is `conformance/numeric_vectors_d03.py`.

- `fixed_scale(value, numerator, denominator, mode)`: exact rational
  (value * numerator) / denominator rounded to an integer with mode
  `half_away`, `half_even`, `floor` or `ceil`. A rounded result outside the
  signed 32-bit interval yields OVERFLOW and no result. Never saturate or wrap
  inside this operation.
- `q16_mul(value, numerator)`: fixed-point Q16 scaling, i.e. `fixed_scale`
  with denominator 65536 and mode `half_away`.
- `sat_add(a, b)` and `sat_mul(a, b)`: saturating 32-bit addition and
  multiplication. When the exact result leaves the signed 32-bit interval the
  outcome is SATURATED with the clamped bound; arguments outside the interval
  yield INVALID.
- `f64_exact(n)`: OK with the big-endian binary64 bits of (double)n when the
  exact decimal integer string n is representable (|n| <= 2^53), otherwise
  NOT_EXACT with no value. The argument is exact beyond the 2^53 binary64
  hinge; no floating-point parsing of the argument is performed.
- `celsius_to_fahrenheit(x)`: binary64 `x * 9.0 / 5.0 + 32.0` with x parsed
  from a hexadecimal float string (IEEE 754-2008 5.12.13).
- `km_to_miles(x)`: binary64 `x * 1.609344` with x parsed from a hexadecimal
  float string.

The result line format is `<id> <STATUS> <value>`, where value is a decimal
integer or 16 lowercase hex digits of big-endian binary64 bits, or null when
the outcome carries no value. Statuses are OK, OVERFLOW, INVALID, SATURATED
and NOT_EXACT.

## Fixture families

Six review fixtures share this contract identity; the registry entry references
the fixed-point family as its primary vector file:

- `test-vectors/d03-fixed-point-v1.json` (Q16 and rational scaling, ties,
  sub-unit magnitudes)
- `test-vectors/d03-integer-edge-v1.json` (interval edges, refusals)
- `test-vectors/d03-precision-boundary-v1.json` (binary64 exactness hinge)
- `test-vectors/d03-rounding-modes-v1.json` (all four rounding modes)
- `test-vectors/d03-saturation-v1.json` (saturating add/multiply)
- `test-vectors/d03-unit-conversion-v1.json` (binary64 unit conversions)

## Review evidence

The Python evaluator uses arbitrary-precision integer arithmetic. The Node ESM
evaluator (`conformance/check-numeric-vectors-d03.mjs`) verifies all 112 family
vectors. The C and C++ evaluators (`tests/native/d03_numeric_vectors.c/.cpp`)
use bounded integer quotient/remainder arithmetic. Each vector carries expected
outcomes per evaluator, so a language that deviates fails explicitly.

Run `python -m unittest tests.test_d03_numeric_vectors` and
`node conformance/check-numeric-vectors-d03.mjs`. These implementations were
authored within one programme, so agreement is review evidence, not independent
organizational conformance. Physical, hardware or product qualification is out
of scope; no IEEE-754 conformance claim is made beyond the executed vectors.