# Contributing to OAIF

OAIF is contract-only. Contributions must improve the normative contract language, schemas, declarative mappings, portable conformance vectors, documentation, governance or optional offline validation support.

Do not add production runtimes, middleware, drivers, hardware integration, deployment code, generated SDKs or product-specific qualification to this repository. Put realization work in ZARC, ZARC-Studio, OAIF-verification or another explicitly named external repository.

## Before opening a pull request

- Keep one authoritative definition for each contract concept.
- Use explicit versioned identifiers and exact source provenance.
- Add or update a portable expected-result vector for changed semantics.
- State limitations and unsupported behavior.
- Keep documentation synchronized with the current tree.
- Do not claim external interoperability from local validation.
- Do not commit build output, caches, credentials, generated binaries or vendor SDKs.

## Release inventory

The current candidate inventory is governance/baseline-5.0.0.json. It excludes the manifest itself and must be regenerated whenever the tracked contract tree changes. The manifest is an integrity record, not release approval.

## Review standard

A machine check demonstrates only the checked property. Independent review, rights clearance, and exact-SHA release authorization are separate governance records. A pull request is not a release until the applicable gates are cleared.
