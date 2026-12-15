# OAIF SRS — controlled review preview 026

**Status: REVIEW ONLY — NOT FROZEN — NOT APPROVED.** Date: 2026-12-15.

Source commit: `675c5bcf1e91bd09c22028f4ebde19f73ae186e6`. This alternate view incorporates the 18 proposed wording and acceptance changes for examination; the original register remains unchanged. Prior CI run 49535828242 passed 178 unittest tests at the source commit, not this preview. All acceptance records remain unverified. No new requirements are derived solely to increase count. Existing allocations and proposed dependency edges are retained, not independently confirmed.

| Target | Candidate records |
|---|---:|
| 1.0.0 | 55 |
| after admission | 1 |
| future | 21 |
| pre-freeze | 13 |

18 changed, 72 unchanged. 24 other requirements are transitively downstream of at least one changed candidate in the **proposed design prerequisite graph**; this is a review queue, not a confirmed impact verdict.

## OAIF-REQ-C001 — Semantic independence

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C001 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: None declared (not confirmed)

The common semantic foundation shall not mandate any specific operating system, processor, middleware, programming language or product runtime.

**Acceptance:** Inspect normative core and dependency manifests; no mandatory dependency on a named implementation technology.


## OAIF-REQ-C002 — Type definitions

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C002 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C001

Each admitted semantic type shall declare its value domain and validity rules independently of its encoding.

**Acceptance:** For every admitted type, inspect domain and validity; evaluate valid and invalid boundaries in applicable representations.


## OAIF-REQ-C003 — Quantity semantics

- Target: 1.0.0; applicability: core; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C003 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C002

Each physical quantity definition shall identify its semantic quantity identity, dimension basis, permitted units and conversion domain, including applicable absolute or relative semantics. Matching dimensions alone shall not establish quantity equivalence.

**Acceptance:** Check supported unit conversions within one quantity, absolute and relative conversion boundaries, equal-dimension distinct quantities, and unsupported dimension-basis mappings. Verify exact conversion or the declared loss/refusal disposition.

**Change review:** One quantity-definition responsibility; multiple conversion obligations require explicit subcases. Confirm dimension basis and angular semantics before normative adoption.


## OAIF-REQ-C004 — Contract identity

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C004 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C001

Each admitted contract revision shall have a stable namespaced identity and immutable semantic revision.

**Acceptance:** Check unique identities and exact revision digests across published manifests.


## OAIF-REQ-C005 — Refusal semantics

- Target: 1.0.0; applicability: core; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C005 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C002

Each operation shall specify its semantic refusal outcomes and the permitted effects on observable state, output storage and evidence records, distinguishing unchanged refusal from a declared failure-induced transition.

**Acceptance:** For each declared refusal, compare pre/post state, outputs and applicable evidence records; verify the exact declared effect, including an unchanged refusal and a separately declared failure-induced transition.

**Change review:** One operation-level outcome declaration; enumerate state, output and evidence effects separately. Applicable evidence recording may change on refusal.


## OAIF-REQ-C006 — Canonical metamodel

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C006 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004, OAIF-REQ-C005

The canonical semantic model shall identify the authoritative definition for each generated artifact.

**Acceptance:** Regenerate selected artifacts twice from identical pinned inputs and compare output digests and origin references.


## OAIF-REQ-C007 — Authority distinction

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C007 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C005

A contract shall distinguish semantic validity, provenance and authorization where applicable.

**Acceptance:** Inspect authority rules; verify that valid data alone does not grant permission where authorization is required.


## OAIF-REQ-C008 — Profile declaration

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C008 (test); NOT VERIFIED
- Needs: OAIF-NEED-C002; clause: OAIF-CL-C002
- Proposed design prerequisites: OAIF-REQ-C004

Each capability profile shall declare its mandatory dependencies and compatible versions.

**Acceptance:** Resolve each declared combination against the registry; reject a missing or incompatible required dependency.


## OAIF-REQ-C009 — Composition validation

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C009 (test); NOT VERIFIED
- Needs: OAIF-NEED-C002; clause: OAIF-CL-C002
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C005

The profile composition validator shall reject a combination that violates a declared incompatibility.

**Acceptance:** Evaluate a positive case and every declared incompatibility against a version-pinned registry.


## OAIF-REQ-C010 — Unselected profiles

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C010 (demonstration); NOT VERIFIED
- Needs: OAIF-NEED-C002; clause: OAIF-CL-C002
- Proposed design prerequisites: OAIF-REQ-C008

An implementation claiming a selected profile set shall not require runtime components solely for unselected profiles.

**Acceptance:** Inspect dependency closure and run a minimal configuration without unselected runtime components.


## OAIF-REQ-C011 — Numerical behavior

- Target: 1.0.0; applicability: numeric; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C011 (test); NOT VERIFIED
- Needs: OAIF-NEED-C003; clause: OAIF-CL-C003
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C005

Each numerical operation shall define rounding, overflow and invalid-input outcomes for its declared value domain.

**Acceptance:** Execute boundary and invalid-input vectors in every claimed representation and binding.


