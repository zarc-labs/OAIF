# Representation classifications

Normative abstract representation classifications. This module classifies a small, abstract representation vocabulary, not a mapping to a named vendor protocol, transport, or external standard. Validate representations.schema.json and the admitted semantic library first.

| Rule | Requirement and refusal |
|---|---|
| BM-R01 | The exact admitted library ID and version shall match (BM_LIBRARY). |
| BM-R02 | Mapping IDs and (type, representation) pairs shall each be unique (BM_ID, BM_PAIR respectively). |
| BM-R03 | Every type shall designate a declared named library type (BM_TYPE). |
| BM-R04 | Classify each pair by the matrix below (BM_CLASSIFICATION). |
| BM-R05 | Reason shall be exact-value-domain for exact, kind-mismatch for unsupported (BM_REASON). Schema violations refuse before semantic rules. |

| Named type kind | decimal-integer-text | utf8-text | octets |
|---|---|---|---|
| enum, flags | exact | unsupported | unsupported |
| boundedText | unsupported | exact | unsupported |
| boundedBytes | unsupported | unsupported | exact |
| all other kinds | unsupported | unsupported | unsupported |

Exact denotes preservation of the admitted source value domain under the abstract representation, not a wire interoperability or performance guarantee. Decimal-integer-text uses canonical base-ten unsigned integers (zero or a nonzero digit followed by digits; no leading zeros, signs or whitespace). Preserve all declared symbol and flag semantics and width limits; arbitrary target text is not necessarily an admissible source. UTF-8 text preserves the exact Unicode scalar sequence, without normalization and subject to the source byte bound. Octets preserve the exact ordered bytes and source length bound. No implicit conversion, rounding, coercion or compression is specified. Unsupported is a valid explicit classification of a pair, not permission to convert it. A falsely exact declaration refuses. No completeness claim is made for absent pairs.

representations.cases.json applies JSON Pointer set replacements on a fresh representations.example.json against semantic-library.example.json. These are declaration-classification cases; value round-trip and named technology approval require separate evidence.
