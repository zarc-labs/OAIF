# Core semantic contract — OAIF 2.0.0 candidate

## 1. Scope and language

The terms MUST, MUST NOT, SHOULD, MAY express proposed obligations in the RFC 2119 / RFC 8174 sense, subject to normative approval. The authoritative candidate structure is `schemas/interface.schema.json`, with semantics in this document and the profiles document; the reference checker is not a substitute for the specification. Any contradiction blocks admission until resolved.

| Field | Meaning |
| --- | --- |
| format | Exactly oaif/2.0.0, identifies schema dialect |
| id | Globally scoped reverse-domain-style identifier, lower-case segments separated by dots; choose namespace you control; underscores allowed after segment start |
| version | Contract version, independent of format version; three nonnegative decimal components, no leading zeros |
| description | Human-readable purpose |
| types | Optional dictionary of bounded named data types |
| members | Nonempty dictionary of observable interactions |
| profiles | Optional unique list of specialized rule sets; core is implicit |
| facets | Optional dictionary of explicit profile-specific constraints |
| extensions | Optional namespaced informational annotations; no normative effect without a separately admitted profile |

Exactly one document per source; no duplicate keys, unknown structural fields or implicit semantic defaults. Empty optional maps are equivalent only when explicitly normalized by the model; a conservative digest comparison does not assume this. IDs are stable; a name or version is not proof of identity without a trusted registry/manifest. Description text is not executable or a permission grant. Contract authoring status and approval are separate evidence, not self-declared by the author.

## 2. File formats and limits

Author in a restricted YAML 1.2-style JSON-compatible subset or RFC 8259 JSON. YAML allows block and flow maps/sequences and quoted/plain strings; keys must be strings. Only lowercase true/false/null and canonical integer tokens are implicitly interpreted; ambiguous plain numeric/date-like values should be quoted. The parser rejects aliases, anchors, explicit tags, directives, duplicate keys and multiple documents. JSON rejects duplicate names and nonstandard constants. UTF-8 only; invalid Unicode surrogate code points refused. Non-integer JSON number tokens and YAML numeric decimal/exponent tokens are refused; exact quantities use strings. Floats are semantic payload types, not structural JSON numbers. Structural integer tokens are restricted to +/- (2^53-1). The reference parser limits encoded source to 1 MiB, nesting to 48 levels and parsed nodes to 50,000; these are authoring tool limits, not vehicle runtime limits.

Normalized JSON output is UTF-8, sorted object keys by code point, compact separators, no extra whitespace, no ASCII escaping except required JSON escaping, with one final LF as a file delimiter. The canonical digest SHA-256 covers the compact UTF-8 JSON without that LF. Array order is preserved; no automatic renaming, unit conversion or whitespace trimming in strings. This is a declared OAIF representation profile, not a claim of RFC 8785 compatibility. Consumers MUST use the declared representation and reject unsupported formats; digests detect content changes but do not authenticate signers.

## 3. Type system

References are a primitive name or a local name in the types dictionary. Type names and member names use ASCII identifier syntax; primitive names are reserved. Type definitions form an acyclic directed graph; dangling or recursive references refuse. The reference tool limits the longest named-type graph path to 64 nodes. Requiredness and nullable values are distinct; absence implies neither default nor null. No conversion by coercion. Payload runtime encoding is binding-specific.

| Primitive | Value space |
| --- | --- |
| bool | true or false only |
| int8/int16/int32/int64 | two's complement mathematical signed integer bounds for the bit width |
| uint8/uint16/uint32/uint64 | 0 to 2^width-1 |
| float16/float32/float64/bfloat16 | specified binary floating-point representation, finite values only by default; exact bit/wire behavior belongs to binding |
| decimal | finite exact decimal mathematical value |
| rational | exact reduced rational |
| unit | single empty value (no data) |

Non-finite floating values, signed-zero distinctions and NaN payload preservation are not assumed and need a future explicit extension/mapping. Raw text and bytes are bounded named types, not implicit unbounded primitives.