## OAIF-REQ-C012 — Observation identity

- Target: 1.0.0; applicability: observation; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C012 (test); NOT VERIFIED
- Needs: OAIF-NEED-C004; clause: OAIF-CL-C004
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C003, OAIF-REQ-C004

Each typed observation shall identify its quantity and declared type revision, with applicable unit and value-domain semantics defined by the exact contract; an unsupported identity or value domain shall not be silently substituted.

**Acceptance:** Test exact supported and incompatible quantity/type/unit combinations, missing identity and signed or unavailable values outside the selected profile; verify refusal or explicitly declared unsupported mapping.

**Change review:** One typed-observation identity responsibility; separate admission from mapping refusal. Unit may be inapplicable to nonphysical types.


## OAIF-REQ-C013 — Unavailable values

- Target: 1.0.0; applicability: observation; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C013 (test); NOT VERIFIED
- Needs: OAIF-NEED-C004; clause: OAIF-CL-C004
- Proposed design prerequisites: OAIF-REQ-C012, OAIF-REQ-C005

An unavailable observation shall be distinguishable from an available zero-valued observation.

**Acceptance:** Validate available-zero and unavailable cases; unavailable shall not be silently interpreted as zero.


## OAIF-REQ-C014 — Clock context

- Target: 1.0.0; applicability: time; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C014 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004

Every comparable timestamp shall identify its clock domain and continuity epoch.

**Acceptance:** Test comparisons across equal and unequal domain/epoch contexts; refuse unsupported comparison.


## OAIF-REQ-C015 — Clock quality

- Target: 1.0.0; applicability: time; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C015 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C014

Each time profile shall define how clock quality affects permitted timestamp use.

**Acceptance:** Verify synchronized, holdover, local and lost cases according to the declared profile, including invalid freshness comparison.


## OAIF-REQ-C016 — Uncertainty mapping

- Target: 1.0.0; applicability: time; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C016 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C014, OAIF-REQ-C025

A time representation mapping shall not silently narrow a declared uncertainty value.

**Acceptance:** Test minimum, maximum and unrepresentable uncertainty; require preservation or explicit refusal/loss disposition.


## OAIF-REQ-C017 — Sequence scope

- Target: 1.0.0; applicability: sequence; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C017 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C014

The sequencing profile shall define the identity context within which ordering is asserted.

**Acceptance:** Test duplicate and regressing sequence values and independent contexts.


## OAIF-REQ-C018 — Continuity reset

- Target: 1.0.0; applicability: sequence; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C018 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C017

A sequencing profile shall define restart, counter exhaustion and epoch replacement behavior within its declared continuity and persistence scope, without implicitly reusing a retired or invalid context.

**Acceptance:** Exercise live replacement, exhaustion, retired-epoch refusal and applicable restart behavior; distinguish bounded live context from durable continuity and record unsupported restart guarantees.

**Change review:** One continuity policy responsibility; live restart, exhaustion and durable guarantees need separate cases and explicit applicability.


## OAIF-REQ-C019 — Lifecycle transitions

- Target: 1.0.0; applicability: service; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C019 (test); NOT VERIFIED
- Needs: OAIF-NEED-C006; clause: OAIF-CL-C006
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005

Each service lifecycle profile shall specify initial state, permitted transitions, deadline semantics and the effects of refusal or declared failure disposition, without treating effective readiness as an interchangeable state label.

**Acceptance:** Exercise allowed and forbidden transitions from each declared state, inclusive/exclusive deadline boundaries as specified, and the declared state effect of timeout and refusal.

**Change review:** One service state-machine declaration; deadline and failure effects need separate cases. Do not prescribe a single timeout policy across profiles.


## OAIF-REQ-C020 — Service dependencies

- Target: 1.0.0; applicability: service; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C020 (test); NOT VERIFIED
- Needs: OAIF-NEED-C006; clause: OAIF-CL-C006
- Proposed design prerequisites: OAIF-REQ-C019, OAIF-REQ-C008

A service profile shall define mandatory dependency readiness, its relationship to declared lifecycle state, the effect of dependency loss on dependent services and the conditions for explicit recovery.

**Acceptance:** Exercise a branching service graph with dependency loss and restoration; compare declared states and effective readiness separately and verify the specified recovery policy.

**Change review:** One dependency-readiness policy; distinguish readiness computation from stored-state transition and explicit recovery.


## OAIF-REQ-C021 — Revision negotiation

- Target: 1.0.0; applicability: compatibility; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C021 (test); NOT VERIFIED
- Needs: OAIF-NEED-C006; clause: OAIF-CL-C006
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C008, OAIF-REQ-C025

A negotiation result shall identify the mutually accepted semantic revision, representation and feature set.

**Acceptance:** Test compatible offers and incompatible revisions, representations and required features; verify exact selected identity or refusal.


## OAIF-REQ-C022 — Compatibility dimensions

- Target: 1.0.0; applicability: compatibility; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C022 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C006; clause: OAIF-CL-C006
- Proposed design prerequisites: OAIF-REQ-C004

