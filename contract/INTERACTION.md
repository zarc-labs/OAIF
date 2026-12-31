# Engineering interactions

Normative declarations and finite observation histories for engineering queries, analysis tasks, events and sample streams. These are engineering information contracts, not runtime control interfaces.

Validate interaction.schema.json under JSON Schema 2020-12, then evaluate the following rules in order against a fully admitted semantic library. When integrated, the library is the actual embedded semanticLibrary member. Query and outcome IDs are case-sensitive within their respective scopes.

| Rule | Requirement and refusal |
|---|---|
| IQ-R01 | Library ID and version shall match the admitted library exactly (IQ_LIBRARY). |
| IQ-R02 | Query IDs shall be unique within the document (IQ_QUERY_ID). Each requestType shall designate a declared named library type (IQ_TYPE). Primitive-only and external types are outside this module. |
| IQ-R03 | Within a query, outcome IDs shall be unique (IQ_OUTCOME_ID); exactly one each of success, unavailable and declined shall be declared (IQ_OUTCOME_KIND). |
| IQ-R04 | Success shall carry a payloadType; unavailable and declined shall not carry one (IQ_PAYLOAD). Any payloadType shall designate a declared named library type (IQ_TYPE). |
| IQ-R05 | Structural violations refuse as SCHEMA before semantic evaluation. ADMIT means both passes succeeded. |

An individual logical query has at most one terminal outcome. Success means a value of the specified type is returned; unavailable means no value can be supplied; declined means the query is not applicable. Neither non-success outcome implies a default or fabricated value. The declaration specifies the allowed outcome vocabulary, not a delivered event. It does not specify transport, correlation encoding, retries, timeout or implementation behavior. The following rules define additional engineering interaction patterns and their portable recorded histories. No liveness or delivery guarantee follows from admission.

interaction.cases.json applies set replacements followed by remove operations using JSON Pointer on a fresh interaction.example.json; array removal deletes one item and shifts later indices. The reference library is semantic-library.example.json. Cases measure declaration admission, not executions of query histories.

## Engineering task, event and stream patterns

A declaration may select any nonempty combination of queries, tasks, events and streams. Optional history collections contain observed or synthetic records, not execution instructions. Task steps are ordered by array position. Event samples are individual observations with no implicit ordering. Streams describe logical sample sequence, not transport delivery.

| Rule | Requirement and refusal |
|---|---|
| IQ-R06 | Across pattern categories all identifiers shall be distinct (IQ_PATTERN_ID). All payload types shall designate named types in the exact admitted library (IQ_TYPE). History identifiers are unique across their collections (IQ_HISTORY_ID), and each history refers to a declaration of its own kind (IQ_HISTORY_REFERENCE). |
| IQ-R07 | A task starts with requested. The next step, if present, is accepted or declined. Accepted may be followed by zero or more progress steps, then succeeded, failed or cancelled. A terminal step is final (IQ_TERMINAL); other transitions refuse (IQ_TRANSITION). Cancellation requires a cancellable declaration (IQ_CANCELLATION). Complete is true exactly when a terminal step is observed (IQ_COMPLETE). |
| IQ-R08 | Requested, progress, succeeded and failed require the corresponding declared typed payload; accepted, declined and cancelled prohibit a payload (IQ_PAYLOAD). Validate payloads using VALUE-DOCUMENT.md with the named library type. Event and stream payloads likewise follow the declared named type. No clock context is implied by a history; timestamp-bearing values requiring a clock context refuse without one. |
| IQ-R09 | A stream with contiguous sequence policy shall begin at zero and increment by one; a gaps-allowed stream has strictly increasing nonnegative sequence numbers. No wrap or duplicate is admitted (IQ_SEQUENCE). Complete records an asserted end of a recorded stream, not proof of completeness or delivery. |

A successful admission shows that the finite recorded history conforms to its declaration. It does not show that an application can execute a task, that events were delivered, or that a physical system is safe. A complete stream can be empty, representing no recorded items before its declared end.
