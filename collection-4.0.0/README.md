# OAIF 4.0.0 — universal interface collection development candidate

**Development branch; not a frozen or normative release.** Parent: OAIF main `ecc5732910b31f8d948769e92dbae208250ad9d4`. Existing 3.0.0 source and approval artifacts are preserved unchanged. The collection revision is 4.0.0; its native declaration dialect remains `oaif/3.0.0` until the separate 4.0 grammar review agrees changes. This is not a relabelled 4.0 parser or a consumer migration.

## Architecture

Twenty-five modular native OAIF contracts expose typed observations and optional change events for 205 feature records (169 roadmap and 36 supplementary vehicle-domain profiles): vehicle semantics, runtime/lifecycle, engineering twins, ecosystem, emerging concepts and four foundational categories. The properties are **optional capabilities**, read-only; events do not confer delivery, real-time or execution guarantees. A provider and consumer independently negotiate which contracts/members they support. No physical actuator commands, network access, entitlement changes, ECU programming or real-world deployment is implemented or authorized.

Each property and event has an identical bounded record with:
- subject and source identifiers, source revision, clock domain and exact nanosecond timestamp. Opaque identifiers must be nonempty and scoped to the issuing authority; they are not authentication or permission. Clock domains are not interchangeable; cross-clock correlation and freshness require an agreed profile.
- a discriminated content union: `available` contains every domain-specific field, `unavailable` contains an explicit reason (not supported, not observed, stale, not authorized, invalid source, not assessed). No invented zero/default or silent interpretation of missing values.
- required semantic profile reference and exact profile digest, plus observation quality (measured, estimated, simulated, reported, unknown). Quality is source-declared, not independently verified.
- optional evidence reference. A reference does not establish accuracy, authority or safety. A 32-byte digest is a SHA-256 representation, not a signature.
- bounded quantities: exact rational fractions, declared units and integer counters, plus bounded labels, references and lists. Representation bounds are **not** operating limits. Unknown domain vocabulary must not be interpreted by guessing; an agreed versioned domain profile is required for substantive comparison.

The trace register gives each feature's source GitHub issue, original objective and acceptance criteria, native contract ID, member names, field meanings, provisional disposition and open gates. The 406 historical code-audit candidates remain in the companion audit tracker, not mistaken for interface features.

## Develop and validate

From the repository root, install the existing pinned dependencies and run:

```sh
python collection-4.0.0/validate.py
```

This independently checks the exact 205 feature ID inventory and all inherited binding targets, trace/contract correspondence, declaration grammar and every observation member/event with synthetic available and unavailable values and negative tests (unknown fields, missing fields, wrong enum, invalid identity or digest, bounds). It also checks simple declared cross-field relationships. It does not execute software on a vehicle or qualify native bindings. Synthetic examples are generated deterministically by the verifier, not captured from a vehicle.

## Final interface admission gate

1. Reconcile all 205 source issues against actual code and requirements; preserve old IDs and overlapping source work. Review each provisional field dictionary, enum vocabulary, unit, optionality, uncertainty, time and version semantics with independent domain experts.
2. Select shared types, lifecycle state machines, operations/actions and async, real-time, streaming, dataflow, resource, assurance, authorization and failure profiles where justified by the source feature. Read-only observations in this increment are deliberately not full behavior contracts. Develop domain-specific command semantics only after independent hazard and authority review.
3. Prove native adapter semantics and independent implementation compatibility; explicitly mark loss, unsupported or unassessed mappings. Map relevant standards using edition-pinned, authorized material. No proprietary compatibility or compliance claims.
4. Review the 4.0 dialect, extension governance, namespace registry, semantic normalization, canonicalization, compatibility and migration rules. Unknown mandatory semantics must fail closed; informational extensions must not change behavior. Prefer versioned additive profiles over hard-coded future technologies.
5. Update the independent 4.0 specification, requirements, tests, binding program, SDKs and review manifest only after agreed scope; measure full CI and external qualification gates. Keep frozen 3.0 historical manifest unchanged and do not use its integrity or historic test results as evidence for this branch. Current collection is not admitted for ZARC or Studio production use.
6. Obtain owner approval and separate independent safety, security, privacy, licensing, hardware and cross-platform evidence before any normative freeze or release. No claim that every imaginable future feature is covered; record new features and mappings as research evolves.

## Inventory

See [manifest.json](manifest.json), `contracts/` and `trace/`. Each new proposed collection revision must use the exact same ID-to-contract trace discipline.

## Standards and interface clarity review

See [standards-crosswalk.json](standards-crosswalk.json): publisher catalogue evidence, candidate per-feature families and all 120 inherited technology/region targets; no target silently dropped or marked qualified. The 36 supplemental profiles resolve coarse domain representation gaps; all 169 original roadmap IDs remain. Each trace item distinguishes producer, consumer, unavailable data, event and behavior boundaries.

## Executable offline engineering study service

The [study provider](study/README.md) supplies four typed calculations and a cooperative local action with a native OAIF contract, CLI, examples, and executable conformance tests. It is an initial implementation increment, not a production binding or proof that the linked roadmap features are complete.

## Local catalogue authoring API

`authoring.py` provides a complete, read-only view over the 205 tracked draft observation records: ordered search, detailed descriptions, full native contract export, exact summary and deterministic Markdown documentation. This indexes declarations; it does not discover running services or declare binding conformance.

```sh
python collection-4.0.0/authoring.py summary
python collection-4.0.0/authoring.py list --query battery
python collection-4.0.0/authoring.py describe VD-16
python collection-4.0.0/authoring.py contract ST-N02
python collection-4.0.0/authoring.py documentation --query battery
python collection-4.0.0/test_authoring.py
```

## Independent 4.0 offline dialect

See [dialect4/README.md](dialect4/README.md) for the separate 4.0 grammar, checker, schema, materialized structural projection of all existing observations/events, local JSON/CSV representation adapters, Python/JavaScript SDK emitters and four local calculations with typed request/result checking. The prior 3.0-dialect collection and action are retained for comparison. These files are a development candidate, not full behavioral interoperability or qualification.

The independent 4.0 dialect now includes explicit cooperative study actions, bounded sample series, extended data types and local XML/JSON-lines representation adapters. See the [behavior and file representation tests](dialect4/test_behavior.py). No transport qualification or domain runtime authority is implied.