Each proposed contract revision change shall record a compatibility disposition for applicable semantic, source, ABI, wire, behavioral and timing dimensions.

**Acceptance:** Inspect change records and corresponding regression evidence; missing applicable dispositions block approval.


## OAIF-REQ-C023 — Communication behavior

- Target: 1.0.0; applicability: communication; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C023 (test); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005

Each essential communication contract shall specify the scope of accepted work, delivery, ordering, continuity and capacity guarantees independently of a selected transport, distinguishing declarations from verified behavior.

**Acceptance:** Run scoped shared behavior cases on each claimed mapping, including accepted enqueue versus delivery, ordering, loss, full capacity and continuity; record unsupported guarantees without inferring transport qualification.

**Change review:** One per-contract communication guarantee declaration; distinguish accepted enqueue, local delivery and distributed delivery. Essential scope still unresolved.


## OAIF-REQ-C024 — Request completion

- Target: 1.0.0; applicability: communication; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C024 (test); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C005

A request-response contract shall define permitted terminal outcomes, cancellation request and acknowledgement semantics, and applicable completion ordering; no terminal label shall imply storage release or physical effect outside its declared scope.

**Acceptance:** Exercise success, refusal, cancellation request, acknowledged cancellation, completion after a cancellation request and applicable late completion; verify scope and terminal disposition without inferring storage or physical effects.

**Change review:** One request lifecycle policy; distinguish cancellation intent and final disposition. Storage cessation is separately evaluated under C081.


## OAIF-REQ-C025 — Representation fidelity

- Target: 1.0.0; applicability: representation; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C025 (test); NOT VERIFIED
- Needs: OAIF-NEED-C004; clause: OAIF-CL-C004
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004

Each declared representation mapping shall preserve the semantic value within its stated representable domain.

**Acceptance:** Round-trip boundary and representative values; verify semantic equality and explicit behavior outside domain.


## OAIF-REQ-C026 — Resource evidence

- Target: 1.0.0; applicability: applicable profiles; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C026 (analysis+test); NOT VERIFIED
- Needs: OAIF-NEED-C008; clause: OAIF-CL-C008
- Proposed design prerequisites: OAIF-REQ-C008

Each release profile claiming bounded resource or timing behavior shall publish its measured or analyzed bound with conditions and limitations.

**Acceptance:** Inspect evidence and compare observed/analyzed results to every declared bound on identified targets.


## OAIF-REQ-C027 — Binding scope

- Target: 1.0.0; applicability: selected bindings; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C027 (test); NOT VERIFIED
- Needs: OAIF-NEED-C008; clause: OAIF-CL-C008
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C025

Each qualified language binding shall declare the supported semantic revisions, target/toolchain scope and applicable ABI claims.

**Acceptance:** Build and install on each declared target and run shared applicable vectors; report unsupported combinations.


## OAIF-REQ-C028 — Verification trace

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C028 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C009; clause: OAIF-CL-C009
- Proposed design prerequisites: OAIF-REQ-C048

Each applicable normative release requirement shall link to a verification method, acceptance criterion and revision-bound outcome.

**Acceptance:** Validate trace completeness and executed evidence for all applicable release requirements; fail if missing.


## OAIF-REQ-C029 — Independent implementation

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C029 (independent review); NOT VERIFIED
- Needs: OAIF-NEED-C009; clause: OAIF-CL-C009
- Proposed design prerequisites: OAIF-REQ-C028

Each contract proposed for normative admission shall have evidence from at least two separately developed implementations, including applicable interoperability evidence.

**Acceptance:** Independent reviewer inspects implementation independence and exact-revision results; no admission with missing evidence.


## OAIF-REQ-C030 — Offline conformance

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C030 (demonstration); NOT VERIFIED
- Needs: OAIF-NEED-C009; clause: OAIF-CL-C009
- Proposed design prerequisites: OAIF-REQ-C028

The basic conformance kit shall be executable without a ZARC or ZARC-Studio checkout or an active network connection after documented dependencies are provisioned.

**Acceptance:** Execute the kit from a clean disconnected environment using the pinned dependency bundle.


## OAIF-REQ-C031 — Conformance scope

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C031 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C009; clause: OAIF-CL-C009
- Proposed design prerequisites: OAIF-REQ-C028

Each conformance declaration shall identify its exact qualified profiles, versions, environments, evidence level and limitations.

**Acceptance:** Inspect declaration and supporting evidence; reject unqualified claims of product safety or broader platform support.


## OAIF-REQ-C032 — Rights gate

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C032 (independent review); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: None declared (not confirmed)

A contract shall not be normatively admitted until artifact-specific rights and contribution provenance have been reviewed and recorded.

**Acceptance:** Inspect recorded rights disposition and authorized review; missing or restricted unresolved rights block admission.


## OAIF-REQ-C033 — Review gate

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C033 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: OAIF-REQ-C032

Promotion of a proposed normative change shall require the documented independent review and applicable verification gates.

**Acceptance:** Inspect enforced branch rules and actual review/check evidence; absence blocks promotion.


