# SRS impact and verification review — increment 027

2026-12-15. REVIEW ONLY. Prior exact commit 3897647ccb138830569089a8a029af6d779b49d3 passed workflow 49536201946, job 152513016695; retrieved log reports 180 unittest tests, OK.

Reviewed all 42 candidates identified by preview 026 (18 wording changes and 24 other proposed graph dependents). Each has a concrete impact concern and one planned verification scenario with an observable expected outcome. This is not a complete acceptance plan. Retained 32 existing exact case references in the affected set for scope reassessment, and added 37 exact partial case references. All remain unverified. No existing case was relabeled as satisfying revised acceptance.

| Candidate | Impact concern | Planned verification |
|---|---|---|
| OAIF-REQ-C003 | Quantity identity, basis and conversion domain must remain separate from storage representation. | Compare equal-dimension distinct quantities, relative versus absolute temperature and an unsupported basis mapping. |
| OAIF-REQ-C005 | Refusal may preserve operational state while updating explicitly declared evidence; avoid universal no-mutation policy. | Compare a pure validation refusal and a declared deadline-triggered failure transition. |
| OAIF-REQ-C006 | Generated artifacts may need new definitions after revised field semantics; no generator change inferred. | Generate an artifact twice from one pinned model and generator; compare source references and digest. |
| OAIF-REQ-C007 | Additional outcome and provenance fields must not imply authorization. | Compare valid synthetic metadata with absent authorization and explicitly authorized metadata. |
| OAIF-REQ-C009 | New profile obligations could introduce exclusions; existing registry is synthetic. | Compare a permitted version pair and a declared excluded pair. |
| OAIF-REQ-C011 | Numeric binding rules must preserve exact domains and scoped errors. | Run signed half ties, extrema, overflow and invalid denominator in applicable native and host bindings. |
| OAIF-REQ-C012 | Quantity/type revision and unit applicability need explicit field admission; current envelope lacks general typed domain. | Compare exact registered quantity/type/unit tuple with mismatched revision, absent identity and unavailable value. |
| OAIF-REQ-C013 | Availability remains distinct from zero after typed observation changes. | Compare available zero, unavailable without value, unavailable with value and absent required value. |
| OAIF-REQ-C018 | Live context and durable restart are different scopes; current synthetic model covers only live context. | Consume maximum counter, reject reuse, replace epoch and simulate restart without durable evidence. |
| OAIF-REQ-C019 | Deadline failure effects must match each profile; readiness is not a state label. | Compare valid transition, forbidden edge, exact deadline and late request under declared policy. |
| OAIF-REQ-C020 | Branching graph needs distinct computed readiness and stored state evidence. | Use root with two children and one grandchild; remove and restore root readiness. |
| OAIF-REQ-C023 | Local accepted enqueue differs from transport delivery and guarantee declarations. | Fill bounded synthetic queue, refuse one item, consume accepted items and compare delivery scope. |
| OAIF-REQ-C024 | Local cancellation model does not cover completion after cancellation intent or storage acknowledgement. | Separate cancellation intent, accepted completion, final acknowledgement and storage cessation. |
| OAIF-REQ-C037 | Refined request effects must not introduce physical-control authority. | Use isolated metadata-only fixture with missing precondition and authority evidence. |
| OAIF-REQ-C038 | Separate diagnostic fault lifecycle from record and clock quality. | Compare a valid historical record with unresolved fault and unavailable observation. |
| OAIF-REQ-C039 | An execution acknowledgement does not establish durable persistence. | Compare accepted-only, committed and declared durable synthetic outcomes across a simulated restart. |
| OAIF-REQ-C040 | Typed units and revisions affect parameter validation; activation remains product-owned. | Compare declared valid value, incompatible unit/revision and out-of-range value. |
| OAIF-REQ-C041 | Revised provenance does not equate artifact verification and activation. | Compare identified, verified-but-inactive and failed-activation metadata records. |
| OAIF-REQ-C042 | Cancellation, ordering and resource lifetime must remain explicit provider obligations. | Compare ordered and unordered provider declarations with completion records. |
| OAIF-REQ-C043 | Virtual progression must distinguish requested from reached time and wall time. | Compare pause, partial step, reset and event disposition with explicit virtual epoch. |
| OAIF-REQ-C044 | Existing measurement fields lack general aggregation basis and population identity. | Compare lifetime memory peak, supplied sampled maximum and observed workload measurement. |
| OAIF-REQ-C046 | Communication refusal and cancellation changes affect offline completion interpretation. | Disconnect before acknowledgement and reconnect without confirmation. |
| OAIF-REQ-C047 | Artifact identity, transformation and trust need separate evidence. | Compare unchanged bytes, transformed artifact and missing source provenance. |
| OAIF-REQ-C051 | Transport guarantees must not be inferred from provider declarations alone. | Inspect a synthetic supported operation mapping and one unsupported delivery guarantee. |
| OAIF-REQ-C069 | Fault metadata scope, record quality and clock quality differ across profiles. | Compare complete group with unknown record quality, distinct clock quality and unsupported metadata. |
| OAIF-REQ-C070 | Existing Studio local exchange subset is not a general ReqIF mapping. | Round-trip synthetic hierarchy and links, include unsupported controlled metadata. |
| OAIF-REQ-C071 | Virtual provider capability and exact interface revision are distinct from scheduler or persistence. | Compare provider with optional state restoration and one without it. |
| OAIF-REQ-C072 | New observation identity may change presence and field semantics. | Compare required/optional fields, unavailable payload and invalid typed value. |
| OAIF-REQ-C073 | All changed acceptance scopes require fresh negative/boundary coverage inventory. | Compare planned cases against selected contract's declared refusal and boundary matrix. |
| OAIF-REQ-C074 | Resource projections must preserve measured population, origin and qualification scope. | Compare host-process, host-domain, target and supplied records with same numeric value. |
| OAIF-REQ-C076 | Revised operation effects and measurement metadata may require model attribute refinements. | Remove mandatory synthetic contract attribute and provide justified not-applicable example. |
| OAIF-REQ-C077 | Changed definitions may require regenerated bindings and distinct exact provenance. | Regenerate selected representation with pinned input and generator revision; compare metadata. |
| OAIF-REQ-C078 | Expanded quantity semantics require explicit domain/loss behavior. | Compare exact conversion, fractional conversion under exact-only rule and rounded overflow. |
| OAIF-REQ-C079 | Shared labels must not equate arithmetic and capacity outcomes. | Compare operation-scoped numeric overflow, unrelated queue full and unsupported binding result. |
| OAIF-REQ-C081 | Storage release is separate from cancellation and completion; no-heap claims require actual target evidence. | Exercise synthetic acquisition, pending operation, cancel request and acknowledged cessation; inspect storage ownership. |
| OAIF-REQ-C082 | Revised observation identity and provenance require applicable configuration evidence. | Compare complete, missing and inconsistent producer/configuration identifiers. |
| OAIF-REQ-C083 | No current exact linked fixture proves cross-domain interval comparison. | Compare same-domain order, absent mapping, incompatible reference epoch and overlapping declared intervals. |
| OAIF-REQ-C084 | Sequence refusals must preserve declared continuity state despite revised restart policy. | Reject duplicate and retired-epoch records, then submit valid current-epoch record. |
| OAIF-REQ-C085 | Discovery availability distinct from dependency readiness and transport reachability. | Compare exact available revision, unavailable provider and unsupported revision. |
| OAIF-REQ-C086 | Local publication lifecycle does not establish distributed delivery. | Open local subscription, accept item, close with pending item, attempt post-close delivery. |
| OAIF-REQ-C087 | Conditional stream inclusion and overload policy still unresolved. | For synthetic supported stream, reach exact capacity then exceed it. |
| OAIF-REQ-C088 | Dependency graph validation is not behavioral composition verification. | Compare valid declared combination and one with conflicting cross-profile outcome semantics. |

No requirement wording, allocation, prerequisite edge, contract or authority changed. All 20 conflicts remain open. Cross-domain clock comparison, storage lifetime, general typed identity and transport semantics need executable scoped experiments and independent provider evidence. No new test scenario has been executed in this increment; CI is required for the structural test. Original fixture sources and exact blob pins are preserved.
