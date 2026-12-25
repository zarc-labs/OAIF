# OAIF 4.0.0 — universal interface collection development candidate

**Development branch; not a frozen or normative release.** Parent: OAIF main `ecc5732910b31f8d948769e92dbae208250ad9d4`. Existing 3.0.0 source and approval artifacts are preserved unchanged. The collection revision is explicitly 4.0.0. The source collection uses `oaif/3.0.0` declarations, while the independent `dialect4/` implementation uses `oaif/4.0.0` declarations. The two formats are distinct; a checked, limited projection connects their observation/event models. Neither the old parser nor the frozen 3.0.0 release record is relabelled.

## Repository map

| Path | Responsibility |
| --- | --- |
| `contracts/` | 25 source contracts (3.0.0 grammar, 4.0.0 contract revision) |
| `trace/`, `manifest.json` | Feature inventory, trace and source paths |
| `standards-crosswalk.json` | Research-only technology and standards mapping |
| `study/` | Source-dialect study declaration and synthetic example |
| [`dialect4/`](dialect4/README.md) | Independent 4.0.0 grammar, schema, projections, portable conformance corpus, identifier-syntax vocabulary, engineering document mapping, representations and SDK emitters |
| [`test_fixtures/`](test_fixtures/README.md) | Non-normative reference implementations, used only for regression |
| `authoring.py`, `validate.py` | Catalogue and source collection verification |
| `generate_engineering.py` | Non-portable authoring of the identifier-syntax vocabulary and document mapping from the pinned source schemas |
| `run_checks.py` | Unified verification entry point; the five unittest suites moved into the discovery root on 2026-12-23 under owner decision F-6, so the required consolidated job runs them |
| [Historical review disposition](../governance/relocation/retired-artifacts.json) | Earlier review reports are archived by immutable source revision and digest; the current census is maintained under governance. |

The repository root now declares version 4.0.0, while this collection retains the exact 3.0.0 source declarations and independent 4.0.0 projection. The legacy source validator is the pinned main revision, not the current root parser. The root integration exercises are retained as development evidence outside the portable contract-only lane. See the [contract-only boundary](../governance/contract-only-scope.md). No existing evidence is rewritten to claim a 4.0.0 release.

## Architecture

OAIF is an interface and contract specification. Simulation environments and application runtimes are external consumers. The local implementations in `test_fixtures/` are non-normative reference fixtures for testing the declarations, not vehicle software or a simulation lab. Portable conformance cases can be exported for an external virtual lab without a runtime dependency on OAIF.

Run `python collection/dialect4/check_contracts.py` for an independent contract-only check using Python and the existing JSON Schema dependency. It checks the materialized declarations and 918 value cases without an implementation provider or native SDK. The full development suite remains separate.

Twenty-five modular native OAIF contracts expose typed observations and optional change events for 205 feature records (169 roadmap and 36 supplementary vehicle-domain profiles): vehicle semantics, runtime/lifecycle, engineering twins, ecosystem, emerging concepts and four foundational categories. The properties are **optional capabilities**, read-only; events do not confer delivery, real-time or execution guarantees. A future provider and consumer must agree which contracts/members they support; no negotiation protocol is implemented here. No physical actuator commands, network access, entitlement changes, ECU programming or real-world deployment is implemented or authorized.

Each property and event has an identical bounded record with:
- subject and source identifiers, source revision, clock domain and exact nanosecond timestamp. Opaque identifiers must be nonempty and scoped to the issuing authority; they are not authentication or permission. Clock domains are not interchangeable; cross-clock correlation and freshness require an agreed profile.
- a discriminated content union: `available` contains every domain-specific field, `unavailable` contains an explicit reason (not supported, not observed, stale, not authorized, invalid source, not assessed). No invented zero/default or silent interpretation of missing values.
- required semantic profile reference and exact profile digest, plus observation quality (measured, estimated, simulated, reported, unknown). Quality is source-declared, not independently verified.
- optional evidence reference. A reference does not establish accuracy, authority or safety. A 32-byte digest is a SHA-256 representation, not a signature.
- bounded quantities: exact rational fractions, declared units and integer counters, plus bounded labels, references and lists. Representation bounds are **not** operating limits. Unknown domain vocabulary must not be interpreted by guessing; an agreed versioned domain profile is required for substantive comparison.

