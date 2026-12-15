# OAIF System Requirements Specification — candidate review edition

**DRAFT — NOT APPROVED OR FROZEN.** No normative admission, production qualification or release authorization.

Generated from candidates.json and alignment.json. Needs, clauses, prerequisites and release allocations are provisional. All evidence is unverified.

Candidate requirements: 90. Decision references: 140.

## OAIF-CL-C001 — Common semantic foundation

### OAIF-REQ-C001 — Semantic independence

The common semantic foundation shall not mandate any specific operating system, processor, middleware, programming language or product runtime.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-001, OAIF-002, OAIF-003, OAIF-004, OAIF-005, OAIF-006, OAIF-008, OAIF-009, OAIF-125, OAIF-126, OAIF-137
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: none identified
- Acceptance: Inspect normative core and dependency manifests; no mandatory dependency on a named implementation technology.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C002 — Type definitions

Each admitted semantic type shall declare its value domain and validity rules independently of its encoding.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-009, OAIF-012, OAIF-106
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C001
- Acceptance: For every admitted type, inspect domain and validity; evaluate valid and invalid boundaries in applicable representations.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C003 — Quantity semantics

Each physical quantity definition shall identify its dimension, permitted units and conversion semantics.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-012, OAIF-021, OAIF-062
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C002
- Acceptance: For each declared conversion, verify equivalent values and refusal of dimensionally incompatible quantities.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C004 — Contract identity

Each admitted contract revision shall have a stable namespaced identity and immutable semantic revision.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-013, OAIF-016, OAIF-078, OAIF-139
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C001
- Acceptance: Check unique identities and exact revision digests across published manifests.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C005 — Refusal semantics

Each operation shall specify its semantic refusal outcomes and any permitted state effects.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-014, OAIF-136
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C002
- Acceptance: Exercise each documented refusal; verify observed state effects equal the contract.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C006 — Canonical metamodel

The canonical semantic model shall identify the authoritative definition for each generated artifact.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-010, OAIF-095
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004, OAIF-REQ-C005
- Acceptance: Regenerate selected artifacts twice from identical pinned inputs and compare output digests and origin references.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C007 — Authority distinction

A contract shall distinguish semantic validity, provenance and authorization where applicable.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-037, OAIF-038, OAIF-057, OAIF-136
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C005
- Acceptance: Inspect authority rules; verify that valid data alone does not grant permission where authorization is required.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C076 — Semantic contract fields

The semantic metamodel shall define the required fields and explicit not-applicable disposition for each contract attribute.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-009, OAIF-010, OAIF-106, OAIF-136
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C007
- Acceptance: Validate a synthetic contract containing every required attribute or permitted not-applicable disposition; reject omitted mandatory attributes.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C077 — Generation provenance

Each generated representation shall identify its source semantic revision and generator revision.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-010, OAIF-095
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C006, OAIF-REQ-C004
- Acceptance: Regenerate from a pinned source and generator and verify that the recorded identities match the actual inputs.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C078 — Conversion loss

A conversion outside its declared exact representability domain shall have an explicitly specified rounding, loss indication or refusal outcome.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-012, OAIF-014, OAIF-020
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C003, OAIF-REQ-C005
- Acceptance: Exercise exact, inexact and out-of-domain conversion cases against the declared rule; prohibit silent unreported loss.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C079 — Error mapping

Each binding mapping shall identify how its exposed error outcomes correspond to semantic contract outcomes.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-014, OAIF-018, OAIF-136
- Candidate needs: OAIF-NEED-C001
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C027
- Acceptance: For each declared semantic outcome, verify the binding returns the mapped outcome without ambiguous success.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C002 — Capability composition

### OAIF-REQ-C008 — Profile declaration

Each capability profile shall declare its mandatory dependencies and compatible versions.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-002, OAIF-008, OAIF-028, OAIF-137, OAIF-138
- Candidate needs: OAIF-NEED-C002
- Proposed design prerequisites: OAIF-REQ-C004
- Acceptance: Resolve each declared combination against the registry; reject a missing or incompatible required dependency.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C009 — Composition validation

The profile composition validator shall reject a combination that violates a declared incompatibility.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-050, OAIF-138
- Candidate needs: OAIF-NEED-C002
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C005
- Acceptance: Evaluate a positive case and every declared incompatibility against a version-pinned registry.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C010 — Unselected profiles

An implementation claiming a selected profile set shall not require runtime components solely for unselected profiles.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-008, OAIF-137, OAIF-138
- Candidate needs: OAIF-NEED-C002
- Proposed design prerequisites: OAIF-REQ-C008
- Acceptance: Inspect dependency closure and run a minimal configuration without unselected runtime components.
- Verification method: demonstration
- Evidence: NOT_VERIFIED

