# OAIF 5.0.0 contract requirements

This compact traceability index contains only requirements owned by OAIF. It does not assign work to
runtimes, SDKs, suppliers, products or deployment projects.

## R1 — Contract structure

An OAIF declaration MUST use the published interface schema, contain a stable identifier and version,
and reject unknown fields, duplicate keys, malformed values and unresolved references.

## R2 — Semantic model

Types, members, interactions, outcomes, units, ranges, composition and evolution MUST follow the
normative rules in `specification/core.md`, `specification/semantics.md`, `specification/profiles.md`
and `specification/extensions.md`.

## R3 — Canonical representation

The canonical representation MUST be deterministic, UTF-8, independently digestible and covered by the
portable accept/refuse vectors in `conformance/vectors/`.

## R4 — Declarative bindings

The binding catalog MUST contain only declarative wire mappings with a stated scope. A catalog row is
not a runtime, native binding, protocol-compatibility assertion or qualification result.

## R5 — Reproducible review

The repository MUST provide offline validation, normalization, inspection and baseline verification
without contacting a device, broker, service, supplier system or external implementation.

## R6 — Release boundary

The release candidate MUST pass the local contract audit, binding-catalog integrity check, requirements
traceability check and frozen-baseline verification. These checks authorize contract review only. They
do not constitute independent review, legal clearance, external interoperability, product qualification
or production authorization.

## Traceability

| Requirement | Primary source | Repository check |
| --- | --- | --- |
| R1 | `schemas/interface.schema.json`, `specification/core.md` | `test_contract.py` |
| R2 | `specification/core.md`, `specification/semantics.md`, `specification/profiles.md` | `test_contract_semantics.py`, `test_future_interoperability.py` |
| R3 | `specification/core.md`, `conformance/manifest.json` | `test_wire_encoding.py` |
| R4 | `bindings/catalog.json`, `schemas/binding-catalog.schema.json` | `tools/contract_scope_audit.py` |
| R5 | `oaif/__main__.py`, `tools/` | `test_release_gates.py` |
| R6 | `governance/release-gates.json`, `governance/baseline-5.0.0.json` | `tools/production_readiness.py`, `python -m oaif baseline-verify` |
