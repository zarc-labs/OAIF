# Candidate query and outcome semantics

Proposed Edition 7 increment; not a runtime or a complete interaction system. The scope is read-only engineering queries such as retrieving a recorded sample, not operational control.

Validate interaction.schema.json under JSON Schema 2020-12, then evaluate the following rules in order against a fully admitted semantic library. When integrated, the library is the actual embedded semanticLibrary member. Query and outcome IDs are case-sensitive within their respective scopes.

| Rule | Requirement and refusal |
|---|---|
| IQ-R01 | Library ID and version shall match the admitted library exactly (IQ_LIBRARY). |
| IQ-R02 | Query IDs shall be unique within the document (IQ_QUERY_ID). Each requestType shall designate a declared named library type (IQ_TYPE). Primitive-only and external types are outside this module. |
| IQ-R03 | Within a query, outcome IDs shall be unique (IQ_OUTCOME_ID); exactly one each of success, unavailable and declined shall be declared (IQ_OUTCOME_KIND). |
| IQ-R04 | Success shall carry a payloadType; unavailable and declined shall not carry one (IQ_PAYLOAD). Any payloadType shall designate a declared named library type (IQ_TYPE). |
| IQ-R05 | Structural violations refuse as SCHEMA before semantic evaluation. ADMIT means both passes succeeded. |

An individual logical query has at most one terminal outcome. Success means a value of the specified type is returned; unavailable means no value can be supplied; declined means the query is not applicable. Neither non-success outcome implies a default or fabricated value. The declaration specifies the allowed outcome vocabulary, not a delivered event. It does not specify transport, correlation encoding, retries, ordering, timeout, cancellation, event streams, mutable operations, or implementation behavior. No liveness or delivery guarantee follows from admission.

interaction.cases.json applies set replacements followed by remove operations using JSON Pointer on a fresh interaction.example.json; array removal deletes one item and shifts later indices. The reference library is semantic-library.example.json. Cases measure declaration admission, not executions of query histories.