## OAIF-REQ-C034 — Release authority

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C034 (independent review); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: OAIF-REQ-C028, OAIF-REQ-C029, OAIF-REQ-C030, OAIF-REQ-C031, OAIF-REQ-C032, OAIF-REQ-C033, OAIF-REQ-C089

A normative release shall require explicit approval of the exact immutable artifact manifest after applicable qualification gates pass.

**Acceptance:** Inspect exact manifest, provenance, applicable checks and accountable authorization; confirm blocked state if any gate missing.


## OAIF-REQ-C035 — Consumer cutover

- Target: after admission; applicability: consumer adoption; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C035 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C011; clause: OAIF-CL-C011
- Proposed design prerequisites: OAIF-REQ-C022, OAIF-REQ-C034

A migrated downstream contract shall retain its existing authority until exact admitted OAIF revision compatibility and rollback evidence are accepted.

**Acceptance:** Inspect consumer mappings, caller review, migration test results and accepted authority transfer decision.


## OAIF-REQ-C036 — Capability declaration

- Target: future; applicability: hardware; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C036 (test); NOT VERIFIED
- Needs: OAIF-NEED-C008; clause: OAIF-CL-C008
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C008

A hardware capability contract shall declare supported operations and operational constraints independently of driver implementation.

**Acceptance:** Compare declared capabilities with conformance fixtures on representative providers.


## OAIF-REQ-C037 — Control authority

- Target: future; applicability: vehicle control; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C037 (independent review+test); NOT VERIFIED
- Needs: OAIF-NEED-C012; clause: OAIF-CL-C012
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C007, OAIF-REQ-C036

An applicable control contract shall define preconditions and authorization boundaries for requests that could change physical state.

**Acceptance:** Review safety and authorization obligations; verify refusal behavior using isolated synthetic test fixtures.


## OAIF-REQ-C038 — Diagnostic status

- Target: future; applicability: diagnostics; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C038 (test); NOT VERIFIED
- Needs: OAIF-NEED-C012; clause: OAIF-CL-C012
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C007

A diagnostic contract shall distinguish fault identity, lifecycle state and observation validity.

**Acceptance:** Test state transitions and ambiguous/unavailable status cases.


## OAIF-REQ-C039 — Persistence guarantees

- Target: future; applicability: persistence; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C039 (test); NOT VERIFIED
- Needs: OAIF-NEED-C013; clause: OAIF-CL-C013
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005

A persistence profile shall declare the durability and consistency guarantees associated with acknowledged operations.

**Acceptance:** Exercise declared failure and recovery cases against the profile's stated guarantees.


## OAIF-REQ-C040 — Parameter validation

- Target: future; applicability: configuration; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C040 (test); NOT VERIFIED
- Needs: OAIF-NEED-C013; clause: OAIF-CL-C013
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C003, OAIF-REQ-C004

A configuration profile shall declare parameter types, units, allowed ranges and compatible revisions.

**Acceptance:** Test acceptance of valid parameters and refusal of incompatible or out-of-range values.


## OAIF-REQ-C041 — Artifact lifecycle

- Target: future; applicability: deployment; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C041 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C013; clause: OAIF-CL-C013
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C007

A deployment profile shall distinguish artifact identity, verification status, activation status and recovery state.

**Acceptance:** Validate lifecycle fixtures and inspect applicable product assurance boundaries.


## OAIF-REQ-C042 — Execution guarantees

- Target: future; applicability: execution; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C042 (test); NOT VERIFIED
- Needs: OAIF-NEED-C008; clause: OAIF-CL-C008
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C008

An execution profile shall declare the ordering and concurrency guarantees it claims independently of scheduling mechanism.

**Acceptance:** Run applicable ordering and completion fixtures; document resource and timing scope.


## OAIF-REQ-C043 — Simulation time

- Target: future; applicability: simulation; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C043 (test); NOT VERIFIED
- Needs: OAIF-NEED-C014; clause: OAIF-CL-C014
- Proposed design prerequisites: OAIF-REQ-C014, OAIF-REQ-C019

A simulation provider profile shall define virtual time progression and observation timestamp semantics, distinguishing requested progression, actual reported progression and applicable step outcomes from wall-clock time.

**Acceptance:** Exercise pause, progression, reset, requested versus reached time, and partial step or event disposition where supported. Verify observations use the declared actual virtual time context; unsupported time information shall not be fabricated.

**Change review:** One virtual-time observation contract; requested versus reached time and step status require separate scenarios. Wall time excluded from virtual progression.


## OAIF-REQ-C044 — Measurement provenance

- Target: future; applicability: measurement; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C044 (test); NOT VERIFIED
- Needs: OAIF-NEED-C014; clause: OAIF-CL-C014
- Proposed design prerequisites: OAIF-REQ-C003, OAIF-REQ-C014

For each supported measurement profile, declare the quantity, unit, measured population, aggregation basis, time context, origin, availability and applicable validity limitations.

**Acceptance:** Compare a process lifetime maximum, supplied sampled maximum and observed workload value in synthetic records; incompatible aggregation or scope must not be silently treated as equivalent.

**Change review:** One measurement declaration; distinguish record fields from profile-level declared semantics. Aggregation and availability require separate scenarios.


