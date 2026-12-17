# Portable semantic type model — review increment 1

> **Specification:** OAIF-STD-017 · **Version:** 1.0.0 · **Status:** DRAFT — review only · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Status: REVIEW ONLY. This is a separate, unregistered engineering model,
not a new admitted OAIF contract, wire format, language ABI or replacement
for the existing common vocabulary, envelope IDL or thirteen draft profiles.
Refs #57 and #58; source base 850356c156905d2126c035e68649ca52864d4c2b.

The machine-readable model is `idl/draft-portable-type-model-v1.json`.
It demonstrates eight kinds: boolean, bounded integer, bounded reduced
rational, ASCII identifier, enum, closed record, bounded ordered sequence,
and tagged union with or without a value. Type names are local identifiers.
References MUST resolve; recursion and type depth above sixteen are refused.
Review limits are 32 types, 32 fields or variants, 64 sequence items and
4096 visited value nodes per admission. These are example evaluator limits,
not universal OAIF implementation limits.

The fixture representation explicitly uses canonical decimal strings
for mathematical integers (including rational components), allowing exact
values beyond JavaScript's safe integer range. They are NOT strings in the
underlying semantic integer domain, and this convention is not a new
wire encoding or a change to any current contract's parsed-number rules.
No leading zero, negative zero, exponent, fraction or whitespace is
admitted in an integer string; each string is at most 80 characters.
Rationals have a positive denominator, reduced numerator/denominator and
individually bounded magnitudes. Zero is represented only as 0/1.
Boolean values never coerce to integers.

Records reject unknown fields and distinguish omitted optional members
from null. Sequences preserve order and refuse excess items. A tagged union
selects exactly one declared alternative; a valueless alternative forbids
a value. No default, conversion, authority or side effect is inferred.
The validator works on parsed, ordinary JSON-like values, not JSON bytes;
duplicate JSON member names, canonical wire serialization, authentication
and hostile host-language objects are outside this review demonstration.

Run `node conformance/check-portable-types.mjs`, or the existing Python
unittest discovery (Node must be available). Positive, negative, boundary,
invalid model and mutation isolation cases are included. The existing
registry-driven report deliberately excludes this unregistered increment;
the normal standalone unittest suite executes its dedicated check.
Only the example type catalogue and JS evaluator are covered. Independent
implementations, physical dimension/unit semantics, general floats,
text/bytes, maps, error mappings, product adapters, rights review and
normative admission remain outstanding.
