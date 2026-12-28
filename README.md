# OAIF — Open Automotive Interface Framework

OAIF is a contract-only specification repository for portable automotive and cyber-physical interfaces.

It defines:

- normative contract language, grammar, schemas and semantic rules;
- identifiers, types, units, interactions, composition and evolution;
- declarative technology mappings and explicit limitations;
- portable conformance vectors and evidence vocabulary;
- scope, governance and reproducible release records.

OAIF does not contain production runtimes, middleware, drivers, deployment systems, generated SDKs, hardware integration or product qualification. Those realizations belong in ZARC, ZARC-Studio, OAIF-verification or another explicitly named implementation repository.

## Repository map

| Area | Purpose |
| --- | --- |
| `grammar/` | Contract grammar and language decisions |
| `specification/` | Normative and explanatory specification text |
| `schemas/` | Machine-readable structural schemas |
| `conformance/` | Portable vectors and conformance statements |
| `bindings/` | Declarative mapping catalog and limitations |
| `examples/` | Small contract-authoring examples |
| `governance/` | Scope, provenance, release gates and evidence records |

## Boundary

A passing OAIF validator proves only that a declaration satisfies the OAIF contract rules checked by that validator. It does not prove runtime behavior, protocol interoperability, hardware behavior, safety certification, security certification or product acceptance.

Claims about a named implementation, native binding, protocol compatibility or qualification are out of
scope for this repository and must be made, if needed, by the realization or verification repository.

## Edition 6 development

Start with the [experimental edition 6 bundle](edition6/README.md). Files outside edition6 retain the edition 5 baseline except for this orientation and the development workflow. Edition 5 inventory and release checks do not authorize this branch.

## Edition 5 baseline

The original baseline is the OAIF 5.0.0 contract-only release candidate. Its local gates authorize contract review
of this repository only; they are not production authorization for any realization.

## Verification

GitHub Actions uses [OAIF-verification](https://github.com/zarc-labs/OAIF-verification) at an immutable revision. See [verification](governance/verification.md) and [edition identities](grammar/identity-token-model.md).