### OAIF-REQ-C080 — Version-scoped features

Each optional profile feature shall identify the contract revisions in which its semantics are defined.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-016, OAIF-028, OAIF-138
- Candidate needs: OAIF-NEED-C002
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C008
- Acceptance: Validate feature declarations against pinned profile revisions; reject unknown feature-revision pairs.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C081 — Allocation independence

A profile that declares static allocation support shall identify its required storage and initialization assumptions without requiring a heap.

- Applicability: core
- Target: 1.0.0
- Decisions: OAIF-008, OAIF-025, OAIF-137
- Candidate needs: OAIF-NEED-C002
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C010, OAIF-REQ-C026
- Acceptance: Inspect declared resource assumptions and execute its applicable conformance cases in a representative no-heap configuration.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

## OAIF-CL-C003 — Numerical semantics

### OAIF-REQ-C011 — Numerical behavior

Each numerical operation shall define rounding, overflow and invalid-input outcomes for its declared value domain.

- Applicability: numeric
- Target: 1.0.0
- Decisions: OAIF-012, OAIF-107
- Candidate needs: OAIF-NEED-C003
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C005
- Acceptance: Execute boundary and invalid-input vectors in every claimed representation and binding.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C004 — Observations and representations

### OAIF-REQ-C012 — Observation identity

Each typed observation shall identify its quantity and declared type revision.

- Applicability: observation
- Target: 1.0.0
- Decisions: OAIF-021, OAIF-107
- Candidate needs: OAIF-NEED-C004
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C003, OAIF-REQ-C004
- Acceptance: Verify that unknown or incompatible quantity/type pairs refuse admission.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C013 — Unavailable values

An unavailable observation shall be distinguishable from an available zero-valued observation.

- Applicability: observation
- Target: 1.0.0
- Decisions: OAIF-009, OAIF-012, OAIF-021
- Candidate needs: OAIF-NEED-C004
- Proposed design prerequisites: OAIF-REQ-C012, OAIF-REQ-C005
- Acceptance: Validate available-zero and unavailable cases; unavailable shall not be silently interpreted as zero.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C025 — Representation fidelity

Each declared representation mapping shall preserve the semantic value within its stated representable domain.

- Applicability: representation
- Target: 1.0.0
- Decisions: OAIF-020, OAIF-095, OAIF-107
- Candidate needs: OAIF-NEED-C004
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004
- Acceptance: Round-trip boundary and representative values; verify semantic equality and explicit behavior outside domain.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C072 — Structured observation semantics

Each supported structured observation type shall declare field identities, presence rules and field value semantics.

- Applicability: representation
- Target: 1.0.0
- Decisions: OAIF-020, OAIF-021, OAIF-136
- Candidate needs: OAIF-NEED-C004
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C012, OAIF-REQ-C025
- Acceptance: Validate representative records including absent required fields, optional fields and invalid values against the declared type.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C082 — Observation provenance

An observation profile shall specify which producer and configuration identity claims are carried with a value and their provenance limitations.

- Applicability: observation
- Target: 1.0.0
- Decisions: OAIF-021, OAIF-062, OAIF-136
- Candidate needs: OAIF-NEED-C004
- Proposed design prerequisites: OAIF-REQ-C007, OAIF-REQ-C012
- Acceptance: Validate representative observations with complete, absent and inconsistent provenance according to the profile; verify no inferred authenticity.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C005 — Time, identity and sequencing

### OAIF-REQ-C014 — Clock context

Every comparable timestamp shall identify its clock domain and continuity epoch.

- Applicability: time
- Target: 1.0.0
- Decisions: OAIF-022, OAIF-107
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C004
- Acceptance: Test comparisons across equal and unequal domain/epoch contexts; refuse unsupported comparison.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C015 — Clock quality

Each time profile shall define how clock quality affects permitted timestamp use.

- Applicability: time
- Target: 1.0.0
- Decisions: OAIF-022, OAIF-050
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C014
- Acceptance: Verify synchronized, holdover, local and lost cases according to the declared profile, including invalid freshness comparison.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C016 — Uncertainty mapping

A time representation mapping shall not silently narrow a declared uncertainty value.

- Applicability: time
- Target: 1.0.0
- Decisions: OAIF-022, OAIF-020
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C014, OAIF-REQ-C025
- Acceptance: Test minimum, maximum and unrepresentable uncertainty; require preservation or explicit refusal/loss disposition.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C017 — Sequence scope

The sequencing profile shall define the identity context within which ordering is asserted.

- Applicability: sequence
- Target: 1.0.0
- Decisions: OAIF-021, OAIF-022, OAIF-107
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C014
- Acceptance: Test duplicate and regressing sequence values and independent contexts.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C018 — Continuity reset

