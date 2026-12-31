# OAIF · Open Automotive Interface Framework

**6.0.1 · specification candidate · publication decision pending**

## What this is

OAIF is a **contract-only specification** repository for portable automotive and cyber-physical interface
contracts. It owns the portable interface contract language, its declarative mappings, portable conformance
vectors, specification text and governance records. It owns no runtime, SDK, middleware, driver, hardware,
deployment or product qualification; those belong to the realizing project
([governance/contract-only-scope.md](https://github.com/zarc-labs/OAIF/blob/main/governance/contract-only-scope.md)).

The purpose of an OAIF contract is narrow and concrete: define a portable interface, state which profile
constraints apply, and **reject conversions that lose required meaning**. A passing check here means a
declaration is admitted by the declared rules — not that any consumer, broker, bus or ECU behaves
accordingly.

## Intended audience

| Reader | Start here |
| --- | --- |
| Specification author writing an edition 6 contract | [edition6/LANGUAGE.md](edition6/LANGUAGE.md) and [edition6/bundle.schema.json](edition6/bundle.schema.json); smallest complete example [edition6/speed.json](edition6/speed.json) |
| Independent implementer of a reader/writer/validator | [docs/implementation-guide.md](https://github.com/zarc-labs/OAIF/blob/main/docs/implementation-guide.md) |
| Team moving existing contracts to edition 6 | [docs/migration-5-to-6.md](https://github.com/zarc-labs/OAIF/blob/main/docs/migration-5-to-6.md) |
| Consumer deciding whether an OAIF version is compatible with theirs | [docs/compatibility-matrix.md](https://github.com/zarc-labs/OAIF/blob/main/docs/compatibility-matrix.md) |
| Reviewer, evaluator or acquirer forming a judgement | [docs/known-limitations.md](https://github.com/zarc-labs/OAIF/blob/main/docs/known-limitations.md), then [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md) |
| Person or system producing a specification archive | [distribution/README.md](https://github.com/zarc-labs/OAIF/blob/main/distribution/README.md) |
| Contributor | [CONTRIBUTING.md](https://github.com/zarc-labs/OAIF/blob/main/CONTRIBUTING.md), [edition6/GOVERNANCE.md](edition6/GOVERNANCE.md), [SUPPORT.md](https://github.com/zarc-labs/OAIF/blob/main/SUPPORT.md) |

## Actual supported capabilities

Capabilities are declarations plus the checks that exercise them. Measured at this revision:

| Capability | Carrier | Evidence state |
| --- | --- | --- |
| Identity, types, units, ranges, profiles | [edition6/bundle.schema.json](edition6/bundle.schema.json) (draft 2020-12, 17 definitions), [edition6/LANGUAGE.md](edition6/LANGUAGE.md) | machine-checked in CI |
| Composite types and typed calls | [edition6/typed.json](edition6/typed.json) | declared; `informative` in the manifest |
| Links, streams, session recovery | [edition6/links.json](edition6/links.json), [edition6/sessions.json](edition6/sessions.json) | declared; exercised only on the pinned bench |
| Declarative mapping with explicit loss | [edition6/mappings.json](edition6/mappings.json) (32 subsets), [bindings/projections.json](https://github.com/zarc-labs/OAIF/blob/main/bindings/projections.json) (25 rows, all `LOSSY`/`CONDITIONAL`) | declarations, not implementations |
| Binding targets | [bindings/catalog.json](https://github.com/zarc-labs/OAIF/blob/main/bindings/catalog.json) (15 entries) | every entry is `EXECUTABLE_SLICE` / `HOST_BINDING_ONLY`; none is device-qualified |
| Portable conformance vectors | [edition6/cases.json](edition6/cases.json) (238 records; 40 `PASS`, 198 refusals), `profile-cases.json` (75), `result-cases.json` (8) | machine-checked by the pinned external verifier |
| Canonical JSON corpus | [conformance/manifest.json](https://github.com/zarc-labs/OAIF/blob/main/conformance/manifest.json) (`oaif-canonical-json/1`, 37 vectors, all digest pins verified) | earlier edition; canonicalisation only, not semantics |
| Genesis virtual reference | [edition6/genesis-zonal.json](edition6/genesis-zonal.json), [edition6/migrated-temperature.json](edition6/migrated-temperature.json) | informative six-node example; not a runtime or a deployed vehicle |
| Obligation traceability | [governance/enforcement.json](https://github.com/zarc-labs/OAIF/blob/main/governance/enforcement.json) (106 rows: 56 `SEMANTIC`, 41 `EXTERNAL`, 7 `MANUAL`, 2 `STRUCTURAL`), [governance/requirements-traceability.json](https://github.com/zarc-labs/OAIF/blob/main/governance/requirements-traceability.json) | the 48 `EXTERNAL`/`MANUAL` rows require an act outside this repository |

Only the artifacts designated `normative` in [edition6/release.json](edition6/release.json) define edition 6.
The 75-record vehicle profile is an optional benchmark and its governance, safety and approval examples are
synthetic. Test results are scoped to their fixtures and revisions.

## How to consume the specification

1. **Choose a revision, not a branch.** Record the tag commit or the full SHA that supplied your bytes.
2. Either check out that revision, or use a GitHub Release asset and verify it:
   `sha256sum -c OAIF-6.0.1.zip.sha256`, then `sha256sum -c SHA256SUMS` from inside the extracted directory.
3. Know the limit of the asset you chose: the published `OAIF-6.0.1.zip` carries 34 files; **143 paths tracked at the 2026-12-30 audit revision — including all of `schemas/`, `conformance/`, `specification/`, `governance/` and 19 of 20
   `examples/` — are in no published bundle.** Details and evidence:
   [distribution/audit-2026-12-30.md](https://github.com/zarc-labs/OAIF/blob/main/distribution/audit-2026-12-30.md).
4. A reproducible **local-only evaluation archive** with broader declared scope than the historical 34-path
   release bundle can be constructed from an exact checkout; follow the
   [evaluation archive recipe](https://github.com/zarc-labs/OAIF/blob/main/distribution/README.md).
   This is not a new public release and does not resolve rights or authorization gates.
5. Run the checks with the **pinned external verifier** named in `edition6/release.json`; OAIF contains no
   checker of its own. Commands: [edition6/README.md](edition6/README.md) and
   [edition6/INTEGRATION.md](edition6/INTEGRATION.md).

## Version compatibility

The contract format identity and the release version are different identifiers. Both published bundles
declare `format: "oaif/6.0.0"` while carrying release versions `6.0.0` and `6.0.1`; no schema `$id`
(`urn:oaif:bundle:6.0.0`, `urn:oaif:result:6.0.0`) changed between them. A contract document's own
`version` is the producer's number and never moves because OAIF released. Nine identifier categories, the
measured cross-release table, and the consumer statements that are and are not permitted are in
[docs/compatibility-matrix.md](https://github.com/zarc-labs/OAIF/blob/main/docs/compatibility-matrix.md).

## Verification status

- CI definition: [.github/workflows/edition6.yml](https://github.com/zarc-labs/OAIF/blob/main/.github/workflows/edition6.yml), triggered on `push` and
  `pull_request` for `main` and `IF_6_0_0`. It validates the vectors, the integrated profile, the migration
  rehearsal, cross-language codecs, an isolated ROS 2 leg, and builds the archive. A green run is
  engineering evidence about the checks that ran at a revision. It is not production readiness and it
  satisfies no human decision.
- Governance state measured **inside** both published bundles: `publication: blocked`, with
  `independentReview`, `rights` and `owner` all `pending`. [RELEASE_NOTES.md](RELEASE_NOTES.md) records that
  publication proceeded by owner direction without independent-review or rights records.
- Open blockers this README does not resolve: **#513** (reconcile the published 6.0.0 release with the
  blocked manifest), **#366** (rights and licensing
  strategy; two extension records state `EXTERNAL_SOURCE_UNVERIFIED`), **#362** (external-evidence campaign;
  its cited `research/` and `oaif/` paths are not tracked at this revision), **#519** (`main` protection
  requires a status check no workflow on `main` can report).
- Closed historical finding **#514**: OAIF Pages was unpublished on 2026-12-31 by owner direction; the
  [closure record](https://github.com/zarc-labs/OAIF/issues/514#issuecomment-8239280205) reports HTTP 404 and
  absence of the stale approval assertions. This removes that public contradiction, not the underlying
  review or publication gates. Any future site must be generated from the current decision records.

## Repository relationships

| Repository | Relationship to OAIF |
| --- | --- |
| [OAIF-verification](https://github.com/zarc-labs/OAIF-verification) | The external checker, pinned by revision in `edition6/release.json`. Executes edition 6 admission, codecs and the archive builder. |
| [ZARC](https://github.com/zarc-labs/ZARC) | A realizing project. Independently scoped; OAIF records no qualification for it. |
| [ZARC-Studio](https://github.com/zarc-labs/ZARC-Studio) | A realizing project. Independently scoped; OAIF records no qualification for it. |
| zarc-master-srs | Requirements lineage, separately versioned and separately owned. |

External checkouts used by CI (COVESA VSS, Eclipse Kuksa databroker, uProtocol up-spec) are pinned by
revision in `edition6/release.json` `dependencies`. Referencing a standard in a declarative mapping is not
compatibility with it, endorsement by it, or clearance of its rights.

## Known limitations

[docs/known-limitations.md](https://github.com/zarc-labs/OAIF/blob/main/docs/known-limitations.md) is the single entry point: scope boundary, which
obligations cannot be closed here, open edition 6 work items (`OA-35`, `OA-72`, `OA-10`, `OA-73`), the bounds
of the conformance corpora, unrecorded decisions, rights status, distribution coverage gaps, and the
historical Pages-surface contradiction and takedown. Read it before quoting any capability table from this repository.

## Licensing

Apache-2.0 ([LICENSE](LICENSE)) with the attribution terms in [NOTICE](NOTICE); per-file provenance for the
specification archive in [edition6/provenance.json](edition6/provenance.json). External standards,
technologies, names and trademarks referenced by a declarative mapping remain their owners' property, and
OAIF neither redistributes their specifications nor claims endorsement, certification or compatibility.
**No REUSE or SPDX completeness statement exists for this repository**, deliberately: two extension records
state that an external table they transcribe has unreadable rights terms, and `CODE_OF_CONDUCT.md` is
Contributor Covenant text without a separate licence notice here. Issue #366 tracks the rights strategy.

## Authority and history

Only the artifacts designated normative in [edition6/release.json](edition6/release.json) define edition 6.
The root-level `grammar/`, `specification/`, `bindings/`, `examples/`, `schemas/`, `conformance/` and
`extensions/` trees are earlier-edition reference material with **no edition 6 authority**; the edition 5
baseline is preserved at tag [`v5.0.0`](https://github.com/zarc-labs/OAIF/tree/v5.0.0) and the 4.0.0 baseline
at [`v4.0.0`](https://github.com/zarc-labs/OAIF/tree/v4.0.0). Documents removed from `docs/` during the
4.0.0 → 5.0.0 consolidation (glossary, mapping guide, non-goals, versioning, known limitations) remain
readable in that tagged tree rather than being restated as current. A tag or a GitHub release does not
establish an independent implementation, certification or hardware qualification.

## Roadmap (open obligations, not commitments)

Derived from what the registers actually record as unfinished:

- Reconcile published releases with the blocked publication state (#513) — owner decision, not a document edit.
- If a public Pages surface is restored, regenerate it from current decision records; the stale site was withdrawn (#514 closed).
- Complete a rights and licensing position, then decide on REUSE coverage (#366).
- Close the distribution coverage gap so a published bundle carries the full specification set
  ([distribution/README.md](https://github.com/zarc-labs/OAIF/blob/main/distribution/README.md)).
- Edition 6 register items still open beyond example admission: `OA-35`, `OA-72`, `OA-10`, `OA-73`
  ([edition6/INTEGRATION.md](edition6/INTEGRATION.md)); the full 75-item register is
  [edition6/work.json](edition6/work.json).
- Broaden the binding catalog beyond 15 `EXECUTABLE_SLICE` rows, and give 41 `EXTERNAL` and 7 `MANUAL`
  obligations their required external or human evidence.
