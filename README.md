# OAIF · Open Automotive Interface Framework

**6.0.0-rc.1 · specification candidate · publication pending**

Define a portable interface, state which profile constraints apply and reject conversions that lose required meaning. This repository contains declarations, specification text and portable vectors. The [external verifier](https://github.com/zarc-labs/OAIF-verification/tree/db5d0a421dfd52457816a9bf2b4f13b4819bde63/edition6) implements the checks.

## Start small

[Speed](edition6/speed.json) is a complete core declaration. No deployment, AI model or governance record is required.

| Task | Start here |
| --- | --- |
| Author a contract | [Language](edition6/LANGUAGE.md) and [schema](edition6/bundle.schema.json) |
| Define composite data or calls | [Typed sensor example](edition6/typed.json) |
| Compose signals or reconnect a session | [Links](edition6/links.json) and [sessions](edition6/sessions.json) |
| Inspect target subsets | [Mapping examples](edition6/mappings.json) and [tested limits](edition6/INTEGRATION.md) |
| Run conformance checks | [Commands](edition6/README.md) and [CI](.github/workflows/edition6.yml) |
| Audit coverage | [Requirement trace](edition6/trace.json) and [75-item register](edition6/work.json) |
| Review release status | [Manifest](edition6/release.json) and [checklist](RELEASE_CHECKLIST.md) |

## Authority

Only the artifacts designated normative in the [edition manifest](edition6/release.json) define edition 6. The 75-record vehicle profile is an optional benchmark. Its governance, safety and approval examples are synthetic. Test results are scoped to their fixtures and revisions.

Earlier root-level grammar, specifications, bindings, examples, schemas, conformance, extensions and governance data are retained as [edition 5 reference material](https://github.com/zarc-labs/OAIF/tree/f449a24253748631d7f4e4328a13a9897238bc16). They have no edition 6 authority. The migration test reads the legacy temperature example. No published release, independent implementation, certification or hardware qualification is implied.
