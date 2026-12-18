# Codename rename map: D0x/E0x track codenames → semantic names

> **Document:** OAIF-DOC-CODENAME-MAP · **Version:** 1.0.0 · **Status:** DRAFT — decision-support record, non-normative

This map records the full blast radius of the internal programme track
codenames (`D01`–`D09`, `E08`) that leaked into public repository paths and
content, a proposed semantic name for every affected path, the pin/digest
impact, an ordered migration plan, and the recommendation. It is review
material only; it changes no code, data or contract.

## 1. Governing constraints

- **GOVERNANCE.md (Versioning and namespaces):** "Namespace policy: `oaif_`
  C prefix, `oaif::` C++, `oaif/` headers; existing identifiers are preserved
  until a reviewed compatible migration — no automatic rename (policy
  decision)." A mass rename is therefore *only* executable as a reviewed,
  owner-authorized compatible migration, not as housekeeping.
- **Content-frozen drafts:** `specifications/draft-d03-numeric-semantics.md`,
  `draft-d04-observation-envelope-extension.md` and `draft-d04-observation-stream.md`
  are byte-frozen by `governance/semantic-release-scope-review.json`
  (enforced by `tests/test_semantic_release_scope.py`, which requires HEAD
  bytes to equal the bytes at the recorded reference commit). Changes only via
  the owner-recorded pin-refresh mechanism documented in `LICENSING.md`.
- **Immutable vectors:** `test-vectors/*-v1.json` are committed review data;
  codenames are embedded inside vector *ids* (e.g. `d03-rounding-2-over-3-ceil`),
  not just file names. They must never be edited in place; a semantic `-v2`
  revision is the only lawful vehicle for new identifiers.
- **Disposition ledger gate:** every codename path has a record in
  `governance/local-tree-disposition.json` (74 records), and the #150 gate
  tests (`tests/test_local_tree_disposition_semantics.py`,
  `tests/test_consumption_pin_manifest.py`) recompute ledger claims and
  resolve register digest pins against Git on every run. Any rename commit
  must update the ledger in the same commit or the suite goes red.
- **CI references by name:** `.github/workflows/standalone-review.yml` invokes
  `tests/test_d01_candidate_reconciliation.py` by file name and its job/step
  names mention `D01`; workflow/job names are digest-pinned estate-wide and
  must not be renamed. `.github/workflows/release-staging.yml` embeds the
  published schema string `oaif.d09-publication-checklist/1`.
- **Module-naming grammar:** the IDL token grammar
  (`[A-Za-z][A-Za-z0-9._-]{0,63}`) tolerates hyphens *inside tokens*, but
  Python/Node module files are imported or run with `-m`, and the prior
  script-audit campaign concluded the conformance tooling rejects hyphenated
  module names (audit verdict: SAFE-RENAME 0 for this repository). All
  proposed module file names below therefore use underscores; hyphenated
  directory names (`conformance/d05-interop/`) are loaded by path, never
  imported, and may keep hyphens.

## 2. Blast-radius counts (measured at `pre-main` 5c43591)

> **Status of this section (2026-12-18).** These are pre-cutover measurements and
> are kept as the map's own baseline. The cutover was executed afterwards under
> `governance/codename-cutover-decision-2026-12-18.json` (status
> `OWNER_AUTHORIZED_COMPATIBLE_MIGRATION`), and its authoritative counts are
> **104 renames + 19 preserved immutable vectors = 123**, not the 106 + 17 that
> prose in §7 and §8 of this map carried. Only the 19 preserved `test-vectors`
> codename paths still contain a codename token in their path today
> (`git ls-files | grep -cE '(^|/|[-_.])(d0[1-9]|e0[0-9])'` → **19**, measured
> 2026-12-18T15:53Z). See §8 phase 2 for the measurement method.
>
> **Corrected 2026-12-18T19:34Z (tip `3f0c8b14`).** The two readings above that are
> phrased as *live* no longer reproduce. `git ls-files | grep -cE '(^|/|[-_.])(d0[1-9]|e0[0-9])'`
> → **26**, not 19: the set is 20 codename-shaped `test-vectors/*-v1.json` files plus the 6
> `test-vectors/d03-*-v2.json` published after the cutover under §8 step 1. And
> `MSYS_NO_PATHCONV=1 git ls-tree -r --name-only 3f0c8b14 test-vectors | grep -cE '(^|/)(d|e)[0-9]{2}-.*-v1\.json$'`
> → **20** of **37** total `-v1.json`, not 19 of 36. The 20th path is
> `test-vectors/d08-version-compat-v1.json`, added by `27b8154` *after* the cutover record, so
> it matches the instrument while sitting outside the cutover's scope — it is in neither the
> 104 `renames` nor the 19 `preserved_immutable_vectors`. **104 + 19 = 123 therefore remains
> the authoritative cutover-scope arithmetic** (the decision record is unchanged and is not
> edited or extended by this note); the 19/36 readings above stand as the dated
> 2026-12-18T15:53Z measurement. Any count this map describes as "today"/"live"/"current" must
> be re-measured at the reader's own revision. Details and commands: §8 phase 2 step 2.

