# Contributing to OAIF

OAIF is contract-only. Contributions must improve the normative contract language, schemas, declarative mappings, portable conformance vectors, documentation, governance or expected results.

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

GitHub Actions derives candidate.json from every tracked blob at the checked revision. See [the edition 6 manifest](edition6/release.json). Classify every new edition6 path and add a passing and a refusal example for each normative rule.

## Review standard

A machine check demonstrates only the checked property. Independent review, rights clearance, and exact-SHA release authorization are separate governance records. A pull request is not a release until the applicable gates are cleared.