A sequencing profile shall define restart, counter exhaustion and epoch replacement behavior.

- Applicability: sequence
- Target: 1.0.0
- Decisions: OAIF-022, OAIF-139
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C017
- Acceptance: Exercise each applicable transition; verify no implicit reuse of an invalid continuity context.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C083 — Cross-domain comparison

A time profile shall prohibit comparison of distinct clock domains unless an applicable declared mapping is available.

- Applicability: time
- Target: 1.0.0
- Decisions: OAIF-022, OAIF-050
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C014, OAIF-REQ-C015, OAIF-REQ-C016
- Acceptance: Test same-domain comparison, distinct domains without mapping and an applicable synthetic mapping with documented uncertainty.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C084 — Sequence rejection effects

A sequencing profile shall specify the state effects of rejected sequence records.

- Applicability: sequence
- Target: 1.0.0
- Decisions: OAIF-022, OAIF-107
- Candidate needs: OAIF-NEED-C005
- Proposed design prerequisites: OAIF-REQ-C017, OAIF-REQ-C005
- Acceptance: Submit duplicate and stale synthetic records; verify subsequent valid records observe only permitted state effects.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C006 — Services and compatibility

### OAIF-REQ-C019 — Lifecycle transitions

The service lifecycle profile shall specify permitted transitions and refusal effects.

- Applicability: service
- Target: 1.0.0
- Decisions: OAIF-024, OAIF-107
- Candidate needs: OAIF-NEED-C006
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005
- Acceptance: Exercise allowed and forbidden transitions from each declared state.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C020 — Service dependencies

The service profile shall define the effects of dependency readiness loss on dependent services.

- Applicability: service
- Target: 1.0.0
- Decisions: OAIF-024, OAIF-138
- Candidate needs: OAIF-NEED-C006
- Proposed design prerequisites: OAIF-REQ-C019, OAIF-REQ-C008
- Acceptance: Verify declared dependency-loss behavior and explicit recovery against a service graph.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C021 — Revision negotiation

A negotiation result shall identify the mutually accepted semantic revision, representation and feature set.

- Applicability: compatibility
- Target: 1.0.0
- Decisions: OAIF-016, OAIF-020, OAIF-024, OAIF-139
- Candidate needs: OAIF-NEED-C006
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C008, OAIF-REQ-C025
- Acceptance: Test compatible offers and incompatible revisions, representations and required features; verify exact selected identity or refusal.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C022 — Compatibility dimensions

Each proposed contract revision change shall record a compatibility disposition for applicable semantic, source, ABI, wire, behavioral and timing dimensions.

- Applicability: compatibility
- Target: 1.0.0
- Decisions: OAIF-016, OAIF-081, OAIF-139
- Candidate needs: OAIF-NEED-C006
- Proposed design prerequisites: OAIF-REQ-C004
- Acceptance: Inspect change records and corresponding regression evidence; missing applicable dispositions block approval.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C085 — Discovery identity

A supported service discovery profile shall identify the exact advertised contract revisions and availability state.

- Applicability: service
- Target: 1.0.0
- Decisions: OAIF-024, OAIF-107
- Candidate needs: OAIF-NEED-C006
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C019, OAIF-REQ-C021
- Acceptance: Exercise a synthetic static or dynamic discovery provider and verify declared identity, unavailable state and unsupported revision handling.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C007 — Communication and external mappings

### OAIF-REQ-C023 — Communication behavior

Each essential communication contract shall specify its applicable delivery and ordering guarantees independently of transport.

- Applicability: communication
- Target: 1.0.0
- Decisions: OAIF-019, OAIF-020, OAIF-063, OAIF-107
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005
- Acceptance: Run shared behavior fixtures on each claimed mapping and record deviations or unsupported guarantees.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C024 — Request completion

A request-response contract shall define the permitted terminal outcomes and cancellation behavior.

- Applicability: communication
- Target: 1.0.0
- Decisions: OAIF-019, OAIF-026
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C005
- Acceptance: Exercise successful, refused and cancelled requests and applicable late completion cases.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C051 — Vehicle network mappings

Each proposed vehicle-network mapping shall declare which semantic operations and guarantees are preserved, restricted or unsupported.

- Applicability: vehicle network mapping
- Target: future
- Decisions: OAIF-031, OAIF-020, OAIF-063
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C025
- Acceptance: For each declared mapping, inspect the capability table and execute fixtures for supported and unsupported behavior.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C053 — AUTOSAR mapping boundary

Each proposed AUTOSAR Classic or Adaptive mapping shall declare the exact external version, mapped OAIF revision and semantic limitations.