## OAIF-REQ-C045 — Accelerator capability

- Target: future; applicability: AI/accelerator; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C045 (test); NOT VERIFIED
- Needs: OAIF-NEED-C015; clause: OAIF-CL-C015
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C036

An accelerator profile shall declare supported operation and resource capabilities without prescribing a vendor runtime.

**Acceptance:** Inspect capability declarations and test supported and unsupported synthetic operations.


## OAIF-REQ-C046 — Disconnected operation

- Target: future; applicability: edge/offboard; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C046 (test); NOT VERIFIED
- Needs: OAIF-NEED-C015; clause: OAIF-CL-C015
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C023

An offboard profile shall define behavior when connectivity is unavailable.

**Acceptance:** Exercise disconnection and reconnection; compare state and outcome to declared behavior.


## OAIF-REQ-C047 — Artifact provenance

- Target: future; applicability: engineering exchange; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C047 (test); NOT VERIFIED
- Needs: OAIF-NEED-C014; clause: OAIF-CL-C014
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C007

A supported engineering exchange shall identify source artifact and revision, representation identity, transformation identity where applicable, and integrity/provenance disposition without implying source authority or authenticity.

**Acceptance:** Compare unchanged and transformed synthetic artifacts, unsupported migration and missing provenance. Verify exact identities or explicit disposition; independently verify trust before any authority claim.

**Change review:** One exchange provenance declaration; distinguish integrity from trust. Transformation and source authority are separate evidence obligations.


## OAIF-REQ-C048 — Requirement records

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C048 (test); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: None declared (not confirmed)

Each candidate requirement shall have a stable identity, source decision, scope, target allocation and verifiable acceptance criterion.

**Acceptance:** Validate required record fields and referenced decisions; distinguish candidate from approved records.


## OAIF-REQ-C049 — Audit coverage

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C049 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: None declared (not confirmed)

The requirements review shall record research and repository audit coverage and exclusions at identified source revisions.

**Acceptance:** Inspect source register, file coverage and documented inaccessible evidence; do not treat path inventory as content audit.


## OAIF-REQ-C050 — Baseline freeze

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C050 (independent review); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: OAIF-REQ-C048, OAIF-REQ-C049, OAIF-REQ-C060, OAIF-REQ-C067, OAIF-REQ-C068, OAIF-REQ-C075

An SRS freeze shall require an explicit approved revision after conflict, completeness and independent quality review.

**Acceptance:** Inspect exact revision, unresolved issue dispositions and authorized approval before setting frozen status.


## OAIF-REQ-C051 — Vehicle network mappings

- Target: future; applicability: vehicle network mapping; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C051 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C025

Each proposed vehicle-network mapping shall declare which semantic operations and guarantees are preserved, restricted or unsupported.

**Acceptance:** For each declared mapping, inspect the capability table and execute fixtures for supported and unsupported behavior.


## OAIF-REQ-C052 — Geographic research coverage

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C052 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: OAIF-REQ-C049

The research register shall record sampled and unsampled stakeholder categories by geographical region.

**Acceptance:** Inspect coverage against the approved geographic scope; every unsampled region or category has an explicit limitation.


## OAIF-REQ-C053 — AUTOSAR mapping boundary

- Target: future; applicability: AUTOSAR mapping; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C053 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C025

Each proposed AUTOSAR Classic or Adaptive mapping shall declare the exact external version, mapped OAIF revision and semantic limitations.

**Acceptance:** Inspect mapping identity, rights disposition and evidence of preserved semantics before admission.


## OAIF-REQ-C054 — POSIX optionality

- Target: future; applicability: POSIX mapping; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C054 (inspection+demonstration); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C001, OAIF-REQ-C010

A POSIX mapping shall not introduce POSIX requirements into the universal semantic foundation.

**Acceptance:** Inspect dependency closure of core and non-POSIX profiles; demonstrate no POSIX requirement attributable to the optional mapping.


## OAIF-REQ-C055 — Participation governance

- Target: pre-freeze; applicability: governance process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C055 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: None declared (not confirmed)

The technical governance process shall publish participation and decision rules that do not grant an unreviewable veto to a particular vendor.

**Acceptance:** Inspect published decision, review and conflict rules and verify documented resolution authority.


## OAIF-REQ-C056 — Implementation access terms

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C056 (independent review); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: OAIF-REQ-C032

The release shall publish artifact-specific terms permitting eligible open-source and proprietary implementations, subject to recorded rights dispositions.

**Acceptance:** Inspect approved terms and rights records for each admitted artifact; unresolved implementation restrictions block admission.


## OAIF-REQ-C057 — Authoritative language

- Target: 1.0.0; applicability: documentation process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C057 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C017; clause: OAIF-CL-C017
- Proposed design prerequisites: OAIF-REQ-C004

Every officially published translation shall identify the authoritative English source revision.

**Acceptance:** Verify translated views link to the exact source version and cannot silently replace normative authority.


## OAIF-REQ-C058 — Recognition claims