| Measure | Count |
| --- | --- |
| Tracked paths whose *path* contains a codename token | **123** (74 with the token as a path segment/prefix — the "~74" estimate in the campaign brief — plus 49 with the token embedded mid-filename) |
| Tracked files whose *content* references a codename token | **153** |
| In-file token occurrences (case-insensitive, word-boundary) | **1,494** (d01 67, d02 106, d03 306, d04 123, d05 223, d06 101, d07 210, d08 182, d09 107, e08 68, e03 1) |
| Distinct published contract/schema IDs containing a codename | **27** (§4) |
| Codename-path records in `governance/local-tree-disposition.json` | **74** (41 COMPLETE, 28 RETAIN, 5 GENERATED) |
| SHA-256-frozen codename paths in `governance/semantic-release-scope-review.json` | **6** (+ 1 codename contract ID) |
| Test files affected | **27** under `tests/` (24 `test_*.py` + 3 `tests/native/`), plus 8 further `tests/` files referencing tokens in content |
| `REUSE.toml` path keys | 1 of 4 (`bindings/d07/generated/model_metadata.json`) |
| `CMakeLists.txt` lines | 12 (target `oaif_d07_model_metadata`, alias `OAIFReview::d07_model_metadata`, `EXPORT_NAME d07_model_metadata`, ctest name `d07_model_metadata_test`, install destination `oaif/d07`) |
| CI workflow files | 2 (`standalone-review.yml`, `release-staging.yml`) |

