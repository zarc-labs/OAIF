# Draft numeric semantics: rational scaling and Q16.16

Status: REVIEW PROPOSAL, not normative or an approved API/ABI.
Provisional identifier: draft.oaif.numeric-scaling/1, revision 1.0.0.
Independent semantic and rights review remain pending. The existing
native review increment identifies ZARC numeric.h and RT-025; this
proposal was informed by inspection of that header and test declarations
at ZARC e4ffab66eacf9847247d71adc8dc61fd8aaafeb2. No product implementation
is copied or re-licensed, and no existing product authority is changed.

## Mathematical contract

Inputs value, numerator and denominator are mathematical signed 32-bit
integers in [-2147483648, 2147483647]. Booleans are not integers.
An invalid input or denominator <= 0 yields INVALID and no result.
Otherwise compute the exact rational value * numerator / denominator.
Round to the closest integer; when equidistant, choose the integer with
the larger absolute magnitude. Check the rounded result against the
signed 32-bit interval. Outside the interval yields OVERFLOW and no
result. Inside yields OK and exactly that integer. Never saturate or wrap.
A stateful binding must not modify the destination on refusal.

For Q16.16, a signed 32-bit integer denotes its value divided by 65536.
Multiply two such values by applying the scaling rule with denominator
65536 and return the resulting Q16.16 integer. No floating-point context
or host rounding mode is required. Binary32 conversion, native float
representation, wire encoding and ABI are separate, not admitted here.

## Review evidence

The common fixture defines inputs, outcomes and values explicitly.
Python uses arbitrary-precision integer arithmetic. The C11 review
example uses bounded integer quotient/remainder arithmetic, with
destination preservation on refusal. Neither requires product source.
These two implementations were authored together, so agreement is
review evidence, not independent organizational conformance.

Run the existing Python unit tests and
`python -m conformance.check_numeric_native` (requires a C11 compiler).
The latter builds the native example in a temporary directory, runs the
same vectors and checks refusal preserves its sentinel destination.
The C command-line arguments are only a test adapter, not a normative
serialization or API. Register this proposal in the common draft registry
after the registry increment is integrated.