- Target: future; applicability: external recognition; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C058 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C017; clause: OAIF-CL-C017
- Proposed design prerequisites: None declared (not confirmed)

Any external standards recognition claim shall identify the recognizing organization, exact scope and verifiable decision.

**Acceptance:** Inspect each claim against primary evidence; unsupported claims are absent or explicitly labeled aspirational.


## OAIF-REQ-C059 — Runnable demonstrations

- Target: 1.0.0; applicability: demonstrations; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C059 (demonstration); NOT VERIFIED
- Needs: OAIF-NEED-C017; clause: OAIF-CL-C017
- Proposed design prerequisites: OAIF-REQ-C028, OAIF-REQ-C030

Each reference interoperability demonstration shall document exact contract revisions, dependencies and reproduction steps independently of product checkout.

**Acceptance:** Execute the documented example from a clean environment and compare observable semantic results.


## OAIF-REQ-C060 — Material decision records

- Target: pre-freeze; applicability: governance process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C060 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: None declared (not confirmed)

Each material technical conflict or change proposal shall record alternatives, rationale, decision authority and unresolved objections.

**Acceptance:** Inspect all material conflict entries for required fields and disposition; unresolved material conflicts block affected approval.


## OAIF-REQ-C061 — Coordinated issue handling

- Target: 1.0.0; applicability: maintenance process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C061 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: OAIF-REQ-C022

OAIF shall publish a coordinated issue-reporting and maintenance policy identifying supported versions, reporting channels and correction lifecycle.

**Acceptance:** Inspect published policy and review a synthetic issue lifecycle record against it.


## OAIF-REQ-C062 — Funding independence

- Target: pre-freeze; applicability: governance process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C062 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: None declared (not confirmed)

The governance policy shall declare how funding-related conflicts of interest are disclosed and handled.

**Acceptance:** Inspect published funding and conflict rules and the decision procedure for a hypothetical sponsor conflict.


## OAIF-REQ-C063 — Repository ownership

- Target: pre-freeze; applicability: development process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C063 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C018; clause: OAIF-CL-C018
- Proposed design prerequisites: None declared (not confirmed)

The repository shall maintain an explicit separation of semantic authority, draft artifacts, generated representations, verification and evidence.

**Acceptance:** Inspect repository ownership and maturity index; each controlled artifact has one authority and an explicit lifecycle status.


## OAIF-REQ-C064 — Work package dependencies

- Target: pre-freeze; applicability: development process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C064 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C018; clause: OAIF-CL-C018
- Proposed design prerequisites: OAIF-REQ-C048

Each implementation work package shall declare prerequisites, deliverables and evidence-based completion criteria.

**Acceptance:** Validate work package dependencies and check each closed package against its declared evidence.


## OAIF-REQ-C065 — Versioned specification portal

- Target: 1.0.0; applicability: documentation process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C065 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C017; clause: OAIF-CL-C017
- Proposed design prerequisites: OAIF-REQ-C004

The public specification portal shall distinguish admitted, candidate and experimental material and identify exact revision authority.

**Acceptance:** Inspect index and sample pages, checking release labels, source links and version selection.


## OAIF-REQ-C066 — Profile evolution

- Target: future; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C066 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C011; clause: OAIF-CL-C011
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C022

Each post-foundation profile proposal shall identify dependencies on existing semantic revisions and the impact on stable core contracts.

**Acceptance:** Inspect change proposal and compatibility disposition before admission.


## OAIF-REQ-C067 — Problem trace

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C067 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: OAIF-REQ-C048

Each candidate requirement shall identify a justified problem or need and an observable outcome relevant to that problem.

**Acceptance:** Inspect requirement-to-need trace and acceptance criterion; missing justification remains a gap.


## OAIF-REQ-C068 — Stakeholder evidence classification

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C068 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: OAIF-REQ-C049

The needs catalogue shall distinguish direct stakeholder statements, publicly observed facts and inferred needs.

**Acceptance:** Inspect source classifications and require explicit validation status for inferred needs.


## OAIF-REQ-C069 — Diagnostic mapping

- Target: future; applicability: diagnostic mapping; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C069 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C012; clause: OAIF-CL-C012
- Proposed design prerequisites: OAIF-REQ-C038

A diagnostic mapping shall explicitly identify the supported source and target revisions and separately dispose of record quality, clock quality, source identity, correlation completeness and other applicable metadata.

**Acceptance:** Compare benign synthetic records with independent record/clock quality and complete/incomplete membership; report unsupported fields and do not infer validity from completeness.

**Change review:** One diagnostic mapping obligation; explicit field-by-field scope needed. Fault metadata outside the supported subset cannot be inferred.


## OAIF-REQ-C070 — Requirements exchange identity

- Target: future; applicability: requirements exchange mapping; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C070 (test); NOT VERIFIED
- Needs: OAIF-NEED-C014; clause: OAIF-CL-C014
- Proposed design prerequisites: OAIF-REQ-C047, OAIF-REQ-C048

Each supported requirements exchange mapping shall identify its exact source and target format/profile revisions and preserve stable identities and applicable trace links, or explicitly report mapping loss or refusal.