- Applicability: AUTOSAR mapping
- Target: future
- Decisions: OAIF-060, OAIF-007
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C025
- Acceptance: Inspect mapping identity, rights disposition and evidence of preserved semantics before admission.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C054 — POSIX optionality

A POSIX mapping shall not introduce POSIX requirements into the universal semantic foundation.

- Applicability: POSIX mapping
- Target: future
- Decisions: OAIF-061, OAIF-006
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C001, OAIF-REQ-C010
- Acceptance: Inspect dependency closure of core and non-POSIX profiles; demonstrate no POSIX requirement attributable to the optional mapping.
- Verification method: inspection+demonstration
- Evidence: NOT_VERIFIED

### OAIF-REQ-C086 — Publication lifecycle

A publish/subscribe profile shall declare when subscription creation, termination and delivery outcomes take effect.

- Applicability: communication
- Target: 1.0.0
- Decisions: OAIF-019, OAIF-023, OAIF-107
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C005
- Acceptance: Exercise a synthetic producer and consumer through creation, publication and termination; compare outcomes to the contract.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C087 — Stream limits

A streaming profile, if included in the declared release scope, shall specify its applicable capacity and overload behavior.

- Applicability: communication
- Target: 1.0.0
- Decisions: OAIF-019, OAIF-023, OAIF-107
- Candidate needs: OAIF-NEED-C007
- Proposed design prerequisites: OAIF-REQ-C023, OAIF-REQ-C005
- Acceptance: Exercise the declared capacity boundary on an isolated synthetic stream and verify the specified outcome.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C008 — Hardware, bindings, execution and resources

### OAIF-REQ-C026 — Resource evidence

Each release profile claiming bounded resource or timing behavior shall publish its measured or analyzed bound with conditions and limitations.

- Applicability: applicable profiles
- Target: 1.0.0
- Decisions: OAIF-008, OAIF-023, OAIF-025, OAIF-052, OAIF-112, OAIF-127
- Candidate needs: OAIF-NEED-C008
- Proposed design prerequisites: OAIF-REQ-C008
- Acceptance: Inspect evidence and compare observed/analyzed results to every declared bound on identified targets.
- Verification method: analysis+test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C027 — Binding scope

Each qualified language binding shall declare the supported semantic revisions, target/toolchain scope and applicable ABI claims.

- Applicability: selected bindings
- Target: 1.0.0
- Decisions: OAIF-018, OAIF-027, OAIF-097, OAIF-098, OAIF-109, OAIF-110
- Candidate needs: OAIF-NEED-C008
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C025
- Acceptance: Build and install on each declared target and run shared applicable vectors; report unsupported combinations.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C036 — Capability declaration

A hardware capability contract shall declare supported operations and operational constraints independently of driver implementation.

- Applicability: hardware
- Target: future
- Decisions: OAIF-017, OAIF-030
- Candidate needs: OAIF-NEED-C008
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C008
- Acceptance: Compare declared capabilities with conformance fixtures on representative providers.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C042 — Execution guarantees

An execution profile shall declare the ordering and concurrency guarantees it claims independently of scheduling mechanism.

- Applicability: execution
- Target: future
- Decisions: OAIF-023, OAIF-025, OAIF-026
- Candidate needs: OAIF-NEED-C008
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C008
- Acceptance: Run applicable ordering and completion fixtures; document resource and timing scope.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C071 — Execution provider scope

Each proposed virtual execution provider mapping shall declare its supported execution model and excluded guarantees.

- Applicability: virtual execution mapping
- Target: future
- Decisions: OAIF-017, OAIF-026, OAIF-028, OAIF-039
- Candidate needs: OAIF-NEED-C008
- Proposed design prerequisites: OAIF-REQ-C042, OAIF-REQ-C043
- Acceptance: Inspect provider description and test representative lifecycle and time behavior within stated scope.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

## OAIF-CL-C009 — Conformance and verification

### OAIF-REQ-C028 — Verification trace

Each applicable normative release requirement shall link to a verification method, acceptance criterion and revision-bound outcome.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-045, OAIF-046, OAIF-049, OAIF-050, OAIF-054, OAIF-101, OAIF-114
- Candidate needs: OAIF-NEED-C009
- Proposed design prerequisites: OAIF-REQ-C048
- Acceptance: Validate trace completeness and executed evidence for all applicable release requirements; fail if missing.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C029 — Independent implementation

Each contract proposed for normative admission shall have evidence from at least two separately developed implementations, including applicable interoperability evidence.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-047, OAIF-048, OAIF-058, OAIF-111
- Candidate needs: OAIF-NEED-C009
- Proposed design prerequisites: OAIF-REQ-C028
- Acceptance: Independent reviewer inspects implementation independence and exact-revision results; no admission with missing evidence.
- Verification method: independent review
- Evidence: NOT_VERIFIED

