# Representation classifications

Normative representation classifications and portable value-domain trials. This module defines OAIF representation domains, including a restricted JSON integer domain; it is not a vendor protocol or transport binding. Validate representations.schema.json and the admitted semantic library first. Every `type` in this module is the bare named-type id of that library; the `@` sigil used by value domains is not admitted here.

| Rule | Requirement | Refusal |
|---|---|---|
| BM-R01 | The exact admitted library ID and version shall match. | BM_LIBRARY |
| BM-R02 | Mapping IDs shall be unique, and each (type, representation) pair shall occur at most once. | BM_ID, BM_PAIR |
| BM-R03 | Every type shall designate a declared named library type. | BM_TYPE |
| BM-R04 | Classify each original abstract representation pair by the matrix below and each additional domain pair by BM-R06 or BM-R07. | BM_CLASSIFICATION |
| BM-R05 | Reason shall be exact-value-domain for exact, kind-mismatch for unsupported, restricted-integer-domain for conditional and explicit-prefix-loss for lossy. Schema violations refuse before semantic rules. | BM_REASON |

| Named type kind | decimal-integer-text | utf8-text | octets |
|---|---|---|---|
| enum, flags | exact | unsupported | unsupported |
| boundedText | unsupported | exact | unsupported |
| boundedBytes | unsupported | unsupported | exact |
| all other kinds | unsupported | unsupported | unsupported |

Exact denotes preservation of the admitted source value domain under the abstract representation, not a wire interoperability or performance guarantee. Decimal-integer-text uses canonical base-ten unsigned integers (zero or a nonzero digit followed by digits; no leading zeros, signs or whitespace). Preserve all declared symbol and flag semantics and width limits; arbitrary target text is not necessarily an admissible source. UTF-8 text preserves the exact Unicode scalar sequence, without normalization and subject to the source byte bound. Octets preserve the exact ordered bytes and source length bound. No implicit conversion, rounding, coercion or compression is permitted. Explicit transformations are defined only by the additional domains below. Unsupported is a valid explicit classification of a pair, not permission to convert it. A falsely exact declaration refuses. No completeness claim is made for absent pairs.

representations.cases.json applies JSON Pointer set replacements on a fresh representations.example.json against semantic-library.example.json. These are declaration-classification cases; value round-trip and named technology approval require separate evidence.

## Restricted JSON integer and explicit UTF-8 prefix domains

| Rule | Requirement | Refusal |
|---|---|---|
| BM-R06 | json-integer-53 is supported for enum and flags only. Its target integers range from zero to 9007199254740991 inclusive. For enum, the largest declared symbol is the largest possible admitted value; for flags, it is the sum of unique single-bit symbols. Classification is exact if this maximum is in the target range, otherwise conditional. A valid source outside the target range refuses; no rounding or saturation. Other source kinds are unsupported. | BM_CLASSIFICATION, BM_REASON |
| BM-R07 | utf8-prefix is supported for boundedText only. It requires maxUtf8Bytes and is exact when that limit is at least the source maximum, otherwise lossy. The value is the longest initial sequence of complete Unicode scalar values whose UTF-8 encoding fits the limit. No normalization or partial scalar is permitted. The loss indicator is true exactly when source and represented text differ. No other representation may declare the limit. | BM_CLASSIFICATION, BM_REASON, BM_PARAMETER |
| BM-R08 | A portable trial refers to an existing mapping and trial IDs are unique. Validate the source value against its declared named type under VALUE-DOCUMENT.md with no implicit clock context. The restricted integer domain returns the numeric integer if within its domain, otherwise refuses. The prefix domain returns the defined prefix. The original exact abstract domains preserve the admitted JSON representation of the value. Unsupported mappings refuse. A represented outcome, output value and loss indicator must agree exactly with the specified transformation; refusal contains no output or loss flag. | BM_TRIAL_REFERENCE, BM_TRIAL_ID, BM_TRIAL_OUTCOME, BM_TRIAL_OUTPUT, BM_TRIAL_LOSS, VALUE_ENUM |

A conditional classification is not authorization to convert out-of-domain values. A lossy classification is not permission to discard data without the documented prefix rule and loss indication. Trials are finite portable expectations, not evidence that any particular external tool or protocol implements the mapping. The numeric target range is OAIF's explicit portable domain, not a general claim about all JSON parsers.