**Acceptance:** Round-trip a synthetic requirement hierarchy and declared trace links within the supported profile. Include fields outside the profile and require explicit unsupported disposition without changing the authoritative source.

**Change review:** One requirements-exchange mapping obligation; preserve identities and links or explicitly dispose of loss. No silent modification of source baseline.


## OAIF-REQ-C071 — Execution provider scope

- Target: future; applicability: virtual execution mapping; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C071 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C008; clause: OAIF-CL-C008
- Proposed design prerequisites: OAIF-REQ-C042, OAIF-REQ-C043

Each proposed virtual execution provider mapping shall declare its exact supported interface revision, execution model, optional lifecycle/state capabilities and excluded guarantees.

**Acceptance:** Inspect provider declaration and exercise applicable lifecycle and virtual-time cases, including unsupported capabilities and declared state-restoration scope; do not infer timing, persistence or resource guarantees outside the selected profile.

**Change review:** One provider mapping declaration; optional state capabilities and excluded guarantees must be explicit. No implication of persistence or hard timing.


## OAIF-REQ-C072 — Structured observation semantics

- Target: 1.0.0; applicability: representation; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C072 (test); NOT VERIFIED
- Needs: OAIF-NEED-C004; clause: OAIF-CL-C004
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C012, OAIF-REQ-C025

Each supported structured observation type shall declare field identities, presence rules and field value semantics.

**Acceptance:** Validate representative records including absent required fields, optional fields and invalid values against the declared type.


## OAIF-REQ-C073 — Negative and boundary coverage

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C073 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C009; clause: OAIF-CL-C009
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C028

Each applicable normative contract verification plan shall identify negative and boundary cases with expected outcomes.

**Acceptance:** Inspect verification coverage and run the applicable fixtures; unresolved coverage gaps block admission.


## OAIF-REQ-C074 — Measurement scope

- Target: future; applicability: resource measurement; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C074 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C014; clause: OAIF-CL-C014
- Proposed design prerequisites: OAIF-REQ-C026, OAIF-REQ-C044

A resource evidence declaration shall preserve measured population, acquisition origin and qualification scope when projecting observations between supported representations.

**Acceptance:** Exercise distinct host-process, host-domain, target and supplied-sample declarations; reject unsupported promotion of evidence to a different measured population or qualification scope.

**Change review:** One evidence projection obligation; retain original distinction between target, host and supplied evidence even in mappings with no conversion.


## OAIF-REQ-C075 — Dependency analysis

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C075 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: OAIF-REQ-C048

Each requirement proposed for baseline freeze shall declare its prerequisites or an explicit absence of prerequisites.

**Acceptance:** Verify references and inspect cycles or unresolved dependencies; no unexplained prerequisite remains in the proposed frozen scope.


## OAIF-REQ-C076 — Semantic contract fields

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C076 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C007

The semantic metamodel shall define the required fields and explicit not-applicable disposition for each contract attribute.

**Acceptance:** Validate a synthetic contract containing every required attribute or permitted not-applicable disposition; reject omitted mandatory attributes.


## OAIF-REQ-C077 — Generation provenance

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C077 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C006, OAIF-REQ-C004

Each generated representation shall identify its source semantic revision and generator revision.

**Acceptance:** Regenerate from a pinned source and generator and verify that the recorded identities match the actual inputs.


## OAIF-REQ-C078 — Conversion loss

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C078 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C003, OAIF-REQ-C005

A conversion outside its declared exact representability domain shall have an explicitly specified rounding, loss indication or refusal outcome.

**Acceptance:** Exercise exact, inexact and out-of-domain conversion cases against the declared rule; prohibit silent unreported loss.


## OAIF-REQ-C079 — Error mapping

- Target: 1.0.0; applicability: core; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C079 (test); NOT VERIFIED
- Needs: OAIF-NEED-C001; clause: OAIF-CL-C001
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C027

Each binding mapping shall identify operation-specific correspondence between exposed outcomes and the exact semantic contract revision, including permitted state/output effects and unsupported outcomes; shared labels or enum ordinals alone shall not establish correspondence.

**Acceptance:** Compare declared mappings for success, invalid input, numeric range refusal and unrelated capacity refusal; verify scoped state/output effects and explicit unsupported disposition without ambiguous success.

**Change review:** One operation-scoped binding correspondence obligation; compare outcomes and state effects, not numeric enum ordinals.


## OAIF-REQ-C080 — Version-scoped features

- Target: 1.0.0; applicability: core; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C080 (test); NOT VERIFIED
- Needs: OAIF-NEED-C002; clause: OAIF-CL-C002
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C008

Each optional profile feature shall identify the contract revisions in which its semantics are defined.

**Acceptance:** Validate feature declarations against pinned profile revisions; reject unknown feature-revision pairs.


## OAIF-REQ-C081 — Allocation independence

- Target: 1.0.0; applicability: core; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C081 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C002; clause: OAIF-CL-C002
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C010, OAIF-REQ-C026

A profile declaring static allocation support shall identify its required storage, alignment, initialization, lifetime and access-cessation obligations without requiring a heap, within the declared binding and platform scope.