### OAIF-REQ-C030 — Offline conformance

The basic conformance kit shall be executable without a ZARC or ZARC-Studio checkout or an active network connection after documented dependencies are provisioned.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-053, OAIF-068, OAIF-097
- Candidate needs: OAIF-NEED-C009
- Proposed design prerequisites: OAIF-REQ-C028
- Acceptance: Execute the kit from a clean disconnected environment using the pinned dependency bundle.
- Verification method: demonstration
- Evidence: NOT_VERIFIED

### OAIF-REQ-C031 — Conformance scope

Each conformance declaration shall identify its exact qualified profiles, versions, environments, evidence level and limitations.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-051, OAIF-052, OAIF-055, OAIF-056, OAIF-057
- Candidate needs: OAIF-NEED-C009
- Proposed design prerequisites: OAIF-REQ-C028
- Acceptance: Inspect declaration and supporting evidence; reject unqualified claims of product safety or broader platform support.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C073 — Negative and boundary coverage

Each applicable normative contract verification plan shall identify negative and boundary cases with expected outcomes.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-049, OAIF-050, OAIF-054
- Candidate needs: OAIF-NEED-C009
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C028
- Acceptance: Inspect verification coverage and run the applicable fixtures; unresolved coverage gaps block admission.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C088 — Composition verification

Each supported profile combination shall have verification criteria for cross-profile semantic consistency.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-050, OAIF-056, OAIF-101
- Candidate needs: OAIF-NEED-C009
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C028, OAIF-REQ-C073
- Acceptance: Inspect the supported composition matrix and execute representative cross-profile fixtures; unresolved conflicts block its qualification.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

## OAIF-CL-C010 — Governance, rights and release

### OAIF-REQ-C032 — Rights gate

A contract shall not be normatively admitted until artifact-specific rights and contribution provenance have been reviewed and recorded.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-007, OAIF-069, OAIF-074, OAIF-075, OAIF-076, OAIF-077, OAIF-080
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: none identified
- Acceptance: Inspect recorded rights disposition and authorized review; missing or restricted unresolved rights block admission.
- Verification method: independent review
- Evidence: NOT_VERIFIED

### OAIF-REQ-C033 — Review gate

Promotion of a proposed normative change shall require the documented independent review and applicable verification gates.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-082, OAIF-088, OAIF-103, OAIF-104, OAIF-117
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: OAIF-REQ-C032
- Acceptance: Inspect enforced branch rules and actual review/check evidence; absence blocks promotion.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C034 — Release authority

A normative release shall require explicit approval of the exact immutable artifact manifest after applicable qualification gates pass.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-058, OAIF-083, OAIF-084, OAIF-088, OAIF-094, OAIF-105, OAIF-113, OAIF-115, OAIF-119, OAIF-120
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: OAIF-REQ-C028, OAIF-REQ-C029, OAIF-REQ-C030, OAIF-REQ-C031, OAIF-REQ-C032, OAIF-REQ-C033, OAIF-REQ-C089
- Acceptance: Inspect exact manifest, provenance, applicable checks and accountable authorization; confirm blocked state if any gate missing.
- Verification method: independent review
- Evidence: NOT_VERIFIED

### OAIF-REQ-C055 — Participation governance

The technical governance process shall publish participation and decision rules that do not grant an unreviewable veto to a particular vendor.

- Applicability: governance process
- Target: pre-freeze
- Decisions: OAIF-066, OAIF-073, OAIF-079
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: none identified
- Acceptance: Inspect published decision, review and conflict rules and verify documented resolution authority.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C056 — Implementation access terms

The release shall publish artifact-specific terms permitting eligible open-source and proprietary implementations, subject to recorded rights dispositions.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-067, OAIF-068, OAIF-069
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: OAIF-REQ-C032
- Acceptance: Inspect approved terms and rights records for each admitted artifact; unresolved implementation restrictions block admission.
- Verification method: independent review
- Evidence: NOT_VERIFIED

### OAIF-REQ-C060 — Material decision records

Each material technical conflict or change proposal shall record alternatives, rationale, decision authority and unresolved objections.

- Applicability: governance process
- Target: pre-freeze
- Decisions: OAIF-079, OAIF-081, OAIF-132
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: none identified
- Acceptance: Inspect all material conflict entries for required fields and disposition; unresolved material conflicts block affected approval.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C061 — Coordinated issue handling

OAIF shall publish a coordinated issue-reporting and maintenance policy identifying supported versions, reporting channels and correction lifecycle.

