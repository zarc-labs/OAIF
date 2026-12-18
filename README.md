# OAIF — Open Automotive Interface Framework

[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)
![Standalone review verification](https://github.com/zarc-labs/OAIF/actions/workflows/standalone-review.yml/badge.svg)

**Status: project direction approved; no normative specification or production release is approved.**

**Version: OAIF interface library 1.0.0** — declared once in this repository by the
`project(OAIFReview VERSION 1.0.0 ...)` authority in `CMakeLists.txt`; the installed
CMake package config derives it from that line. This is a version declaration only:
by itself it creates no tag, GitHub Release or release asset, and publication of a
normative or production release remains blocked. The separate owner-authorized
release act of 2026-12-18 has been executed: annotated tag `v1.0.0` at
`234a1cda7b0d42c626701588124e78bac6c4bc66` with one GitHub Release (`488208468`,
`draft: false`, not flagged a pre-release — the platform `prerelease` flag was set
false at 20:51:04Z on 2026-12-18, re-measured at 22:21Z the same day), carrying
seven unsigned review artifacts staged by the non-publishing draft-checklist
workflow
(manifest, review SBOM, unsigned provenance, draft publication checklist and its report,
the revision-bound release-readiness preflight and `SHA256SUMS`). That release
publishes a candidate only — no admission, clearance, certification, signature or
production claim attaches to it, and contract authority remains
[zarc-labs/ZARC](https://github.com/zarc-labs/ZARC).
`governance/production-qualification.md`
records the measured release surface, and
`governance/decision-records/2026-12-18-003-release-act-authorization.md` records the owner
release-act authorization for this candidate and what it does not authorize, while
`governance/decision-records/2026-12-18-004-release-act-execution.md` records the measured
execution evidence.
It is not the **oaif/1.0.0 specification baseline** (the contract revision recorded
in `idl/` and `registry/draft-interfaces.json`), and it is not the review candidate
identity `0.1.0-candidate.1`; see [Versioning](GOVERNANCE.md#versioning-and-namespaces)
and [CHANGELOG](CHANGELOG.md).

OAIF is a proposed vendor-neutral framework of automotive interface specifications and independently executable conformance contracts. It is intended to support multiple implementations without requiring any particular runtime, operating system, hardware vendor, engineering tool or cloud service.

## Design principle: usability first

> **As easy to understand as a datasheet, as easy to edit as a configuration file,
> as precise as an engineering standard, and as portable as an open interface.**

**Simple by default. Powerful when needed. Extensible by design. Independent forever.**

The project owner endorsed this design direction on 2026-12-18. OAIF should
absorb automotive interface complexity rather than passing it on to customers,
architects, OEMs, suppliers, developers, integrators or testers.

- **Specify:** one consistent, human-readable and machine-readable contract,
  with the minimum necessary information and progressively applicable rules.
- **Discover:** reusable interface catalogs, templates and stakeholder-specific
  views generated from the same authoritative meaning.
- **Connect:** optional, validated mappings to existing and future technologies;
  no mandatory vendor, runtime, operating system, middleware or authoring tool.
- **Verify:** precise semantics, explicit compatibility and translation limits,
  independent conformance evidence and understandable acceptance criteria.
- **Evolve:** stable identities, versioned contracts, transparent change impact
  and controlled extensions that preserve interoperability.

A customer-facing interface card, an architect's model, a supplier's integration
package and a developer's generated binding should be consistent views of one
contract, not separately maintained definitions. Specialized profiles should add
only the rules relevant to their intended use. The framework should remain
usable offline and affordable even for small suppliers and constrained targets.
Human-centered usability should be evaluated alongside technical conformance.

This is an architectural design principle, not approval of any IDL syntax,
normative specification, production qualification, release or authority cutover.
Existing governance and review gates remain in force.

## Contents

- [Design principle: usability first](#design-principle-usability-first)
- [Relationship to the ecosystem](#relationship-to-the-ecosystem)
- [Quickstart: consume the spec, run the validators](#quickstart-consume-the-spec-run-the-validators)
- [Public status site](#public-status-site)
- [Standalone verification](#standalone-verification)
- [Release admission preflight](#release-admission-preflight)
- [Reproducible review bundle](#reproducible-review-bundle)
- [Draft profile reviews](#draft-profile-reviews)
- [Provenance and transition](#provenance-and-transition)
- [Current draft engineering and admission evidence](#current-draft-engineering-and-admission-evidence)

## Relationship to the ecosystem

- OAIF: proposed authority for reviewed, rights-cleared public interoperability definitions. A target role, not a recorded state: review is recorded for the draft surfaces only and rights clearance is NOT_RECORDED.
- [ZARC](https://github.com/zarc-labs/ZARC): reference implementation and runtime platform; retains its present contract authority until an approved OAIF cutover.
- [ZARC-Studio](https://github.com/zarc-labs/ZARC-Studio): engineering workbench, simulation orchestration and digital twin tooling.

OAIF must be independently consumable and testable without either product checkout. Product internals, vehicle-specific data, restricted third-party material and product requirements are not automatically OAIF specifications.

## Quickstart: consume the spec, run the validators

Everything here is review material: draft specifications, a draft interface
registry, shared vectors and separately coded validators. Nothing is a
normative admission, a production release or a rights clearance.

**Consume the specifications.** Start with the
[specification registry](specifications/README.md) (stable `OAIF-STD-0NN`
identifiers for every draft) and the
[draft interface registry](registry/draft-interfaces.json) (provisional
`draft.oaif.*` contracts, schemas, vectors and review checks). New drafts
follow [docs/spec-template.md](docs/spec-template.md); normative keywords
are defined by RFC 2119/8179 in
[draft-common-vocabulary.md](specifications/draft-common-vocabulary.md).
The full documentation index is [docs/README.md](docs/README.md).

**Run the validators.** Prerequisites: CPython 3.12, Node.js, a C11
compiler (`cc`/`c++`), CMake 3.20+ and a Python interpreter (see
[Standalone verification](#standalone-verification) below and the
[standalone conformance guide](docs/draft-conformance-guide.md)).

```sh
python -m pip install --require-hashes --only-binary=:all: --no-deps -r tests/requirements.txt
python -m pip check
python -m unittest discover -s tests -p 'test_*.py' -v   # full suite
node conformance/check-observations.mjs                  # JavaScript observation review check
python -m conformance.run_review --output draft-conformance-report.json  # consolidated review runner
```

For a native review build, use the repository presets:
`cmake --preset review-make && cmake --build --preset review-make && ctest --preset review-make` (or the Ninja-based `review` presets).

## Public status site

`.github/workflows/publish-status-site.yml` (workflow_dispatch on `main`) publishes a truthful status page at GitHub Pages. The page is generated deterministically from committed repository artifacts by `python -m governance.build_status_site --commit "$(git rev-parse HEAD)" --output build/status-site`: it lists exactly what exists as review-only material (draft registry entries, draft specifications, test vectors, conformance checks, the synthetic review candidate) and states explicitly that no normative specification, production release, signed artifact or consumer authority change exists. Commit-derived content is byte-identical across rebuilds of the same commit; the open-issue snapshot is the single documented exception, because it reflects the live issue list at dispatch time and is deliberately not pinned (see the exception noted in `governance/build_status_site.py` and the snapshot test in `tests/test_status_site.py`). `tests/test_status_site.py` covers the generator in the standalone suite. Pages must be enabled by a repository administrator before the first dispatch; this record does not assert the current deployment state, which is measured rather than restated.

## Standalone verification

Use CPython 3.12 on a platform for which the lock includes compatible wheels. The standalone workflow runs on Ubuntu 24.04.

The full suite and the draft review runner also need Node.js (`node`), a C11 compiler (`cc` and `c++`), CMake 3.20 or newer (`cmake` and `ctest`), and a Python interpreter. The commands below use `python`; use `python3` where that is the interpreter name. Node-spawned Python peers use the `PYTHON` environment variable when set, otherwise `python3`.

```sh
python -m pip install --require-hashes --only-binary=:all: --no-deps -r tests/requirements.txt
python -m pip check
python -m unittest discover -s tests -p 'test_*.py' -v
```

For disconnected verification, first run `python -m pip download --require-hashes --only-binary=:all: --no-deps -r tests/requirements.txt --dest wheelhouse` on a compatible connected machine. Copy the wheelhouse and run the same installation command with `--no-index --find-links wheelhouse`. The wheel hashes apply to verification dependencies. Formal release signatures are still pending.

## Release admission preflight

Generate a deterministic report from an exact OAIF commit:

```sh
python -m governance.release_readiness --commit "$(git rev-parse HEAD)"
```

The report reconciles the historical inventory, source census, surface review, project policy and candidate admission record. It lists each path's recorded review disposition, source identity and required follow-up. It does not discover new downstream interfaces or grant rights. Add `--require-production` to return exit 2 while production is blocked (exit 1 for invalid inputs). The standalone workflow retains the current review-only report and checks that the production preflight does not authorize publication.

## Reproducible review bundle

From an OAIF Git checkout, build the existing experimental candidate without either product checkout or network access:

```sh
python -m governance.build_review_bundle --commit "$(git rev-parse HEAD)" --output review-bundle
(cd review-bundle && sha256sum -c SHA256SUMS)
```

The new output directory contains a ZIP with the original candidate README, license, manifest and schema bytes, a revision-bound per-file digest index, and a separate SHA-256 checksum file. The builder reads committed Git objects, verifies the existing schema pin and candidate status, and fixes the archive entry order, timestamps and permissions. It does not modify the source candidate or grant new rights. The checksum detects byte changes, not signer identity. Build the same commit twice for a reproducibility comparison; different commits intentionally produce different provenance.

For release preparation, add `--review-metadata` to the build command. This writes an SPDX 2.3 JSON review archive inventory, a separate declared verification-dependency inventory, unsigned source provenance, and `METADATA-SHA256SUMS`. Verify these sidecars with `sha256sum -c METADATA-SHA256SUMS` from the output directory. Their hashes bind the review files and exact source revision; they do not prove signer identity, legal clearance, an installed dependency inventory or production readiness. Unresolved license conclusions remain NOASSERTION. The SPDX data-license field applies to inventory metadata, not to the underlying candidate or product code. The workflow compares independently generated metadata and archive bytes. External SPDX validation and production SBOM qualification remain separate gates.

The archive is a review artifact only, not a normative specification or an approved production release. The standalone workflow retains it after the review tests and byte-comparison checks succeed. Production qualification and release authorization remain separate.

### Draft release staging

The `Release staging (draft, non-normative)` workflow (`.github/workflows/release-staging.yml`, `workflow_dispatch` with an optional exact revision input) assembles the candidate release artifact set for an exact committed revision: a deterministic release manifest, review SBOM, unsigned provenance for the manifest, a validated draft publication checklist, an authorization-context report naming the release-act decision records read, and SHA-256 checksums. Every artifact is double-built and byte-compared for reproducibility, then verified against the exact revision, and the publication checklist is validated with `--require-publication` expected to refuse authorization (exit 2). Reporting that context grants no power: the workflow still holds `contents: read` only and cannot publish, tag, attach or sign. The workflow uploads the staged set as a CI artifact; it never publishes a release, creates a tag, attaches assets, signs anything, or claims production qualification. Release publication remains an owner-gated act recorded through [admission-readiness.json](governance/admission-readiness.json) and OAIF issue #16.

### Offline review bundle consumption

Copy the archive and the two standard-library modules `governance/build_review_bundle.py` and `governance/verify_review_bundle.py` to an isolated local directory, preserving the `governance/` paths. Obtain the expected archive SHA-256 and exact source commit through a trusted separate process. Run from that directory:

```sh
python -B -m governance.verify_review_bundle oaif-0.1.0-candidate.1-review.zip \
  --expected-sha256 "$ARCHIVE_SHA256" --expected-commit "$SOURCE_COMMIT"
```

The consumer checks the bounded archive without extraction, requires the exact file set and deterministic member representation, verifies the candidate contract pin, and reconstructs the complete per-file index. It does not need Git or either product checkout. It emits an integrity inspection, not proof of source authenticity, production qualification or normative admission. The checksum shipped alongside the archive is useful for accidental corruption checks but does not independently establish trust.

To inspect the optional review metadata without a checkout, also copy the three JSON sidecars and obtain the expected provenance SHA-256 through a trusted separate process. Add `--metadata-dir . --expected-provenance-sha256 "$PROVENANCE_SHA256"` to the inspection command. The verifier checks the provenance subject and sidecar hashes, SBOM member hashes and relationships, and the declared verification dependency inventory. This is not external SPDX validation, proof of installed dependencies, signature verification, or production qualification. The production readiness report is separate from these three metadata sidecars.

The standalone workflow also records `installed-verification-environment.json` after installation in its isolated virtual environment. The inventory compares the actual installed distribution versions and downloaded wheel identities with the verification lock, separates bootstrap tools, and records declared license metadata without making a legal license conclusion. It is verification-environment evidence, not proof of installed-file integrity or production dependency qualification.

## Draft profile reviews

### Draft observation profile review

The [draft observation profile](specifications/draft-observation-profile.md) defines a provisional read-only dimensionless observation, with a [draft registry](registry/draft-interfaces.json), JSON Schema and shared review vectors. The Python and JavaScript validators are separately coded review examples, not independently qualified implementations. Run `node conformance/check-observations.mjs` for the JavaScript review check. No normative admission, release or authority transfer follows.

### Core draft profiles and consolidated review

See the [draft interface registry](registry/draft-interfaces.json), the [specification registry](specifications/README.md) and the [standalone conformance guide](docs/draft-conformance-guide.md). The registry includes numeric scaling, binary32 conversion, observation, clock quality, record sequencing, service lifecycle and compatibility proposals. Run `python -m conformance.run_review` with the locked Python dependencies, Node.js and C11 compiler available. This remains review evidence only.

## Provenance and transition

### Transition

The controlling transition is [ZARC #1231](https://github.com/zarc-labs/ZARC/issues/1231), coordinated through [#1219](https://github.com/zarc-labs/ZARC/issues/1219). Classification and provenance precede extraction. Approved immutable releases precede consumer migration; both consumers must pass compatibility checks before duplicate authoring authority is retired.

The [project policy decision](governance/project-policy-decision.json) records approved governance direction, prospective licensing for eligible new material, DCO contribution policy and target version 1.0.0. It is not a blanket license grant, trademark clearance, normative contract admission, API rename, certification or release approval. The [2026-12-15 licensing amendment](governance/licensing-policy-amendment.json) updates the controlling specification licensing policy: [Apache-2.0](LICENSE) is the default for eligible new code and specifications. Existing product contracts, licenses (including the MIT review candidate) and published versions remain unchanged until separately cleared and explicitly migrated. Rights clearance and exact-revision qualification remain explicit gates. The full licensing posture is recorded in [LICENSING.md](LICENSING.md).

The [synthetic exchange review candidate 0.1.0-candidate.1](candidates/0.1.0-candidate.1/README.md) provides one byte-pinned, MIT-licensed experimental profile for comparison with existing consumers. It is not a normative release or a recognized international standard.

### Source review evidence

The historical [transition inventory](governance/interface-inventory.json) is preserved at its original source revisions. The [current source census](governance/current-source-census.json) records exact Git blob identity changes for those same paths at the reviewed current `main` commits. It is a non-normative review input: changed paths still require semantic and caller review, and all rights-clearance and normative-admission decisions remain open.

The [15 December discovery increment](governance/interface-discovery-2026-12-15.json) compares later pinned complete trees against the previous census and records additional path-based review candidates. It does not classify callers or rights. Reproduce the increment with local clones: `python -m governance.discover_interfaces --zarc ../ZARC --studio ../ZARC-Studio`.

To reproduce the inventory and census provenance check, use local Git clones containing the recorded commits and their trees:

```sh
python -m governance.validate_census --zarc ../ZARC --studio ../ZARC-Studio
```

The command checks the recorded tree IDs, blob counts, historical consumer copies and per-path blob identities. It verifies the declared SHA-256 of each historical public-contract candidate against its pinned Git blob. It reads committed Git objects, so the checked-out branches and uncommitted changes do not affect the results.

### Pre-cutover contract parity

With local clones containing the three exact commits (and the historical ZARC source pinned by Studio), run:

```sh
python -m governance.validate_census --candidate-parity \
  --zarc ../ZARC --studio ../ZARC-Studio \
  --oaif-commit "$OAIF_COMMIT" --zarc-commit "$ZARC_COMMIT" \
  --studio-commit "$STUDIO_COMMIT"
```

This checks exact synthetic schema bytes and the existing Studio integrity pin. A pass establishes review byte parity only; no consumer authority changes and no production or runtime conformance claim follows.

## Current draft engineering and admission evidence

The [draft registry](registry/draft-interfaces.json) now includes the typed envelope, governed service, negotiated admission and canonical representation profiles alongside the original seven drafts. The common vocabulary and generated IDL foundation are review proposals. The consolidated conformance runner executes exact committed sources; the current draft admission matrix (governance.draft_admission) records artifact identities, review execution and remaining independent/rights/production gates without replacing the historical candidate readiness report. See the [review guide](docs/draft-conformance-guide.md) and [shared source review](docs/shared-interface-review.md).