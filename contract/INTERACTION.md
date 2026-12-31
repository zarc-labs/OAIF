# Engineering interactions

Normative declarations and finite observation histories for engineering queries, analysis tasks, events, sample streams, properties and lifecycle/selection declarations. These are engineering information contracts, not runtime control interfaces.

Validate interaction.schema.json under JSON Schema 2020-12, then evaluate the following rules in order against a fully admitted semantic library. When integrated, the library is the actual embedded semanticLibrary member. Query and outcome IDs are case-sensitive within their respective scopes. Every requestType, payloadType and history type is the bare named-type id of the admitted semantic library; the @ sigil used by value-document type references is not admitted here.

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

A declaration may select any nonempty combination of queries, tasks, events, streams, properties and lifecycles. Optional history collections contain observed or synthetic records, not execution instructions. Task steps are ordered by array position. Event samples are individual observations with no implicit ordering. Streams describe logical sample sequence, not transport delivery.

| Rule | Requirement and refusal |
|---|---|
| IQ-R06 | Across pattern categories all identifiers shall be distinct (IQ_PATTERN_ID). All payload types shall designate named types in the exact admitted library (IQ_TYPE). History identifiers are unique across their collections (IQ_HISTORY_ID), and each history refers to a declaration of its own kind (IQ_HISTORY_REFERENCE). |
| IQ-R07 | A task starts with requested. The next step, if present, is accepted or declined. Accepted may be followed by zero or more progress steps, then succeeded, failed or cancelled. A terminal step is final (IQ_TERMINAL); other transitions refuse (IQ_TRANSITION). Cancellation requires a cancellable declaration (IQ_CANCELLATION). Complete is true exactly when a terminal step is observed (IQ_COMPLETE). |
| IQ-R08 | Requested, progress, succeeded and failed require the corresponding declared typed payload; accepted, declined and cancelled prohibit a payload (IQ_PAYLOAD). Validate payloads using VALUE-DOCUMENT.md with the named library type. Event and stream payloads likewise follow the declared named type. In a module set with local-timing selected, all history payloads use the actual admitted timing member as their sole clock context, following VD-R07; standalone interaction admission has no clock context. Timestamp-bearing values without a context refuse. |
| IQ-R09 | A stream with contiguous sequence policy shall begin at zero and increment by one; a gaps-allowed stream has strictly increasing nonnegative sequence numbers. No wrap or duplicate is admitted (IQ_SEQUENCE). Complete records an asserted end of a recorded stream, not proof of completeness or delivery. |

A successful admission shows that the finite recorded history conforms to its declaration. It does not show that an application can execute a task, that events were delivered, or that a physical system is safe. A complete stream can be empty, representing no recorded items before its declared end.

## Engineering properties, lifecycle and quality declarations

| Rule | Requirement and refusal |
|---|---|
| IQ-R10 | Properties have unique pattern IDs and a named value type in the local library. A property sample identifies a declared property and a read, accepted-write or declined-write observation; only a read-write declaration admits an accepted-write observation (IQ_PROPERTY_WRITE). Every sample value shall admit against its declared type. Histories and pattern IDs are unique across their respective collections (IQ_HISTORY_REFERENCE, IQ_PATTERN_ID, IQ_HISTORY_ID, IQ_TYPE). A write observation is a recorded engineering disposition, not permission to actuate anything. |
| IQ-R11 | A lifecycle declares unique states, an initial state, terminal states and transitions with IDs, source, destination and trigger. Initial and terminal states and endpoints resolve; terminal states have no outgoing transitions; each source and trigger designates at most one transition; all states are reachable from initial (IQ_LIFECYCLE). A history starts at declared initial and each transition starts at the preceding state; complete is true exactly when the final state is terminal (IQ_LIFECYCLE_HISTORY). An explicit recovery transition may return to a previous state. A declared finite lifecycle permits a path from every reachable state to a terminal state; a continuous lifecycle has no terminal states and each reachable state has at least one outgoing transition. A mixed lifecycle has at least one terminal state and names exactly the states from which no terminal is reachable in nonterminatingStates. If no terminationPolicy is present, the declaration asserts reachability only and must have at least one terminal state. nonterminatingStates is permitted only for mixed. These are graph properties, not guarantees of eventual execution. No runtime execution, recovery guarantee or liveness is implied. |
| IQ-R12 | A stream may declare QoS: reliability, finite buffer depth, overflow policy and a positive unsigned 64-bit maximum inter-sample duration in nanoseconds. Reliable requires contiguous sequence and block overflow (IQ_QOS). Each recorded sample of a QoS-declared stream carries elapsedNs as a canonical unsigned 64-bit decimal count relative to its first sample; first equals zero, subsequent times strictly increase and each difference is at most the declared maximum. Without QoS, elapsedNs is absent (IQ_QOS_HISTORY). These are declared targets and checks on finite histories, not native transport guarantees or measured delivery. |
| IQ-R13 | Provider IDs and requirement IDs are unique; each provider offer identifies an admitted interaction pattern and a canonical three-component version, with unique feature IDs. Each provider has at most one offer per pattern and version (IQ_OFFER). A requirement identifies an admitted pattern, inclusive minimum and maximum versions compared numerically component by component, and required features, with minimum not exceeding maximum (IQ_REQUIREMENT). Every selection has a unique ID and refers to a requirement; selected names an existing provider and exact offered version whose pattern, version range and feature superset satisfy the requirement. No-match has neither provider nor version and is admissible only when no eligible offer exists (IQ_SELECTION). An explicit selection among several eligible offers is allowed. No remote discovery, authentication, deployment or standards mapping is implied. |

The extended standalone and integrated fixtures demonstrate these contracts. Selection is against declarations of the same admitted document and does not infer a provider from network availability, organization ownership or actual service execution.

## Query observation histories

| Rule | Requirement and refusal |
|---|---|
| IQ-R14 | Each query history's query resolves to a query declaration (IQ_HISTORY_REFERENCE); its ID is unique across all history collections (IQ_HISTORY_ID). Admit request using the declared request type. complete is true exactly when outcome is present (IQ_COMPLETE). The outcome, if present, resolves in the named query (IQ_QUERY_OUTCOME); payload is present exactly for success, with the type declared by that outcome (IQ_PAYLOAD). Validate the request and outcome payload using the same clock context as IQ-R08. An absent outcome prohibits a payload and represents an incomplete observation, not an unavailable or declined outcome. |

A recorded query does not imply execution, transport, or delivery.
