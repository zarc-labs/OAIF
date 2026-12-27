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
| `oaif/` | Optional offline authoring and validation support |
| `tests/` | Contract-level repository checks |

## Boundary

A passing OAIF validator proves only that a declaration satisfies the OAIF contract rules checked by that validator. It does not prove runtime behavior, protocol interoperability, hardware behavior, safety certification, security certification or product acceptance.

Claims about a named implementation, native binding, protocol compatibility or qualification are out of
scope for this repository and must be made, if needed, by the realization or verification repository.

## Status

This branch is the OAIF 5.0.0 contract-only release candidate. Its local gates authorize contract review
of this repository only; they are not production authorization for any realization.

## Local authoring

Use the packaged authoring command documented by the specification and examples:

```sh
python -m oaif validate examples/temperature.yaml
python -m oaif normalize examples/temperature.yaml
```

The repository must remain independent of any runtime or platform implementation.