The trace register gives each feature's source GitHub issue, original objective and acceptance criteria, native contract ID, member names, field meanings, provisional disposition and open gates. The 406 historical code-audit candidates remain in the companion audit tracker, not mistaken for interface features.

## Develop and validate

The source collection remains written in the preserved 3.0.0 grammar and therefore needs the exact source-validator revision recorded by `manifest.json`. From a 4.0.0 checkout, place OAIF main commit `ecc5732910b31f8d948769e92dbae208250ad9d4` in a sibling or temporary directory. With Python 3.12, Node.js and Rust installed, run the same entry point as the 4.0.0 workflow:

```sh
python -m pip install -r requirements.txt
python collection/run_checks.py --oaif-root /path/to/oaif-main-ecc57329
# Independent checks without a legacy checkout:
python collection/run_checks.py --portable
```

This runs layout/version checks, source collection validation, study and catalogue tests, deterministic projection and conformance-corpus verification, and the independent dialect, behavior and engineering identifier test suites. Eight of the ten checks are portable and run without a legacy checkout; the two source-lane checks require the pinned reference revision. The workflow performs a credential-free checkout of that exact source-validator commit; it does not follow a moving branch. Each check executes separately using the current Python interpreter, and the runner stops on the first failure. Individual commands remain supported for debugging. Generated bytecode caches are not deliverables. The layout check rejects unexpected files inside the collection (except Python bytecode cache directories).

The source collection validator independently checks the exact 205 feature ID inventory and all inherited binding targets, trace/contract correspondence, declaration grammar and every observation member/event with synthetic available and unavailable values and negative tests (unknown fields, missing fields, wrong enum, invalid identity or digest, bounds). It also checks simple declared cross-field relationships. It does not execute software on a vehicle or qualify native bindings. Synthetic examples are generated deterministically by the verifier, not captured from a vehicle.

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
python collection/authoring.py summary
python collection/authoring.py list --query battery
python collection/authoring.py describe VD-16
python collection/authoring.py contract ST-N02
python collection/authoring.py documentation --query battery
python tests/test_authoring.py
```

## Independent 4.0 offline dialect

See [dialect4/README.md](dialect4/README.md) for the separate 4.0 grammar, checker, schema, materialized structural projection of all existing observations/events, local JSON, CSV, XML and JSON-lines representation adapters, Python/JavaScript/Rust SDK emitters, a portable conformance corpus and four local calculations with typed request/result checking. The prior 3.0-dialect collection and action are retained for comparison. These files are a development candidate, not full behavioral interoperability or qualification.

The independent 4.0 dialect now includes explicit cooperative study actions, bounded sample series, extended data types and local XML/JSON-lines representation adapters. See the [behavior and file representation tests](../tests/test_behavior.py). No transport qualification or domain runtime authority is implied.

It also includes a measured engineering identifier increment: a closed vocabulary of 26 identifier-syntax classes, a hand-authored `engineering-contract.json` declaration covering every class, a 64-case accept/reject corpus, and a complete field-level mapping of 297 field paths across the 12 ordinary engineering document schemas. Identifier syntax and collection uniqueness are enforced and mirrored in the generated ECMAScript checker; equivalence to the source patterns is proved as soundness plus completeness-within-declared-caps, with the narrowing disclosed rather than claimed as language equality. The agreed upper bounds for the unbounded source formats are **not** invented — they are recorded as `OPEN` owner decisions. See the [engineering identifier syntax](dialect4/README.md#engineering-identifier-syntax) section.
