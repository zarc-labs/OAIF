# Structured portable type model — review increment 2

> **Specification:** OAIF-STD-020 · **Version:** 1.0.0 · **Status:** DRAFT — review increment 2 · **Contract:** unregistered · See [`README.md`](README.md) for the specification registry.

Review only. This extends the compiler from the version-1 portable type
review (PR #86). Its source base is 081f07146867282c358dfc44e8e7e005ed904715.
The original format, model, fixture and admission interface are retained.
The version-2 model is not a registered OAIF contract, wire standard,
production ABI or permission to change product pins. Refs #57, #58.

## Additional value types

The separate IDL draft-portable-type-model-v2.json declares the new kinds:
ASCII printable text (0x20–0x7e), bytes represented by even-length lowercase
hexadecimal strings, explicit nullable values, fixed arrays, bounded maps
and named bitfields. Length limits are declared per type, with maxima
4096 text characters/bytes, 64 array items/map entries, 64 bits and 32
bitfield fields. Maps are closed over ASCII identifier keys under the
declared length limit, not arbitrary JSON objects. Array nesting is
expressed by references to fixed array types; jagged arrays refuse.
Nullable values admit null or an admitted value of the referenced type.
Omission of a record member remains governed separately by required.
Bitfields are canonical unsigned decimal strings. Named fields MUST NOT
overlap and MUST lie within the bit width; every unallocated bit is zero.
Named bits are numerical offsets, not native layout or byte ordering.
Reference resolution, acyclic graph, depth and aggregate node limits
remain inherited from the original compiler.

## Canonical review representation

The version-2 compiler exposes encode/decode for admitted values.
Canonical representation is restricted ASCII JSON with lexicographically
sorted ASCII object keys, original array order, JSON string escaping,
lowercase Boolean/null literals and no insignificant whitespace.
Exact integer and rational strings keep the original model's semantics.
No JSON number tokens are needed for admitted values. The maximum
representation length is 65536 ASCII bytes. Decode parses and requires
the entire original string to equal a fresh canonical encoding of the
admitted value; alternate escapes, duplicate member names, unexpected
members, noncanonical whitespace and malformed data refuse. A semantic
value MAY be admitted but exceed the separate representation limit.
This representation is distinct from the existing observation-envelope
JSON profile. The evaluator assumes ordinary JSON-like host values,
not hostile host objects.

## Structural schema evolution

assessCompatibility(writer, writerId, reader, readerId) validates both
models and proves only a conservative structural subset for the same
model-format and matching type IDs throughout the referenced graph.
Bounds MUST widen in the reader, writer enum/union members MUST be
recognized, fixed array lengths and bitfield layouts MUST match, every
writer field MUST exist in the closed reader, and every required reader
field MUST be required in the writer. New reader optional fields are
allowed; new unknown writer fields are not. NOT_PROVEN is not a proof of
incompatibility. No semantic identity, release compatibility, field
meaning, unit equivalence, representation negotiation or authentication
is inferred. A separate representation-capacity check remains necessary.

## Verification and boundaries

Run node conformance/check-structured-types.mjs and the original
check-portable-types.mjs. Standalone unittest discovery includes both.
The new campaign exercises 38 value cases, 5 canonical
round trips, 9 refused encodings, 12 invalid models,
19 structural compatibility cases and four additional
budget/isolation checks. The original version-1 campaign remains
unchanged. No current draft registry entry or product contract is
modified. General Unicode, binary wire formats, float and physical
quantity semantic integration (PRs #87–88), independent implementations,
rights and normative admission remain outstanding.
