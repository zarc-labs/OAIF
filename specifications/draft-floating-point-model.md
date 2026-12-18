# Floating-point semantic model — review increment 1

> **Specification:** OAIF-STD-009 · **Version:** 1.0.0 · **Status:** DRAFT — review only · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Status: REVIEW ONLY. This is a separate, unregistered engineering model,
not a new normative OAIF contract, wire encoding, language ABI or claim
of full IEEE 754 conformance. Refs #57, #58, #59.
Source base 850356c156905d2126c035e68649ca52864d4c2b.
The existing draft binary32-to-signed-integer contract remains unchanged.
Its fixture is reused as a regression comparison; the new NONFINITE
outcome maps to its INVALID outcome only in that comparison.

## Floating-point edition basis

This model's formats, rounding modes and conversion behavior are described
against **IEEE Std 754-2019**, the current edition. The historical edition
**IEEE Std 754-2008** remains the edition that the D03 numeric-semantics
artifacts were authored against: `specifications/draft-numeric-semantics.md`
and the `test-vectors/d03-*.json` family cite 754-2008 clause 5.12.13 and are
byte-frozen, so those citations cannot be repointed without an owner-recorded
pin refresh. Per-artifact edition provenance, the frozen-surface list and the
successor action are recorded in
[`governance/external-standard-edition-census.json`](../governance/external-standard-edition-census.json)
and the standards linkage in
[`governance/external-standards-register.json`](../governance/external-standards-register.json)
(row `STD-IEEE-754`).

The 2019 clause identifier corresponding to the hexadecimal floating-point
string form is **not** stated here: it has not been located in a licensed copy
of the 2019 edition, and guessing a clause number would propagate into the
successor vector family. This document makes no IEEE 754 conformance claim for
any edition; the existing statement above that no full IEEE 754 conformance is
claimed stands, and the executed vectors remain the only numeric evidence.

## Numerical bit patterns

The machine-readable model specifies binary16 (5 exponent, 10 fraction,
bias 15), binary32 (8, 23, 127) and binary64 (11, 52, 1023), each with
one sign bit. The local adapter accepts exactly 4, 8 or 16 lowercase hex
characters respectively, representing numerical bits, not memory bytes.
Inspect distinguishes zero, subnormal, normal, infinity, quiet NaN and
signaling NaN, preserving sign and full NaN fraction field in inspection.
For finite values, it returns an exact reduced nonnegative magnitude
numerator and positive denominator, separately from the sign. Normal
magnitude is (2^p + F) * 2^(E-bias-p); subnormal magnitude is
F * 2^(1-bias-p), where p is fraction width. Zero is 0/1 with explicit sign.

## Finite conversion

Exact reduced rational inputs have a separate Boolean sign and canonical
decimal numerator and denominator strings (at most 400 characters each).
Negative magnitudes, zero denominators, unreduced values, coercions and
unknown formats refuse. These strings are local fixture representation,
not an approved encoding. BigInt arithmetic avoids host rounding modes.
The selected mode is exact (reject nonrepresentable), nearest-even,
nearest-away, toward-zero, toward-positive or toward-negative. Rounding
occurs once in the target lattice, including the subnormal range.
Signed zero is preserved in format conversion and rational encoding;
integer zero is unsigned in mathematical meaning. For rational to
format and format to format, a magnitude above the target's largest
finite value returns OVERFLOW before rounding in every mode; no infinity
or saturation is returned. This explicit conservative review policy is
not the IEEE 754 arithmetic overflow rule. NONFINITE refuses infinity
and both NaN classes in numerical conversions: NaN propagation, payload
conversion and infinity arithmetic are not specified.
Successful float encoding returns bits plus inexact and underflow
Booleans. Underflow means an inexact result that is zero or subnormal
after rounding (tininess after rounding). An exactly representable
subnormal is not underflow in this profile. Exact-mode inexactness
refuses without a value. Bounded integer conversion rounds once then
checks caller-selected inclusive decimal min/max; no wrapping/clamping.
It returns a decimal integer and inexact Boolean on success.
Refused conversions have no value or bits. Inspection is not conversion.
The evaluator is stateless and has no destination side effects.

## Verification

Run node conformance/check-floating-point.mjs or the existing standalone
Python unittest discovery (Node required). The campaign uses 67
explicit outcome vectors, 5 invalid model cases, all 17
existing binary32 contract vectors, exhaustive binary16 patterns
(63488 finite exact widen/narrow round trips and 2048
nonfinite classification/refusal cases) and 2256 deterministic
finite, in-domain binary64-to-binary32 comparisons with the host DataView
nearest-even representation. Host comparison is an additional review
oracle, not independently qualified cross-language execution.
The model is deliberately unregistered; the registry-driven conformance
report is unchanged, and the normal standalone unittest discovery
executes the new check. Native and Python independent implementations,
arithmetic operations, general NaN payload policies, cross-language
qualification, unit/type catalogue integration, product adapters,
rights and normative admission remain outstanding.