- Applicability: maintenance process
- Target: 1.0.0
- Decisions: OAIF-085
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: OAIF-REQ-C022
- Acceptance: Inspect published policy and review a synthetic issue lifecycle record against it.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C062 — Funding independence

The governance policy shall declare how funding-related conflicts of interest are disclosed and handled.

- Applicability: governance process
- Target: pre-freeze
- Decisions: OAIF-086
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: none identified
- Acceptance: Inspect published funding and conflict rules and the decision procedure for a hypothetical sponsor conflict.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C089 — Release manifest contents

The release manifest shall identify each included artifact, its revision, digest and applicable provenance or license record.

- Applicability: release process
- Target: 1.0.0
- Decisions: OAIF-084, OAIF-113
- Candidate needs: OAIF-NEED-C010
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C032
- Acceptance: Verify every included artifact against the manifest and reject missing, mismatched or unlisted artifacts according to packaging rules.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

## OAIF-CL-C011 — Migration and evolution

### OAIF-REQ-C035 — Consumer cutover

A migrated downstream contract shall retain its existing authority until exact admitted OAIF revision compatibility and rollback evidence are accepted.

- Applicability: consumer adoption
- Target: after admission
- Decisions: OAIF-015, OAIF-087, OAIF-090, OAIF-099, OAIF-108, OAIF-116, OAIF-133
- Candidate needs: OAIF-NEED-C011
- Proposed design prerequisites: OAIF-REQ-C022, OAIF-REQ-C034
- Acceptance: Inspect consumer mappings, caller review, migration test results and accepted authority transfer decision.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C066 — Profile evolution

Each post-foundation profile proposal shall identify dependencies on existing semantic revisions and the impact on stable core contracts.

- Applicability: release process
- Target: future
- Decisions: OAIF-118, OAIF-028
- Candidate needs: OAIF-NEED-C011
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C022
- Acceptance: Inspect change proposal and compatibility disposition before admission.
- Verification method: inspection
- Evidence: NOT_VERIFIED

## OAIF-CL-C012 — Vehicle control and diagnostics

### OAIF-REQ-C037 — Control authority

An applicable control contract shall define preconditions and authorization boundaries for requests that could change physical state.

- Applicability: vehicle control
- Target: future
- Decisions: OAIF-029, OAIF-037, OAIF-038
- Candidate needs: OAIF-NEED-C012
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C007, OAIF-REQ-C036
- Acceptance: Review safety and authorization obligations; verify refusal behavior using isolated synthetic test fixtures.
- Verification method: independent review+test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C038 — Diagnostic status

A diagnostic contract shall distinguish fault identity, lifecycle state and observation validity.

- Applicability: diagnostics
- Target: future
- Decisions: OAIF-032, OAIF-033, OAIF-041
- Candidate needs: OAIF-NEED-C012
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C007
- Acceptance: Test state transitions and ambiguous/unavailable status cases.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C069 — Diagnostic mapping

A proposed diagnostic mapping shall identify which fault and diagnostic metadata semantics are equivalent and which require explicit limitations.

- Applicability: diagnostic mapping
- Target: future
- Decisions: OAIF-032, OAIF-063, OAIF-064
- Candidate needs: OAIF-NEED-C012
- Proposed design prerequisites: OAIF-REQ-C038
- Acceptance: Compare declared mapping against representative benign diagnostic metadata fixtures; record unmapped semantics.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

## OAIF-CL-C013 — Persistence, configuration and deployment

### OAIF-REQ-C039 — Persistence guarantees

A persistence profile shall declare the durability and consistency guarantees associated with acknowledged operations.

- Applicability: persistence
- Target: future
- Decisions: OAIF-034
- Candidate needs: OAIF-NEED-C013
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005
- Acceptance: Exercise declared failure and recovery cases against the profile's stated guarantees.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C040 — Parameter validation

A configuration profile shall declare parameter types, units, allowed ranges and compatible revisions.

- Applicability: configuration
- Target: future
- Decisions: OAIF-035
- Candidate needs: OAIF-NEED-C013
- Proposed design prerequisites: OAIF-REQ-C002, OAIF-REQ-C003, OAIF-REQ-C004
- Acceptance: Test acceptance of valid parameters and refusal of incompatible or out-of-range values.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C041 — Artifact lifecycle

A deployment profile shall distinguish artifact identity, verification status, activation status and recovery state.

- Applicability: deployment
- Target: future
- Decisions: OAIF-036, OAIF-065
- Candidate needs: OAIF-NEED-C013
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C005, OAIF-REQ-C007
- Acceptance: Validate lifecycle fixtures and inspect applicable product assurance boundaries.
- Verification method: test+inspection
- Evidence: NOT_VERIFIED

## OAIF-CL-C014 — Engineering and simulation

