# OAIF known limitations

Measured at `origin/pre-main` = `9d48210b6fa6d75092d448657a5715a930abe3d0` on 2026-12-30. Every count
below was re-derived from this checkout with `git ls-files` and the pinned JSON registers; the commands
are recorded in [../distribution/audit-2026-12-30.md](../distribution/audit-2026-12-30.md). This page
describes what OAIF does **not** establish. It is not an approval, an independent assessment, or a
release authorization, and nothing here waives a gate.

## 1. Scope boundary: interface-only

OAIF owns contract language, schemas, declarative mappings, portable vectors and governance records.
It owns no runtime, SDK, middleware, driver, hardware, deployment or product qualification
([../governance/contract-only-scope.md](../governance/contract-only-scope.md)). Consequently:

- A passing OAIF check attests that a **declaration** is admitted by the declared rules. It does not
  attest that any consumer, broker, bus or ECU behaves accordingly.
- [../bindings/catalog.json](../bindings/catalog.json) carries 15 entries and **all 15** have
  `state: "EXECUTABLE_SLICE"` with `evidence_basis: "HOST_BINDING_ONLY"`. No entry is device-qualified,
  and no row implies protocol compatibility or rights clearance.
- [../bindings/projections.json](../bindings/projections.json) carries 25 projections classified
  `LOSSY` or `CONDITIONAL`; each names the obligation it cannot carry. A projection is a declaration of
  a mapping and its declared loss, not an implemented adapter.

## 2. Obligation classes that cannot be closed in this repository

`governance/enforcement.json` classifies 106 obligations: 56 `SEMANTIC`, 41 `EXTERNAL`, 7 `MANUAL`,
2 `STRUCTURAL`. The 41 `EXTERNAL` and 7 `MANUAL` rows (48 of 106) are not satisfiable by a machine run
in this repository; they require an external act, a device, or a named human reviewer. `MANUAL` rows are
listed with their criteria in [../governance/README.md](../governance/README.md). CI cannot supply them,
and a green run does not close them.

## 3. Edition 6 open work items

`edition6/work.json` is a 75-record register (`OA-01` … `OA-75`). As recorded at this revision in
[../edition6/INTEGRATION.md](../edition6/INTEGRATION.md), admitting the Genesis zonal example does **not**
close `OA-35` (native transport guarantee evidence), `OA-72` (downstream consumer review), `OA-10`
(additional legacy formats and reviewed meanings) or `OA-73` (external witness of wire exchange). Those
four stay open here as a limitation, not as completed work.

## 4. Conformance evidence is bounded, and edition-scoped

- The edition 6 vector set is `edition6/cases.json` (238 records in the integrated candidate: 40 PASS, 198 expected refusals), `edition6/profile-cases.json` and
  `edition6/result-cases.json`. They exercise the pinned bench. Results are scoped to their fixture and
  revision; see [../edition6/README.md](../edition6/README.md).
- The root [../conformance/manifest.json](../conformance/manifest.json) corpus is a **canonicalisation**
  corpus: `profile: "oaif-canonical-json/1"`, `profile_version: "4.0.0"`, 37 vectors (23 `ACCEPT`,
  14 `REFUSE`), all 37 digest pins matching the shipped file bytes at this revision. Its own disclaimer
  states that matching every vector "proves byte-identical canonicalisation and nothing else". It is not
  an edition 6 conformance kit and does not certify semantic behaviour.
- No independent implementation executes either corpus in this repository. External interoperability is
  asserted nowhere; see the release checklist [../RELEASE_CHECKLIST.md](../RELEASE_CHECKLIST.md).

## 5. Unrecorded governance decisions

Measured in the tree at this revision, not inferred:

| decision | recorded state | where |
| --- | --- | --- |
| independent review | `pending` | `edition6/release.json` `decisions.independentReview`; `independent_review: NOT_RECORDED` in all four `extensions/records/*.json` and in `extensions/register.json` |
| rights clearance | `pending` | `edition6/release.json` `decisions.rights`; `edition6/provenance.json` `rightsDecision` |
| owner publication decision | `pending` | `edition6/release.json` `decisions.owner`, with `publication: "blocked"` |