| Named kind | Definition and meaning |
| --- | --- |
| scalar | aliases a numeric primitive, optional unit and exact range |
| text | UTF-8 scalar values with max_bytes bound, no normalization assumed |
| bytes | opaque bounded octets |
| record | fields map; each field declares type and required boolean, optional description; unknown fields forbidden |
| enum | symbol-to-unique integer code mapping, undeclared code invalid |
| union | exactly one named variant, with its referenced value; tag representation is binding-specific |
| sequence | ordered list with max_items; empty permitted |
| array | ordered fixed-length list |
| map | bounded number of unique UTF-8 string keys, max_key_bytes, typed values; iteration order not semantic |
| nullable | null or the referenced value, never equivalent to omitted field |
| tensor | bounded rank, element numeric or bool primitive, fixed dimension integer or variable dimension {max: N}; layout declared row_major, column_major or opaque; opaque requires binding-defined layout |

All size constraints are finite; tensor dimensions are positive for fixed axes and 0..max for variable axes; values and work buffers are separately bounded by an execution provider. Rank is at least one; scalars use primitive types. Tensor shape alone does not determine data ownership, alignment or device access. An enumeration code, variant name or named member is never reused with a new meaning in the same version.

A scalar type or numeric property/event/stream may declare `unit` (UCUM code where representable) and `range` (two quoted exact endpoints in that unit, inclusive). Unit identity is explicit; conversions require a mapping and proof of rounding/overflow behavior. The reference validator checks lexical unit presence and exact ranges, not UCUM dimensional equivalence. Endpoint lexical forms: canonical decimal integer/decimal string (no plus, leading zeros, negative zero or redundant trailing fractional zeros) or reduced rational string numerator/positive denominator greater than one. Range endpoints are exact mathematical limits; float representability/rounding at the boundary must be specified by the binding. For integer primitives range endpoints must be integral and within the primitive domain. Numeric alias cycles are forbidden. Exact decimal and rational values are not silently converted to floating point.

## 4. Interaction types and outcomes

Common member fields: kind, optional description. Member identifiers are scoped to the interface and stable in its lifetime. Member definitions are closed and variant-specific.

| Kind | Required fields | Observable behavior |
| --- | --- | --- |
| property | type, access | Read returns a value or error; write is a request to change state, not evidence that the physical effect completed; access read/write/readwrite, effect mandatory when writable |
| operation | input, output, execution, effect, errors | One typed request and terminal typed output or declared error; sync caller awaits terminal outcome, async returns acceptance/handle semantics and later terminal outcome |
| action | input, output, feedback, effect, errors | Long-duration goal, typed progress, terminal success/failure/cancellation; distinct acceptance/rejection and completion |
| event | type | Notification of a fact, no implied request/result, correlation if applicable |
| stream | type | A series of typed samples; delivery facet establishes reliable/best effort, ordering, queue policy and freshness if applicable |

The `effect` field is read_only, logical_write, or physical; it describes contract side effects, not automatic permission. A writable property cannot declare read_only. A physical effect always requires explicit trust, safety and non-best-effort timing facets. All effectful members require explicit trust and integrity. Allowed access does not imply authorization. Error dictionaries map names to payload types; empty dictionary means no domain-specific error, not immunity to infrastructure failures. Common outcome categories: accepted, succeeded, rejected, failed, cancelled, timeout, unavailable, invalid, unauthorized, stale, unsupported, conflict. Their wire code, retries, correlation, cancellation races, deadline handling and result retrieval must be specified by the relevant binding; a successful transport response never implies domain success.

Stream and event ordering is declared by delivery facet; without one no transport QoS promise is made. Synchronous execution does not promise a response time. Async operations and actions require delivery semantics; cancellation is best-effort unless the binding and provider explicitly guarantee stronger behavior, never a guarantee of undo. Backpressure must bound or reject work, not hide loss. For a stateful contract, transitions identify trigger names from members or declared system events; state-machine implementation and guards remain provider obligations. Stateless means no caller-visible session state, not absence of persistent data elsewhere.

## 5. Conformance separation

Structural validation checks the document; semantic validation checks reference resolution, bounded exact ranges, profile-required facets, state transition names, and specified cross-facet conflicts. [Portable review sample value validation](review-values.md) checks declared types and ranges independently of any wire format. Runtime payload validation, behavioral traces, timing, security and binding-specific checks require distinct evidence. A valid contract has no automatic right to access a system. An unsupported profile, unknown required extension, unresolved reference or unpreservable required mapping blocks admission. Informational extensions cannot weaken obligations or become a source of policy truth.