### OAIF-REQ-C043 — Simulation time

A simulation provider profile shall define the relationship between simulation time progression and observation timestamps.

- Applicability: simulation
- Target: future
- Decisions: OAIF-039, OAIF-040, OAIF-064
- Candidate needs: OAIF-NEED-C014
- Proposed design prerequisites: OAIF-REQ-C014, OAIF-REQ-C019
- Acceptance: Exercise pause, progression and reset in a virtual provider and compare declared timestamps.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C044 — Measurement provenance

A measurement record shall identify its quantity, unit, time context, origin and validity.

- Applicability: measurement
- Target: future
- Decisions: OAIF-041, OAIF-064
- Candidate needs: OAIF-NEED-C014
- Proposed design prerequisites: OAIF-REQ-C003, OAIF-REQ-C014
- Acceptance: Test observed, supplied and unavailable cases; reject unsupported conflation of measurement scopes.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C047 — Artifact provenance

An engineering exchange contract shall preserve artifact identity and provenance through supported exchanges.

- Applicability: engineering exchange
- Target: future
- Decisions: OAIF-044, OAIF-064
- Candidate needs: OAIF-NEED-C014
- Proposed design prerequisites: OAIF-REQ-C004, OAIF-REQ-C007
- Acceptance: Round-trip example artifacts and verify identity and provenance or explicit unsupported disposition.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C070 — Requirements exchange identity

A requirements exchange mapping shall preserve stable requirement identities and applicable trace links or declare explicit mapping loss.

- Applicability: requirements exchange mapping
- Target: future
- Decisions: OAIF-044, OAIF-064, OAIF-134
- Candidate needs: OAIF-NEED-C014
- Proposed design prerequisites: OAIF-REQ-C047, OAIF-REQ-C048
- Acceptance: Round-trip a synthetic requirement set with trace relationships and compare identities and links.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C074 — Measurement scope

Resource evidence shall distinguish target measurements, host measurements and supplied samples.

- Applicability: resource measurement
- Target: future
- Decisions: OAIF-041, OAIF-052, OAIF-112
- Candidate needs: OAIF-NEED-C014
- Proposed design prerequisites: OAIF-REQ-C026, OAIF-REQ-C044
- Acceptance: Check representative records and reject claims that host or supplied-sample evidence alone qualifies target bounds.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

## OAIF-CL-C015 — Optional computation and connectivity

### OAIF-REQ-C045 — Accelerator capability

An accelerator profile shall declare supported operation and resource capabilities without prescribing a vendor runtime.

- Applicability: AI/accelerator
- Target: future
- Decisions: OAIF-042
- Candidate needs: OAIF-NEED-C015
- Proposed design prerequisites: OAIF-REQ-C008, OAIF-REQ-C036
- Acceptance: Inspect capability declarations and test supported and unsupported synthetic operations.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C046 — Disconnected operation

An offboard profile shall define behavior when connectivity is unavailable.

- Applicability: edge/offboard
- Target: future
- Decisions: OAIF-043
- Candidate needs: OAIF-NEED-C015
- Proposed design prerequisites: OAIF-REQ-C005, OAIF-REQ-C023
- Acceptance: Exercise disconnection and reconnection; compare state and outcome to declared behavior.
- Verification method: test
- Evidence: NOT_VERIFIED

## OAIF-CL-C016 — Requirements engineering

### OAIF-REQ-C048 — Requirement records

Each candidate requirement shall have a stable identity, source decision, scope, target allocation and verifiable acceptance criterion.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-011, OAIF-092, OAIF-121, OAIF-128, OAIF-134
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: none identified
- Acceptance: Validate required record fields and referenced decisions; distinguish candidate from approved records.
- Verification method: test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C049 — Audit coverage

The requirements review shall record research and repository audit coverage and exclusions at identified source revisions.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-091, OAIF-122, OAIF-124, OAIF-129, OAIF-131, OAIF-135
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: none identified
- Acceptance: Inspect source register, file coverage and documented inaccessible evidence; do not treat path inventory as content audit.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C050 — Baseline freeze

An SRS freeze shall require an explicit approved revision after conflict, completeness and independent quality review.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-130, OAIF-132, OAIF-140
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: OAIF-REQ-C048, OAIF-REQ-C049, OAIF-REQ-C060, OAIF-REQ-C067, OAIF-REQ-C068, OAIF-REQ-C075
- Acceptance: Inspect exact revision, unresolved issue dispositions and authorized approval before setting frozen status.
- Verification method: independent review
- Evidence: NOT_VERIFIED

### OAIF-REQ-C052 — Geographic research coverage