**Acceptance:** Inspect storage and initialization assumptions and execute representative no-heap cases for acquisition, pending work, cancellation and acknowledged release; measure applicable resource limits and record unsupported platform claims.

**Change review:** One static-allocation declaration; storage lifetime and initialization must be reviewed independently of request outcomes. No-heap claim requires platform evidence.


## OAIF-REQ-C082 — Observation provenance

- Target: 1.0.0; applicability: observation; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C082 (test); NOT VERIFIED
- Needs: OAIF-NEED-C004; clause: OAIF-CL-C004
- Proposed design prerequisites: OAIF-REQ-C007, OAIF-REQ-C012

An observation profile shall specify which producer and configuration identity claims are carried with a value and their provenance limitations.

**Acceptance:** Validate representative observations with complete, absent and inconsistent provenance according to the profile; verify no inferred authenticity.


## OAIF-REQ-C083 — Cross-domain comparison

- Target: 1.0.0; applicability: time; draft metadata revision: 0.2.0-draft.1
- Proposed verification: OAIF-VER-C083 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C014, OAIF-REQ-C015, OAIF-REQ-C016

Comparison of distinct clock domains shall require an applicable declared mapping with reference domain and epoch, validity scope and uncertainty semantics; absent or incompatible mapping shall not establish temporal order.

**Acceptance:** Compare same-domain, unmapped, incompatible-reference and overlapping uncertainty interval examples; assert order only within the declared supported mapping semantics. Independently validate calibration before claiming physical timing.

**Change review:** One cross-clock comparison guard; absence of applicable mapping or overlapping bounds must not imply strict order. Calibration trust separate.


## OAIF-REQ-C084 — Sequence rejection effects

- Target: 1.0.0; applicability: sequence; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C084 (test); NOT VERIFIED
- Needs: OAIF-NEED-C005; clause: OAIF-CL-C005
- Proposed design prerequisites: OAIF-REQ-C017, OAIF-REQ-C005

A sequencing profile shall specify the state effects of rejected sequence records.

**Acceptance:** Submit duplicate and stale synthetic records; verify subsequent valid records observe only permitted state effects.


## OAIF-REQ-C085 — Discovery identity

- Target: 1.0.0; applicability: service; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C085 (test); NOT VERIFIED
- Needs: OAIF-NEED-C006; clause: OAIF-CL-C006
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C019, OAIF-REQ-C021

A supported service discovery profile shall identify the exact advertised contract revisions and availability state.

**Acceptance:** Exercise a synthetic static or dynamic discovery provider and verify declared identity, unavailable state and unsupported revision handling.


## OAIF-REQ-C086 — Publication lifecycle

- Target: 1.0.0; applicability: communication; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C086 (test); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C005

A publish/subscribe profile shall declare when subscription creation, termination and delivery outcomes take effect.

**Acceptance:** Exercise a synthetic producer and consumer through creation, publication and termination; compare outcomes to the contract.


## OAIF-REQ-C087 — Stream limits

- Target: 1.0.0; applicability: communication; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C087 (test); NOT VERIFIED
- Needs: OAIF-NEED-C007; clause: OAIF-CL-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C005

A streaming profile, if included in the declared release scope, shall specify its applicable capacity and overload behavior.

**Acceptance:** Exercise the declared capacity boundary on an isolated synthetic stream and verify the specified outcome.


## OAIF-REQ-C088 — Composition verification

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C088 (inspection+test); NOT VERIFIED
- Needs: OAIF-NEED-C009; clause: OAIF-CL-C009
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C028, OAIF-REQ-C073

Each supported profile combination shall have verification criteria for cross-profile semantic consistency.

**Acceptance:** Inspect the supported composition matrix and execute representative cross-profile fixtures; unresolved conflicts block its qualification.


## OAIF-REQ-C089 — Release manifest contents

- Target: 1.0.0; applicability: release process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C089 (test+inspection); NOT VERIFIED
- Needs: OAIF-NEED-C010; clause: OAIF-CL-C010
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C032

The release manifest shall identify each included artifact, its revision, digest and applicable provenance or license record.

**Acceptance:** Verify every included artifact against the manifest and reject missing, mismatched or unlisted artifacts according to packaging rules.


## OAIF-REQ-C090 — Overlap disposition

- Target: pre-freeze; applicability: requirements process; draft metadata revision: 0.1.0-draft.1
- Proposed verification: OAIF-VER-C090 (inspection); NOT VERIFIED
- Needs: OAIF-NEED-C016; clause: OAIF-CL-C016
- Proposed design prerequisites: OAIF-REQ-C049

Each proposed new portable contract shall record whether existing public specifications can meet its intended semantics.

**Acceptance:** Inspect each proposal for reviewed alternatives, source version, known limitations and justification for new semantics or a mapping.


## Open review gates

All 20 existing conflict/overlap records remain open. Direct stakeholder validation, global standards/rights assessment, caller audit, independently reviewed necessity and acceptance coverage remain outstanding. No authority transfer, approved baseline or release decision.
