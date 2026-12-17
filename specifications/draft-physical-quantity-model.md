# Physical quantities and unit conversion — review increment 1

> **Specification:** OAIF-STD-016 · **Version:** 1.0.0 · **Status:** DRAFT — review only · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Status: REVIEW ONLY. This is a separate, unregistered engineering model,
not a new normative OAIF contract, wire encoding, product ABI or claim
of conformance to any external standard. Refs #57, #58, #59.
Source base 850356c156905d2126c035e68649ca52864d4c2b.
The common vocabulary, numeric-scaling profile and existing measurement
profiles retain their own units, ranges, and outcome semantics.

## Quantity and unit identity

The model in idl/draft-physical-quantity-model-v1.json declares a seven
component integer dimension vector ordered length, mass, time, electric
current, temperature, amount of substance, luminous intensity. Each
quantity has its own identity and a reference unit. Dimension equality
alone is insufficient: energy and torque share dimensions but cannot be
converted; absolute temperature and temperature difference likewise.
The evaluator requires equal declared quantity identity. It trusts the
review catalogue's declared quantity assignments; it does not infer
dimensions, derive new units, or establish that arbitrary catalogue
entries represent physically correct definitions. Unit IDs are local
ASCII review tokens (not a general unit symbol grammar).

Each unit defines a positive reduced rational scale a and rational offset
b with q_ref = a*q + b. Reference units have scale one and offset zero.
Offsets are permitted only for the absolute-temperature review kind.
Absolute temperature has a reference-domain minimum of zero kelvin;
temperature differences permit signed values and no offsets.
Exact conversion from unit A to unit B is (a_A*q + b_A - b_B)/a_B.
The evaluator uses BigInt rational arithmetic and reduces each operation.
Catalogue bounds are 64 quantity kinds, 256 units, dimension exponents
between -16 and 16 and canonical decimal integer strings of at most
80 characters including any sign. There are 19 declared kinds and
46 units in the supplied example catalogue. All model references
resolve; compiled definitions are isolated from later catalogue mutations.

## Inputs, rounding and outcomes

A request explicitly declares source and target unit IDs, availability
and output type. Available input requires a reduced rational with a
positive denominator. Unavailable input forbids a value. A rational
output preserves exact value, reduced form and the same lexical bound;
oversize results refuse. Integer output requires signed decimal min/max
and a rounding selection: exact (refuse nonintegral results), or nearest
with ties away from zero. Rounding happens only once after exact
conversion, followed by bounds checking. Never saturate or wrap.
A negative rounded zero is returned as 0. Decimal strings are a local
fixture representation, not a standardized wire format.

| Outcome | Meaning |
| --- | --- |
| OK | Exact rational or explicitly rounded bounded integer value |
| INVALID | Malformed request, value, output or contradictory availability |
| UNKNOWN_UNIT | Source or target unit not present |
| INCOMPATIBLE | Different quantity identities |
| UNAVAILABLE | Valid compatible request with no observation value |
| DOMAIN | Available reference value violates the quantity's minimum |
| INEXACT | Exact integer output requested for a nonintegral result |
| OVERFLOW | Result exceeds the output bounds or rational lexical capacity |

Only OK returns a value. Validation precedes unit lookup and compatibility;
unavailability is returned only after compatible units are established.
The evaluator is stateless and cannot mutate a destination. These outcomes
are local to this review model, not a common OAIF error vocabulary.

The declared catalogue covers length, mass, time, current, absolute and
differential temperature, amount, luminous intensity, speed, acceleration,
force, energy, torque, power, pressure, voltage, resistance, frequency
and ratios. Logarithmic units, contextual conversions, irrational scales,
angular quantities, floating-point semantics, uncertainty propagation,
reference-frame transformations, external unit registries, independently
qualified implementations, product mappings and rights review remain
outside this increment.

## Verification

Run node conformance/check-physical-quantities.mjs or the existing
standalone Python unittest discovery (Node required). The fixture includes
59 expected-outcome cases, 14 invalid model cases, 280 exact round-trip
checks and one catalogue-mutation isolation check. Round trips verify
internal arithmetic consistency, not independently established physical
truth. The additional pair matrix checks absence and quantity identity for
all ordered unit pairs (2,116 absence cases and 1,976 incompatible available
cases). The composition matrix checks 1,533 direct-versus-intermediate
conversions, including zero and signed values where admitted. Existing registry-driven reports deliberately exclude this
unregistered increment; normal standalone discovery executes the test.
No existing draft revision, production qualification or authority is
changed.