The research register shall record sampled and unsampled stakeholder categories by geographical region.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-059, OAIF-124, OAIF-129
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: OAIF-REQ-C049
- Acceptance: Inspect coverage against the approved geographic scope; every unsampled region or category has an explicit limitation.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C067 — Problem trace

Each candidate requirement shall identify a justified problem or need and an observable outcome relevant to that problem.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-123, OAIF-127, OAIF-128
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: OAIF-REQ-C048
- Acceptance: Inspect requirement-to-need trace and acceptance criterion; missing justification remains a gap.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C068 — Stakeholder evidence classification

The needs catalogue shall distinguish direct stakeholder statements, publicly observed facts and inferred needs.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-122, OAIF-124, OAIF-131
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: OAIF-REQ-C049
- Acceptance: Inspect source classifications and require explicit validation status for inferred needs.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C075 — Dependency analysis

Each requirement proposed for baseline freeze shall declare its prerequisites or an explicit absence of prerequisites.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-128, OAIF-130, OAIF-131, OAIF-140
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: OAIF-REQ-C048
- Acceptance: Verify references and inspect cycles or unresolved dependencies; no unexplained prerequisite remains in the proposed frozen scope.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

### OAIF-REQ-C090 — Overlap disposition

Each proposed new portable contract shall record whether existing public specifications can meet its intended semantics.

- Applicability: requirements process
- Target: pre-freeze
- Decisions: OAIF-007, OAIF-129, OAIF-135
- Candidate needs: OAIF-NEED-C016
- Proposed design prerequisites: OAIF-REQ-C049
- Acceptance: Inspect each proposal for reviewed alternatives, source version, known limitations and justification for new semantics or a mapping.
- Verification method: inspection
- Evidence: NOT_VERIFIED

## OAIF-CL-C017 — Adoption and documentation

### OAIF-REQ-C057 — Authoritative language

Every officially published translation shall identify the authoritative English source revision.

- Applicability: documentation process
- Target: 1.0.0
- Decisions: OAIF-070, OAIF-102
- Candidate needs: OAIF-NEED-C017
- Proposed design prerequisites: OAIF-REQ-C004
- Acceptance: Verify translated views link to the exact source version and cannot silently replace normative authority.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C058 — Recognition claims

Any external standards recognition claim shall identify the recognizing organization, exact scope and verifiable decision.

- Applicability: external recognition
- Target: future
- Decisions: OAIF-071
- Candidate needs: OAIF-NEED-C017
- Proposed design prerequisites: none identified
- Acceptance: Inspect each claim against primary evidence; unsupported claims are absent or explicitly labeled aspirational.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C059 — Runnable demonstrations

Each reference interoperability demonstration shall document exact contract revisions, dependencies and reproduction steps independently of product checkout.

- Applicability: demonstrations
- Target: 1.0.0
- Decisions: OAIF-072, OAIF-100, OAIF-111
- Candidate needs: OAIF-NEED-C017
- Proposed design prerequisites: OAIF-REQ-C028, OAIF-REQ-C030
- Acceptance: Execute the documented example from a clean environment and compare observable semantic results.
- Verification method: demonstration
- Evidence: NOT_VERIFIED

### OAIF-REQ-C065 — Versioned specification portal

The public specification portal shall distinguish admitted, candidate and experimental material and identify exact revision authority.

- Applicability: documentation process
- Target: 1.0.0
- Decisions: OAIF-102, OAIF-134
- Candidate needs: OAIF-NEED-C017
- Proposed design prerequisites: OAIF-REQ-C004
- Acceptance: Inspect index and sample pages, checking release labels, source links and version selection.
- Verification method: inspection
- Evidence: NOT_VERIFIED

## OAIF-CL-C018 — Repository and work-package process

### OAIF-REQ-C063 — Repository ownership

The repository shall maintain an explicit separation of semantic authority, draft artifacts, generated representations, verification and evidence.

- Applicability: development process
- Target: pre-freeze
- Decisions: OAIF-089, OAIF-093, OAIF-094
- Candidate needs: OAIF-NEED-C018
- Proposed design prerequisites: none identified
- Acceptance: Inspect repository ownership and maturity index; each controlled artifact has one authority and an explicit lifecycle status.
- Verification method: inspection
- Evidence: NOT_VERIFIED

### OAIF-REQ-C064 — Work package dependencies

Each implementation work package shall declare prerequisites, deliverables and evidence-based completion criteria.

- Applicability: development process
- Target: pre-freeze
- Decisions: OAIF-096, OAIF-103
- Candidate needs: OAIF-NEED-C018
- Proposed design prerequisites: OAIF-REQ-C048
- Acceptance: Validate work package dependencies and check each closed package against its declared evidence.
- Verification method: inspection+test
- Evidence: NOT_VERIFIED