Content-reference distribution by area: tests 35, docs 27, conformance 21,
metamodel 17, test-vectors 16, governance 9, sdk 5, requirements 4,
specifications 4, bindings 3, idl 3, .github 2, plus `CHANGELOG.md`,
`CMakeLists.txt`, `GOVERNANCE.md`, `LICENSING.md`, `REUSE.toml`,
`generators/model_metadata.py`, `registry/draft-interfaces.json`,
`docs/README.md` (index added by #158).

Correction to the campaign brief: the C header directory is
`bindings/c/include/oaif/d07/` — `api/oaif/` contains no codename paths
(`review_numeric.h`, `generated_envelope_metadata.h`). `E03` appears only in
`governance/record-type-caller-evidence-2026-12-17.json` as
`tests/e03-oaif-consumer.test.mjs`, a *sibling-consumer* path that does not
exist in this repository (historical caller evidence; no OAIF action).

## 3. Track codename → semantic name

| Codename | Track scope | Proposed semantic name |
| --- | --- | --- |
| D01 | Requirements / SRS / controlled terminology | `requirements-terminology` |
| D02 | Metamodel capability / namespace / versioning | `metamodel-core` |
| D03 | Numeric semantics (fixed point, rounding, saturation) | `numeric-semantics` (OAIF-STD-004) |
| D04 | Observation envelope / stream / epoch / provenance | `observation-stream` (OAIF-STD-005/006/014/015) |
| D05 | Stateful service lifecycle / discovery / dependency / interop | `stateful-service` (OAIF-STD-010/019) |
| D06 | Profile negotiation / abstract catalog / resource requirements | `negotiated-admission` (OAIF-STD-011/012) |
| D07 | Model-metadata bindings (generated C/JS/Python) | `model-metadata` |
| D08 | Verification disposition / golden vectors / bundle / version compat | `verification-bundle` |
| D09 | Publication infrastructure / SBOM / checklist | `publication-infrastructure` |
| E08 | Release engineering / compatibility matrix / release sync | `release-engineering` |

Proposed names are illustrative; final names are an owner decision recorded
with the pin refresh.

## 4. Published contract/schema IDs containing codenames (27)

These are asserted by validators or embedded in published registries; each
would need a reviewed compatible migration (old ID retained as a deprecated
alias at the 1.0.0 boundary):

`draft.oaif.d03-numeric-semantics/1` (24 refs — the most-referenced codename
identifier; OAIF-STD-004, registry, scope review, validators),
`oaif.d05-interop/1` (8), `oaif.d08-golden-vectors/1` (5),
`oaif.d06-negotiation-check/1` (4), `draft.oaif.d05-interop-scenario/1` (4 —
asserted verbatim by `conformance/check_service_d05.mjs`),
`oaif.d08-conformance-bundle/1` (3), `oaif.d06-resource-vectors/1` (3),
`oaif.d06-negotiation-vectors/1` (3), `oaif.d05-conformance/1` (3),
`draft.oaif.d05-service-discovery/1` (3), `draft.oaif.d05-governed-communication/1` (3),
`draft.oaif.d05-availability-dependency/1` (3), `oaif.d09-review-provenance/1` (2),
`oaif.d09-publication-checklist/1` (2 — embedded in
`.github/workflows/release-staging.yml`), `oaif.d02-versioning-conformance/1` (2),
`oaif.d02-namespace-conformance/1` (2), `oaif.d02-capability-conformance/1` (2),
`oaif.d09-review-sbom/1` (1), `oaif.d08-version-compat/1` (1),
`oaif.d08-golden-report/1` (1), `oaif.d08-crosslang-report/1` (1),
`oaif.d08-bundle-verification/1` (1), `oaif.d01.profile-boundary-map/1` (1),
`oaif.d01.normative-terminology-review/1` (1), `oaif.d01.candidate-reconciliation/1` (1),
plus registry-local labels `py-d03-numeric`, `py-d04-envelope-extension`,
`py-d04-epoch-stream` in `registry/draft-interfaces.json`.

Note: OAIF-STD-005/006 contract IDs are *already* semantic
(`draft.oaif.observation-envelope-extension/1`,
`draft.oaif.observation-stream/1`); only their file names carry `d04`.

## 5. Full path rename map (123 paths)

"Refs" = number of additional tracked files whose content cites the exact
path string (each would need updating in the same migration commit).

| Current path | Proposed semantic name | Refs |
| --- | --- | --- |
| `bindings/c/d07_model_metadata.c` | `bindings/c/model_metadata.c` | 11 |
| `bindings/c/include/oaif/d07/model_metadata.h` | `bindings/c/include/oaif/model_metadata/model_metadata.h` | 7 |
| `bindings/d07/generated/model_metadata.json` | `bindings/model-metadata/generated/model_metadata.json` | 8 |
| `bindings/d07/generated/model_metadata.mjs` | `bindings/model-metadata/generated/model_metadata.mjs` | 5 |
| `bindings/d07/generated/model_metadata.py` | `bindings/model-metadata/generated/model_metadata.py` | 6 |
| `bindings/js/d07_model_metadata.mjs` | `bindings/js/model_metadata.mjs` | 5 |
| `bindings/python/oaif_d07.py` | `bindings/python/oaif_model_metadata.py` | 4 |
| `conformance/check-numeric-vectors-d03.mjs` | `conformance/check-numeric-semantics-vectors.mjs` | 13 |
| `conformance/check_d02_capability_review.mjs` | `conformance/check_capability_review.mjs` | 6 |
| `conformance/check_d02_namespace_review.mjs` | `conformance/check_namespace_review.mjs` | 6 |
| `conformance/check_d02_versioning_review.mjs` | `conformance/check_versioning_review.mjs` | 6 |
| `conformance/check_negotiation_d06.mjs` | `conformance/check_profile_negotiation.mjs` | 5 |
| `conformance/check_negotiation_d06.py` | `conformance/check_profile_negotiation.py` | 5 |
| `conformance/check_observations_d04.mjs` | `conformance/check_observation_stream.mjs` | 5 |
| `conformance/check_observations_d04.py` | `conformance/check_observation_stream.py` | 4 |
| `conformance/check_service_d05.mjs` | `conformance/check_stateful_service.mjs` | 7 |
| `conformance/check_service_d05.py` | `conformance/check_stateful_service.py` | 3 |
| `conformance/d05-interop/participant_node.mjs` | `conformance/stateful-service-interop/participant_node.mjs` | 8 |
| `conformance/d05-interop/participant_python.py` | `conformance/stateful-service-interop/participant_python.py` | 7 |
| `conformance/d08_bundle.py` | `conformance/verification_bundle.py` | 5 |
| `conformance/d08_crosslang_aggregate.py` | `conformance/verification_crosslang_aggregate.py` | 5 |
| `conformance/d08_disposition.py` | `conformance/verification_disposition.py` | 4 |
| `conformance/d08_golden_runner.py` | `conformance/verification_golden_runner.py` | 3 |
| `conformance/d08_version_compat.py` | `conformance/verification_version_compat.py` | 5 |
| `conformance/numeric_vectors_d03.py` | `conformance/numeric_semantics_vectors.py` | 8 |
| `docs/d01-requirements-specification-review-2026-12-16.md` | `docs/requirements-terminology-specification-review-2026-12-16.md` | 2 |
| `docs/d08-verification-disposition-review.md` | `docs/verification-bundle-disposition-review.md` | 5 |
| `docs/d09-publication-infrastructure-review.md` | `docs/publication-infrastructure-review.md` | 3 |
| `docs/e08-release-engineering.md` | `docs/release-engineering-review.md` | 3 |
| `docs/prog-d/D01-ownership.json` | `docs/track-reports/requirements-terminology-ownership.json` | 2 |
| `docs/prog-d/D01-track-report.md` | `docs/track-reports/requirements-terminology-track-report.md` | 2 |
| `docs/prog-d/D02-ownership.json` | `docs/track-reports/metamodel-core-ownership.json` | 2 |
| `docs/prog-d/D02-track-report.md` | `docs/track-reports/metamodel-core-track-report.md` | 2 |
| `docs/prog-d/D03-ownership.json` | `docs/track-reports/numeric-semantics-ownership.json` | 1 |
| `docs/prog-d/D03-track-report.md` | `docs/track-reports/numeric-semantics-track-report.md` | 2 |
| `docs/prog-d/D04-ownership.json` | `docs/track-reports/observation-stream-ownership.json` | 3 |
| `docs/prog-d/D04-track-report.md` | `docs/track-reports/observation-stream-track-report.md` | 3 |
| `docs/prog-d/D05-ownership.json` | `docs/track-reports/stateful-service-ownership.json` | 2 |
| `docs/prog-d/D05-track-report.md` | `docs/track-reports/stateful-service-track-report.md` | 2 |
| `docs/prog-d/D06-ownership.json` | `docs/track-reports/negotiated-admission-ownership.json` | 2 |
| `docs/prog-d/D06-track-report.md` | `docs/track-reports/negotiated-admission-track-report.md` | 2 |
| `docs/prog-d/D07-ownership.json` | `docs/track-reports/model-metadata-ownership.json` | 2 |
| `docs/prog-d/D07-track-report.md` | `docs/track-reports/model-metadata-track-report.md` | 2 |
| `docs/prog-d/D08-ownership.json` | `docs/track-reports/verification-bundle-ownership.json` | 2 |
| `docs/prog-d/D08-track-report.md` | `docs/track-reports/verification-bundle-track-report.md` | 2 |
| `docs/prog-d/D09-ownership.json` | `docs/track-reports/publication-infrastructure-ownership.json` | 2 |
| `docs/prog-d/D09-track-report.md` | `docs/track-reports/publication-infrastructure-track-report.md` | 3 |
| `docs/prog-e/E08-ownership.json` | `docs/track-reports/release-engineering-ownership.json` | 4 |
| `docs/prog-e/E08-track-report.md` | `docs/track-reports/release-engineering-track-report.md` | 3 |
| `metamodel/check_d02_capability_review.mjs` | `metamodel/check_capability_review.mjs` | 6 |
| `metamodel/check_d02_namespace_review.mjs` | `metamodel/check_namespace_review.mjs` | 6 |
| `metamodel/check_d02_versioning_review.mjs` | `metamodel/check_versioning_review.mjs` | 6 |
| `metamodel/d02-capability-review-01/README.md` | `metamodel/capability-review-01/README.md` | 2 |
| `metamodel/d02-capability-review-01/model.json` | `metamodel/capability-review-01/model.json` | 3 |
| `metamodel/d02-capability-review-01/vectors.json` | `metamodel/capability-review-01/vectors.json` | 4 |
| `metamodel/d02-namespace-review-01/README.md` | `metamodel/namespace-review-01/README.md` | 2 |
| `metamodel/d02-namespace-review-01/model.json` | `metamodel/namespace-review-01/model.json` | 3 |
| `metamodel/d02-namespace-review-01/vectors.json` | `metamodel/namespace-review-01/vectors.json` | 4 |
| `metamodel/d02-versioning-review-01/README.md` | `metamodel/versioning-review-01/README.md` | 2 |
| `metamodel/d02-versioning-review-01/model.json` | `metamodel/versioning-review-01/model.json` | 3 |
| `metamodel/d02-versioning-review-01/vectors.json` | `metamodel/versioning-review-01/vectors.json` | 4 |
| `metamodel/d02_capability_model.mjs` | `metamodel/capability_model.mjs` | 6 |
| `metamodel/d02_capability_model.py` | `metamodel/capability_model.py` | 5 |
| `metamodel/d02_namespace_model.mjs` | `metamodel/namespace_model.mjs` | 6 |
| `metamodel/d02_namespace_model.py` | `metamodel/namespace_model.py` | 5 |
| `metamodel/d02_versioning_model.mjs` | `metamodel/versioning_model.mjs` | 6 |
| `metamodel/d02_versioning_model.py` | `metamodel/versioning_model.py` | 5 |
| `sdk/packaging-d07.md` | `sdk/packaging-model-metadata.md` | 4 |
| `specifications/draft-d03-numeric-semantics.md` | `specifications/draft-numeric-semantics.md` | 6 |
| `specifications/draft-d04-observation-envelope-extension.md` | `specifications/draft-observation-envelope-extension.md` | 6 |
| `specifications/draft-d04-observation-stream.md` | `specifications/draft-observation-stream.md` | 6 |
| `test-vectors/d03-fixed-point-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 7 |
| `test-vectors/d03-integer-edge-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d03-precision-boundary-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d03-rounding-modes-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d03-saturation-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d03-unit-conversion-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d04-epoch-stream-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 10 |
| `test-vectors/d04-observation-provenance-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 9 |
| `test-vectors/d05-dependency-unavailability-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 8 |
| `test-vectors/d05-discovery-refusals-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 8 |
| `test-vectors/d05-interop-scenario-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 10 |
| `test-vectors/d05-service-lifecycle-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 8 |
| `test-vectors/d06-abstract-catalog-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d06-negotiation-vectors-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d06-resource-requirement-vectors-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 4 |
| `test-vectors/d08-golden-binary32-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 6 |
| `test-vectors/d08-golden-envelope-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 6 |
| `test-vectors/d08-golden-numeric-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 6 |
| `test-vectors/d08-golden-observation-v1.json` | _no rename_ (immutable `-v1`; publish semantic `-v2` revision at 1.0.0) | 6 |
| `tests/native/d03_numeric_vectors.c` | `tests/native/numeric_semantics_vectors.c` | 12 |
| `tests/native/d03_numeric_vectors.cpp` | `tests/native/numeric_semantics_vectors.cpp` | 11 |
| `tests/native/d07_model_metadata.c` | `tests/native/model_metadata.c` | 6 |
| `tests/test_d01_candidate_reconciliation.py` | `tests/test_requirements_terminology_candidate_reconciliation.py` | 3 |
| `tests/test_d02_capability_model.py` | `tests/test_capability_model.py` | 2 |
| `tests/test_d02_namespace_model.py` | `tests/test_namespace_model.py` | 2 |
| `tests/test_d02_versioning_model.py` | `tests/test_versioning_model.py` | 2 |
| `tests/test_d03_numeric_vectors.py` | `tests/test_numeric_semantics_vectors.py` | 6 |
| `tests/test_d04_epoch_model.py` | `tests/test_observation_stream_epoch_model.py` | 5 |
| `tests/test_d04_observation_extensions.py` | `tests/test_observation_stream_observation_extensions.py` | 5 |
| `tests/test_d04_provenance_idl.py` | `tests/test_observation_stream_provenance_idl.py` | 3 |
| `tests/test_d05_availability_dependency.py` | `tests/test_stateful_service_availability_dependency.py` | 4 |
| `tests/test_d05_governed_communication.py` | `tests/test_stateful_service_governed_communication.py` | 4 |
| `tests/test_d05_interop.py` | `tests/test_stateful_service_interop.py` | 4 |
| `tests/test_d05_publication_subscription.py` | `tests/test_stateful_service_publication_subscription.py` | 3 |
| `tests/test_d05_service_discovery.py` | `tests/test_stateful_service_service_discovery.py` | 4 |
| `tests/test_d05_test_vectors.py` | `tests/test_stateful_service_test_vectors.py` | 3 |
| `tests/test_d06_profile_negotiation.py` | `tests/test_negotiated_admission_profile_negotiation.py` | 4 |
| `tests/test_d07_bindings_semantics.py` | `tests/test_model_metadata_bindings_semantics.py` | 3 |
| `tests/test_d07_cmake_build.py` | `tests/test_model_metadata_cmake_build.py` | 3 |
| `tests/test_d07_independent_consumption.py` | `tests/test_model_metadata_independent_consumption.py` | 4 |
| `tests/test_d07_model_metadata_generator.py` | `tests/test_model_metadata_generator.py` | 4 |
| `tests/test_d08_bundle.py` | `tests/test_verification_bundle.py` | 4 |
| `tests/test_d08_crosslang_aggregate.py` | `tests/test_verification_crosslang_aggregate.py` | 2 |
| `tests/test_d08_disposition_review.py` | `tests/test_verification_bundle_disposition_review.py` | 5 |
| `tests/test_d08_golden_vectors.py` | `tests/test_verification_bundle_golden_vectors.py` | 3 |
| `tests/test_d08_version_compat.py` | `tests/test_verification_version_compat.py` | 2 |
| `tests/test_d09_provenance_recorder.py` | `tests/test_publication_infrastructure_provenance_recorder.py` | 4 |
| `tests/test_d09_publication_checklist.py` | `tests/test_publication_infrastructure_publication_checklist.py` | 4 |
| `tests/test_d09_release_manifest.py` | `tests/test_publication_infrastructure_release_manifest.py` | 3 |
| `tests/test_d09_sbom_generator.py` | `tests/test_publication_infrastructure_sbom_generator.py` | 3 |
| `tests/test_e08_compatibility_matrix.py` | `tests/test_release_engineering_compatibility_matrix.py` | 3 |
| `tests/test_e08_release_sync_manifest.py` | `tests/test_release_engineering_release_sync_manifest.py` | 3 |

## 6. Non-path renames required in the same migration wave

1. **C namespace / build:** header include `oaif/d07/model_metadata.h` →
   `oaif/model_metadata/model_metadata.h`; CMake target `oaif_d07_model_metadata`
   → `oaif_model_metadata`; alias `OAIFReview::d07_model_metadata` →
   `OAIFReview::model_metadata`; `EXPORT_NAME`; ctest name
   `d07_model_metadata_test` → `model_metadata_test`; install destination
   `${CMAKE_INSTALL_INCLUDEDIR}/oaif/d07` → `.../oaif/model_metadata`.
2. **Generator:** `generators/model_metadata.py` output paths
   (`bindings/d07/generated/*` → `bindings/model-metadata/generated/*`) and the
   five `GENERATED` disposition records' producer claims.
3. **Registry:** `registry/draft-interfaces.json` codename-bearing strings
   (10 distinct, §4); `specifications/README.md` identifier-registry and
   content-frozen tables; `OAIF-STD-004` row.
4. **Validators:** every `conformance/check_*` script's internal path
   literals and contract-ID assertions (e.g.
   `draft.oaif.d05-interop-scenario/1` in `check_service_d05.mjs:84`).
5. **CI:** `standalone-review.yml` test-file reference
   (`test_d01_candidate_reconciliation.py`) — file-name reference only; job
   and step *names* stay unchanged (estate digest pins key on them).
   `release-staging.yml` schema string `oaif.d09-publication-checklist/1`.
6. **License metadata:** `REUSE.toml` path key; SPDX header comments in
   renamed sources (LICENSING.md header policy).
7. **Documentation:** `docs/README.md` index (programme-track sections),
   `GOVERNANCE.md` (`docs/prog-d/D0*-ownership.json`, schema
   `oaif.prog-d-ownership/1` → `oaif.track-ownership/1`), `LICENSING.md`
   (7 refs), `CHANGELOG.md` (14 refs — historical entries are append-only;
   add a migration note instead of rewriting), `sdk/consumer-examples/*`,
   `sdk/packaging-d07.md`.
8. **Governance registers (same commit):** `governance/local-tree-disposition.json`
   (74 path records + any new records), `governance/semantic-release-scope-review.json`
   (6 sha256 path pins + contract ID — owner-recorded pin refresh per
   LICENSING.md), `requirements/draft-increment-01/*.json` (3 records with
   codename track labels), `governance/record-type-caller-evidence-2026-12-17.json`
   (external `tests/e03-oaif-consumer.test.mjs` reference — sibling repo, no
   OAIF action), `governance/sbom_generator.py` /
   `governance/semantic-release-scope-review.json` producer references.

## 7. Pin / digest impact summary

| Register / pin | Codename coverage | Enforcement | Rename impact |
| --- | --- | --- | --- |
| `governance/local-tree-disposition.json` | 74 path records (41 COMPLETE / 28 RETAIN / 5 GENERATED) | `test_local_tree_disposition_semantics.py`, `test_consumption_pin_manifest.py` (digest pins resolved against Git every run) | Must be updated in the same commit as the renames; GENERATED rows must keep a producer in the tree |
| `governance/semantic-release-scope-review.json` | 6 sha256-frozen paths (`draft-d03-numeric-semantics.md`, `draft-d04-*.md` ×2, `test-vectors/d03-fixed-point-v1.json`, `d04-epoch-stream-v1.json`, `d04-observation-provenance-v1.json`) + `draft.oaif.d03-numeric-semantics/1` | `test_semantic_release_scope.py` (HEAD bytes == reference-commit bytes) | Hard blocker for renaming the three frozen specs in place; only an owner-recorded pin refresh (or leaving them untouched) is lawful |
| `requirements/draft-increment-01/*.json` | 3 records referencing codename track labels | `test_d01_candidate_reconciliation.py` (invoked by CI by file name) | Historical review records; label updates need the same owner-recorded mechanism |
| `REUSE.toml` | 1 of 4 path keys | license-scan workflows | Path key must move with the file |
| `.github/workflows/*` | 1 file-name ref + 1 schema string + D01 step names | standalone-review CI; estate digest pins on job names | File-name ref moves; job/step names must NOT change |
| `CMakeLists.txt` | 12 lines (target/alias/export/ctest/install) | `test_d07_cmake_build.py`, native ctest runs | Target and ctest names change together; verify export-set consumers |
| `test-vectors/*-v1.json` | **19** codename-bearing files (of 36 total `-v1.json` in `test-vectors/`, measured 2026-12-18T15:53Z; this cell previously said 17 — see the §8 phase-2 correction); **Corrected 2026-12-18T19:34Z: the same two instruments now read 20 codename-bearing of 37 total `-v1.json` at tip `3f0c8b14`, the extra path `test-vectors/d08-version-compat-v1.json` being post-cutover and outside the 19 — see §8 phase-2 step 2, and note the scope review names only 3 of those paths** ; tokens inside vector ids | byte-pinned by scope review + golden-vector tests (the 2026-12-18T19:34Z re-check finds no digest pin covering the 20th path) | Never edited; semantic `-v2` revisions only |
| `governance/current-source-census.json` | 0 direct codename-path hits | census validator | No impact |

## 8. Ordered migration plan (validation green at every step)

**Phase 0 — owner decision (pre-1.0.0, no path changes).**
Record the rename decision and pin-refresh authorization in governance (a new
`local-tree-disposition.json` record for this map + a decision entry citing
GOVERNANCE.md's "reviewed compatible migration" clause and LICENSING.md's
pin-refresh mechanism). Approve the final semantic names (§3). Suite stays
green: nothing else changes.

**Phase 1 — additive aliases (optional, pre-1.0.0).**
Introduce semantic paths as exact copies alongside the codename paths; teach
`generators/model_metadata.py` to emit both; make validators accept either
name; add ledger records for the new paths. Every commit keeps the full suite
green because nothing is removed. (This doubles the tree temporarily; skip if
the owner prefers a single cutover wave.)

**Phase 2 — 1.0.0 cutover wave (single reviewed migration, one PR).**
Ordered so that each sub-step is verifiable before the next:
1. Publish semantic `-v2` vector revisions with semantic vector ids
   (`test-vectors/numeric-semantics-fixed-point-v2.json`, …); `-v1` files stay
   byte-identical and pinned forever.
2. `git mv` the 104 renameable paths (§5; the 19 codename-bearing `test-vectors/*-v1.json` are excluded). *Corrected 2026-12-18: this line previously read "106 renameable paths (§5; the 17 `-v1` vectors are excluded)". The authoritative cutover record already carries the correction — `governance/codename-cutover-decision-2026-12-18.json` `scope_decisions.A` states verbatim that "The map prose cites 106 renameable paths and 17 immutable vectors; the authoritative table (validated against the current tree) holds 123 codename paths = 104 renames + 19 `test-vectors/*-v1.json`, all 19 of which are excluded as immutable." Measurement method: `python -c "import json;d=json.load(open('governance/codename-cutover-decision-2026-12-18.json'));print(len(d['renames']),len(d['preserved_immutable_vectors']))"` → `104 19` (sum 123 = this map's own §5 total), and `ls test-vectors/ | grep -cE '^(d|e)[0-9]{2}-.*-v1\.json$'` → **19** live codename `-v1` files, which is also **19 at the map's own measurement revision `5c43591`** (`git ls-tree -r --name-only 5c43591 -- test-vectors/` filtered the same way) — so 17 was wrong when written, not merely stale. 106 = 123 − 17 was correspondingly wrong; 104 = 123 − 19 is right. Measured 2026-12-18T15:53Z.* *Corrected 2026-12-18T19:34Z (tip `3f0c8b14`): the live half of that sentence has since drifted, and the instrument now also matches a path the cutover never scoped. `MSYS_NO_PATHCONV=1 git ls-tree -r --name-only 3f0c8b14 test-vectors | grep -cE '(^|/)(d|e)[0-9]{2}-.*-v1\.json$'` → **20** codename-bearing `-v1` files and **37** `-v1.json` in `test-vectors/` in total (same result from the `ls test-vectors/` forms quoted above), against 19 of 36 at 2026-12-18T15:53Z; both instruments still read 19 at `5c43591`, so nothing written here was wrong at its date. Cause: `test-vectors/d08-version-compat-v1.json`, added by `27b8154` "checkpoint: version-domain WIP from turn-capped agent" at 2026-12-18T17:09:29+01:00 (`git log --oneline --follow -- test-vectors/d08-version-compat-v1.json` → `27b8154`) — after the cutover record itself (`882afdf`, 2026-12-18T02:33:54+01:00). It is codename-*shaped* but outside the cutover: `python -c "import json;d=json.load(open('governance/codename-cutover-decision-2026-12-18.json',encoding='utf-8'));p='test-vectors/d08-version-compat-v1.json';print(p in d['preserved_immutable_vectors'], any(p in r.values() for r in d['renames']), len(d['renames']), len(d['preserved_immutable_vectors']))"` → `False False 104 19`. So `104 + 19 = 123` stays the authoritative **cutover-scope** arithmetic — the decision record is a historical document, is not edited or extended to absorb this file, and a reader wanting it unchanged can pin its revision — while any count worded "live"/"current"/"today" is valid only at the revision it was measured and must be re-run. Whether that 20th file is itself immutable is an **owner item, not decided by this note**; measured state: `git rev-parse HEAD:test-vectors/d08-version-compat-v1.json` → `81a59dbd9a039a12504efa165ff57464c3263424` and `MSYS_NO_PATHCONV=1 git grep -l 81a59dbd9a039a12504efa165ff57464c3263424 HEAD` → no hits, its sha256 `86941685e759d8a1ac432d8d4b4fd45cee1f89b4b06d7af933d39099995ac68b` likewise unmatched (positive control in the same block: `git grep -l 905f7892 HEAD` → `governance/2026-12-16-exact-main-review-register.json`, `governance/consumption-pin-manifest.json`, so the grep does resolve digests); `governance/semantic-release-scope-review.json` does not name it (its frozen `test-vectors` set is `d03-fixed-point-v1.json`, `d04-epoch-stream-v1.json`, `d04-observation-provenance-v1.json`); `tests/test_numeric_vector_revision_freeze.py` `FROZEN_V1_VECTOR_BLOBS` omits it; its `governance/local-tree-disposition.json` row is RETAIN — yet `conformance/verification_version_compat.py`, `idl/version-domain-v1.json` and `tests/test_floating_point_model.py` call it byte-frozen/immutable in prose. Prose without a pin is not a freeze; pinning it, or declining to, is the owner's call.*
3. Update in the same commit: generators, `CMakeLists.txt`, `REUSE.toml`,
   registry + specifications README, all validator path literals and
   contract-ID assertions (old IDs registered as deprecated aliases),
   CI file-name reference (job names untouched), docs index, GOVERNANCE.md,
   LICENSING.md, CHANGELOG migration note, sdk docs.
4. Refresh pins in the same commit: `local-tree-disposition.json` (all
   affected records), owner-recorded `semantic-release-scope-review.json` pin
   refresh for the three frozen specs, `requirements/draft-increment-01`
   labels if the owner authorizes.
5. Rename the 27 test files + 3 native files; regenerate bindings.
6. Run `python -m unittest discover -s tests -p 'test_*.py'`, the conformance
   runner (`python -m conformance.run_review`), census and disposition gates;
   all green → merge at the 1.0.0 release boundary.

**Phase 3 — post-merge.** Estate-wide consumers (ZARC, Studio) migrate to the
semantic names on their own schedules; deprecated aliases remain resolvable
until consumers declare migration complete.

## 9. Recommendation

**Defer the rename to the 1.0.0 boundary. Do not rename now.**

Reasons:
1. The blast radius is *not* trivially small: 123 tracked paths, 153 files
   with content references, 1,494 token occurrences, 27 published contract IDs
   asserted by validators, a CMake target/install/ctest surface, CI
   file-name references and license metadata.
2. GOVERNANCE.md explicitly forbids automatic renames of published
   identifiers; a rename is only lawful as a reviewed compatible migration,
   and the repository's own policy reserves that for the 1.0.0 boundary
   ("existing identifiers are preserved until a reviewed compatible
   migration").
3. Three of the codename-bearing specification files are byte-frozen by
   `semantic-release-scope-review.json` and enforced by tests requiring HEAD
   bytes to equal the reference-commit bytes; renaming them requires an
   owner-recorded pin refresh, not a mechanical `git mv`. The `-v1` vectors
   embed codenames inside immutable vector ids.
4. The prior script-audit/naming campaign independently concluded SAFE-RENAME
   0 for this repository (conformance module-naming constraints; digest pins
   keyed on workflow/job names).
5. Renaming now would not reduce 1.0.0 risk: the published contract IDs
   (`draft.oaif.d03-*` family, `oaif.d0X-*` schema family) are exactly the
   identifiers consumers would have to migrate at 1.0.0 regardless, so an
   early rename merely splits the migration into two breaking changes.

What it would take to execute safely: the Phase 0 owner decision, the
Phase 2 single-wave cutover with same-commit pin refreshes, and a green full
suite + conformance + census run on the cutover commit. The ordered plan in
§8 is the execution checklist; §5 and §6 are the complete worklist.