A published GitHub tag or release does not change these values. [../RELEASE_NOTES.md](../RELEASE_NOTES.md)
and issue #513 record that the published releases proceeded by owner direction **without** independent
review or rights records. Do not read availability of an artifact as a decision about it.

## 6. Third-party and transcription rights

Two of the four extension records declare `redistribution: "EXTERNAL_SOURCE_UNVERIFIED"`
(`extensions/records/org.zarc_labs.oaif.ext.diagnostics_coding.json`,
`extensions/records/org.zarc_labs.oaif.ext.unit_registry.json`). Their own provenance text says the
external source's edition and redistribution terms are not readable from any file in this repository.
`extensions/records/org.zarc_labs.oaif.ext.unit_registry.json` states its own state is `PROVISIONAL` with
that need named rather than resolved. `CODE_OF_CONDUCT.md` is a Contributor Covenant text and carries no
separate licence notice in this tree.

Consequence: **no REUSE or SPDX completeness claim is made.** A `REUSE.toml` would assert a
copyright/licence covering expression for paths whose rights status the repository itself records as
unverified, and no `reuse` tooling is available on this host to validate such a declaration. See
[../distribution/audit-2026-12-30.md](../distribution/audit-2026-12-30.md) §5. Issue #366 tracks the
rights strategy; it remains open.

## 7. Distribution completeness limits (published artifacts)

The published `OAIF-6.0.1.zip` carries 34 files. 143 of the 177 tracked paths at `9d48210b6fa6`, the
revision this audit was measured against, are not in it, including every file under `conformance/`, `schemas/`, `specification/`, `governance/`, `extensions/`,
`bindings/`, `candidates/`, `grammar/` and `docs/`, plus `SUPPORT.md` and `SECURITY.md`. The published
bundles contain no migration guide, no compatibility matrix, no implementation guide and no known
limitations document. Details and the exact asset inventory:
[../distribution/audit-2026-12-30.md](../distribution/audit-2026-12-30.md).

## 8. Historical Pages contradiction; surface unpublished

`https://zarc-labs.github.io/OAIF/` (HTTP 200, 76 704 bytes measured 2026-12-30) served a page titled
"OAIF 4.0.0 candidate surface" whose gate table asserts `normative_admission APPROVED`,
`release_authorization GRANTED` and `owner_design_direction RECORDED`, and cites
`governance/adr/normative-admission-2026-12-24.md` as the supporting record. No `governance/adr/` path is
tracked at this revision, and `governance/release-gates.json` here defines only four gates
(`contract_conformance`, `binding_catalog_integrity`, `requirements_traceability`,
`design_baseline_freeze`) — it contains no `normative_admission`, `release_authorization`,
`rights_clearance` or `independent_review` key at all.

Dated update, 2026-12-31: [issue #514 was closed](https://github.com/zarc-labs/OAIF/issues/514#issuecomment-8239280205) after the owner directed
unpublication. Its closure record reports independent HTTP rechecks returning 404 and no stale decision tokens;
this statement records that evidence rather than claiming a new present-session HTTP measurement. The removed
site is not an approval authority, and its takedown does not satisfy rights, independent review or publication
gates. Re-enabling Pages requires fresh generated content bound to the current decision records.

## 9. Historical material without edition 6 authority

`specification/`, `schemas/`, `grammar/`, `bindings/`, `examples/`, `conformance/` and `extensions/` are
edition 5 / earlier reference material. [../edition6/release.json](../edition6/release.json) designates
the normative set for edition 6; the root registers remain the edition 5 baseline record. The two edition
lines share a repository but not an authority. Migration consequences are in
[migration-5-to-6.md](migration-5-to-6.md).

## 10. What verification does not imply

Local checks confirm structure, canonicalisation and the declared subset semantics of the pinned bench.
They do not establish independent supplier interoperability, full vehicle behaviour, safety certification,
regulatory compliance, rights clearance, or production readiness. GitHub Actions success is engineering
evidence about the checks that ran, bounded to a revision and fixture set.
