# OAIF · Open Automotive Interface Framework

**6.0.1 · specification candidate · publication decision pending**

OAIF is a contract-only specification repository. It owns the portable interface
contract, its declarative mappings, portable conformance vectors, documentation and
governance records. It owns no runtime, SDK, middleware, driver, hardware, deployment
or product qualification; those belong to the realizing project. See
`governance/contract-only-scope.md`.

Define a portable interface, state which profile constraints apply and reject conversions that lose required meaning. This repository contains declarations, specification text and portable vectors. The [external verifier](https://github.com/zarc-labs/OAIF-verification/tree/e46f7f6dbc4040c0819d9e005172fd458fe095f4/edition6) implements the checks.

See the [release notes](RELEASE_NOTES.md) for scope, migration and verification. The [manifest](edition6/release.json) records the publication decision as blocked. A [GitHub release](https://github.com/zarc-labs/OAIF/releases) may exist independently of that decision. The version identifies the proposed payload.

## Start small

[Speed](edition6/speed.json) is a complete core declaration. No deployment, AI model or governance record is required.

| Task | Start here |
| --- | --- |
| Author a contract | [Language](edition6/LANGUAGE.md) and [schema](edition6/bundle.schema.json) |
| Define composite data or calls | [Typed sensor example](edition6/typed.json) |
| Compose signals or reconnect a session | [Links](edition6/links.json) and [sessions](edition6/sessions.json) |
| Explore the virtual zonal reference | [Genesis contract](edition6/genesis-zonal.json) and [migration example](edition6/migrated-temperature.json) |
| Inspect target subsets | [Mapping examples](edition6/mappings.json) and [tested limits](edition6/INTEGRATION.md) |
| Run conformance checks | [Commands](edition6/README.md) and [CI](https://github.com/zarc-labs/OAIF/actions/workflows/edition6.yml) |
| Audit coverage | [Requirement trace](edition6/trace.json) and [75-item register](edition6/work.json) |
| Review release status | [Manifest](edition6/release.json) and [checklist](RELEASE_CHECKLIST.md) |

## Genesis virtual-reference evaluation

The [Genesis declaration](edition6/genesis-zonal.json) is an informative six-node zonal
example, not a runtime or a deployed vehicle. It defines a shared virtual clock, typed
signals, a diagnostic operation and an illustrative reconnect sequence. Start with the
core declaration before selecting the optional integrated benchmark.

Use the [integration guide](edition6/INTEGRATION.md) for admission and migration commands
against the exact verifier revision named in the [edition manifest](edition6/release.json).
Scope any resulting verdict to its revision, fixture and documented subset. External
consumer realization and measurement of physical nodes belong to the realizing projects,
not OAIF. The work register retains broader migration, native consumer and external
exchange dependencies; declaration admission alone does not close them.

The published versioned archive and the moving candidate branch are separate subjects.
For download and evaluation, record which exact release tag or source revision supplied
the files; do not treat a tag as an authorization or apply a historical result to later bytes.
See the [release checklist](RELEASE_CHECKLIST.md) for the applicable decision and evidence
boundaries.

## Authority

Only the artifacts designated normative in the [edition manifest](edition6/release.json) define edition 6. The 75-record vehicle profile is an optional benchmark. Its governance, safety and approval examples are synthetic. Test results are scoped to their fixtures and revisions.

Earlier root-level grammar, specifications, bindings, examples, schemas, conformance, extensions and governance data are retained as [edition 5 reference material](https://github.com/zarc-labs/OAIF/tree/f449a24253748631d7f4e4328a13a9897238bc16). They have no edition 6 authority. The migration test reads the legacy temperature example. A tag or GitHub release does not establish an independent implementation, certification or hardware qualification.
