# Changelog

All notable changes to this repository are documented here. Dates and commits
are taken from this repository's actual Git history; no release is fabricated.

OAIF has **one published release, and it is a candidate**: the annotated tag
`v1.0.0` at `234a1cda7b0d42c626701588124e78bac6c4bc66` with GitHub Release
`488208468` — `draft: false`, `prerelease: false` (re-measured 2026-12-18T22:21Z;
the flag was cleared on the platform at 20:51:04Z the same day) — carrying the
seven staged unsigned review artifacts.
The owner authorized that release act on 2026-12-18, scoped strictly to an
engineering / conformance candidate
(`governance/decision-records/2026-12-18-003-release-act-authorization.md`), and
the executed acts with their measured remote evidence are recorded in
`governance/decision-records/2026-12-18-004-release-act-execution.md`;
publication of a normative or production release remains unauthorized. The project
direction is approved
(`governance/project-policy-decision.json`, status `APPROVED_PROJECT_DIRECTION`,
2026-12-14), and the OAIF interface library version is now declared `1.0.0` by the
single product-version authority in `CMakeLists.txt` (see
`[1.0.0]` below), but no normative specification or production release is approved
(see `README.md`). Declaring the interface library version is a version
declaration, not a publication act: the tag and Release exist because of the
separate authorized act, not because of the declaration. Re-measured 2026-12-18
after that act: `gh api repos/zarc-labs/OAIF/releases` → 1, `git ls-remote --tags
origin` returns 26 lines of which 24 are non-release `archive/2026-12-18/**`
work-in-progress rescue snapshots (18 tag names plus 6 peeled entries) and 2 are the
`v1.0.0` tag object plus its peeled commit, so the true statement was formerly "no release-shaped tag" and is
now "one release-shaped tag, `v1.0.0`". Earlier wording in this preamble asserted
that no release tag, GitHub Release or release asset exists; it was accurate when
measured and is superseded here. Published artifact identities are therefore two:
the synthetic, non-normative review candidate `0.1.0-candidate.1`
(`candidates/0.1.0-candidate.1/`, MIT-licensed byte-pinned review copy), which is a
frozen candidate name rather than a version of the product, and the unsigned
artifact set attached to the `v1.0.0` Release (staged by the non-publishing
draft-checklist workflow; the Release itself is `draft: false`). The `1.0.0` contract
revision in the IDL and schema material is the **oaif/1.0.0 specification
baseline**, a separate namespace that this product bump did not change.

## [Unreleased]

### Added

- `governance/decision-records/2026-12-18-006-branch-protection-anchor-refresh.md`:
  the owner-approved anchor regeneration that issue #204 names as the only admissible
  route to correct `governance/admission-readiness.json`. Its `branch_protection`
  object now states `ENFORCED EXCEPT ADMINISTRATOR BYPASS` for both branches with the
  2026-12-18 read-back (`required_approving_review_count 1`,
  `require_code_owner_reviews`, `required_conversation_resolution`, strict required
  context `Required consolidated verification verdict`, `enforce_admins false`,
  `required_signatures false`, no ruleset), the corrected `required_job` (`verdict`,
  which is the job that produces that context — `verify` is a different job in the same
  workflow), the measurement source, and a limitation saying plainly that an
  administrator can still merge without the review or the verdict. The gate was
  strengthened, not relaxed: `tests/test_semantic_release_scope.py` still reproduces
  the historical anchor blob `3ad1c0c34bca155f97ead4cb216c41d5fdcebff5` at the
  release-scope reference commit, now additionally requires the HEAD bytes to hash to
  the declared successor `f247fc028a424c97dcf0f7a9d49638d3ed2861d1`, and requires every
  other top-level key to stay byte-identical, so only `branch_protection` can differ.
  `requirements/draft-increment-01/review-evidence-index.json` keeps its seven
  historical pins and carries the successor through `REVIEWED_SUCCESSORS`; records 002
  and 005 are byte-unchanged; `governance/branch-protection-enforcement.json` moves the
  entry from `dependent_artifacts_not_refreshed` to `dependent_artifacts_refreshed`
  instead of deleting it; `governance/build_status_site.py` no longer narrates a
  stale pin that has been refreshed. Nothing is admitted: all eight decisions stay
  `NOT RECORDED`, `normative_admission` stays `false`, and no tag, ref, protection
  setting or release is touched by this change (2026-12-18).

- `.github/workflows/shared-free-quality-review.yml`: a `workflow_dispatch`-only
  caller of `zarc-labs/.github/.github/workflows/shared-free-quality-review.yml`
  pinned at `c274b6b43efcc26043f8bc4026ad30e547c53c19` (that path and revision were
  read from the organization repository, not assumed). The job is advisory: it grants
  no approval, satisfies no required context, records no reviewer, and no gating job
  needs it. Landed from the open proposal PR #185, whose `verify` leg was red only
  because the new path had no disposition row; PR #185 is closed once this lands.
- `research/global-sdv-coverage-2026-12-18/` — a dated research register
  (`README.md`, 55 public sources across eleven stakeholder segments, plus
  `coverage-obligations.csv` with 80 proposals: 20 NEW, 24 EXTEND, 30 MAP,
  6 RECONCILE, 44 P0, every row `PROPOSED_REVIEW_ONLY`). The CSV arithmetic and the
  four baseline figures the register cites (90 requirement candidates, 16 draft
  contract identities, 20 draft specifications, 23 planning families) were
  re-measured against this tree before landing, so the register is not asserting a
  stale census. It admits nothing: no listed organization is claimed to participate
  in OAIF, endorse it, or have a verified SDV platform, and the related requirement
  IDs are trace leads rather than verified equivalence. Landed from the draft proposal
  PR #193, whose `verify` leg was red for the same missing disposition rows; PR #193 is
  closed once this lands.

- `governance/decision-records/2026-12-18-005-post-promotion-release-surface-evidence.md`
  (indexed in `governance/decision-records/index.md`): post-promotion release-surface
  evidence, `record_type: EVIDENCE`, `authorizes: false` — it cuts no tag, publishes
  nothing and authorizes no second act. Records the Wave-2 promotion of `main` to
  `3f0c8b143b5e9932f11e6464c09ee2936f712ba8` as a proven fast-forward (`main` ==
  `pre-main`; `137acf3e...3f0c8b14` reports `ahead_by 22 / behind_by 0`), the green
  verification at that exact tip (`Standalone review verification` run `50369697624`,
  all 6 jobs success including the required context `Required consolidated
  verification verdict` job `155394692862` and both gating OS legs, 820 tests OK on
  Linux, macOS and Windows; CodeQL run `50369697039`), the status-site republish run
  `50370443737` after which the live page cites exactly one 40-hex revision —
  `3f0c8b14` — and no longer cites `137acf3e`, and a fresh reproducible staging set
  at the new tip (run `50370684880`, artifact `17260600229`, 650 files,
  `DRAFT_CHECKLIST_COMPLETE`, `release-readiness.json` still `BLOCKED`,
  `staged_revision_named_in_authorization_records: false`). **`v1.0.0` was left
  untouched**: tag object `3ddcf0054d429db7dd034725ee8e94c7d607147b` still peels to
  `234a1cda7b0d42c626701588124e78bac6c4bc66` and Release `488208468` is still
  `prerelease: true` with the same 7 `uploaded` assets. The record states the
  consequence plainly — the candidate is 26 commits behind `main`, the delta is 80
  paths of which 13 are normative/interface and the tree moved `609 → 650` files, so
  the published artifact set under-describes current `main` — corrects the
  branch-protection reading (the classic protection payload carries no
  `required_pull_request` key; the requirement is under
  `required_pull_request_reviews`, and `enforce_admins` / `required_signatures` are
  both `false`, so the tip's own green verdict is the control, not branch
  protection), and leaves the candidate-revision question as an open owner decision
  across three measured options, with re-targeting `v1.0.0` excluded because a
  published tag is never moved (2026-12-18).

- `governance/decision-records/2026-12-18-004-release-act-execution.md`
  (indexed in `governance/decision-records/index.md`): execution evidence for the
  release act that record 003 authorized, not an authorization of its own. It
  re-measures the release surface on the remote after the act (annotated tag
  `v1.0.0` = tag object `3ddcf0054d429db7dd034725ee8e94c7d607147b` at
  `234a1cda7b0d42c626701588124e78bac6c4bc66`, tree
  `d84433dd8fb2cc293eb0ae29562f5a9b59cb697b`; GitHub Release `488208468`,
  `draft: false`, `prerelease: true`, 7 assets; 12 API tags of which 11 are the
  pre-existing `archive/2026-12-18/**` rescue refs), records the
  fast-forward promotion proof for `main` (ancestry checked before the ref
  update, 17 commits / 110 files), the `Required consolidated verification
  verdict` success at exactly the released revision (run `50343601355`, job
  `155302925986`) and the staging and status-site runs behind the attached
  artifacts (`50343667874` / artifact `17247219037`, `50344382323`), and states
  what the release does not claim: the tag object is unsigned,
  `required_signatures` and `enforce_admins` are `false`, the manifest reports
  `rights_clearance: NOT_RECORDED` and `source_authentication: NOT VERIFIED`, the
  production preflight stays `BLOCKED`, all eight admission decisions stay
  `NOT RECORDED`, contract authority stays `zarc-labs/ZARC`, and
  `fix/p3-numeric-conformance` stays excluded. It also fixes the immutability rule
  for this ref: `v1.0.0` is never re-targeted, so post-release work moves `main`
  forward and any repair is published as a later tag
  (`governance/decision-records/2026-12-18-003-release-act-authorization.md` stays
  the authorization of record, with `release_performed: false` because a decision
  record cannot perform a release).
- `governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md`
  (indexed in `governance/decision-records/index.md`): extends record 001 without
  superseding it. For each of the eight `NOT RECORDED` admission gates it names the
  actor class that must act (legal counsel, org owner, repository administrator,
  independent reviewer body), the concrete evidence artifact that would close it, the
  measured blocker and whether it is achievable today — and closes none of them
  (`gates_closed: 0`). It records the newly measured ecosystem facts: both consumers
  still pin OAIF `9040bd3f…` at their live `main` tips (ZARC `38927068…`, Studio
  `80f76037…`), 508 OAIF commits behind while ZARC and Studio moved 812 and 1102
  commits since 2026-12-14; OAIF carries 1 of the 16 interface schema files that ZARC
  and Studio hold byte-identically 16/16; the OAIF outcome taxonomy shares only 4
  tokens with ZARC's 9-member `enum zarc_result`. It lists five exact
  `ADMIN_ACTION_REQUIRED` commands, none of which was executed, and it reports a
  stop-and-report conflict rather than editing a gate: `governance/admission-readiness.json`
  said `ADMINISTRATION REQUIRED` for both branches although both are protected,
  because `tests/test_admission_readiness.py` asserts that exact dictionary and
  `tests/test_semantic_release_scope.py` requires the file's bytes to equal release-scope
  anchor blob `3ad1c0c34bca155f97ead4cb216c41d5fdcebff5`. Correcting the file needs
  owner-approved anchor regeneration, so the truthful gate content lives in this record
  instead and the file was left byte-identical (2026-12-18).

- `governance/full-tree-audit-evidence-2026-12-17.json` and
  `tests/test_full_tree_audit_evidence.py`: measured audit evidence for issue
  #24. Reconciles the disposition ledger's `baseline_commit`
  (`95b7604`, 29 tracked files) against the current tree and concludes the
  pair is an immutable historical pointer rather than a stale value, so it is
  left byte-identical. Records the SPDX header rollout metric (4 files at
  `51859e7` to 238 files at `c802ab7`, rolled out by `70d22e2` and merged by
  pull request #147), the verification commands actually executed at
  `c802ab7`, and a deterministic triage of all 87 `COMPLETE` disposition
  entries. The ledger `status` stays
  `PROVISIONAL_DISPOSITION_NOT_FULL_AUDIT`; no status is upgraded and nothing
  normative is admitted. The test recomputes every recorded number from the
  live tree and the Git object database (issue #24, 2026-12-17).
- Draft release staging workflow `.github/workflows/release-staging.yml`
  (`workflow_dispatch`, optional exact revision): double-builds and verifies
  the release manifest, review SBOM, unsigned manifest provenance, draft
  publication checklist and SHA-256 checksums for an exact revision, confirms
  `--require-publication` and the production preflight both refuse
  authorization, and uploads the staged set as a CI artifact. It never
  publishes, tags, signs or claims production qualification (issue #25,
  2026-12-17).
- `governance/branch-protection-enforcement.json`: records the live observed
  protection state of `main`/`pre-main`, the desired state per the approved
  branch policy, and the exact administrator `gh api` commands to apply it.
  Documents the action; performs no enforcement (issue #23, 2026-12-17).
  Extended 2026-12-18 with the enforcement that was subsequently applied to
  both branches: the exact payload, the API-shape constraint that the classic
  protection endpoint rejects the whole update unless `restrictions` is supplied
  explicitly, and an independent readback of all nine settings on each branch.
  Six of the seven approved-policy elements are applied. The
  administrator-bypass prohibition is deliberately left unapplied and recorded
  as an owner decision, because a required approving review combined with
  `enforce_admins: true` cannot be satisfied in an estate with no second human
  reviewer. The record also reports that
  `governance/admission-readiness.json` read `ADMINISTRATION REQUIRED`
  for both branches and was a blob-pinned release-scope anchor at
  `3ad1c0c`, so refreshing it — and the published status-site text derived from
  it — was owner-gated and was not worked around; the authorized refresh landed the
  same day under decision record 006 (issue #23, 2026-12-18).
- `governance/admission-decision-review-2026-12-17.json`: honest assessment of
  the eight admission gates for issue #16. All eight remain NOT RECORDED and
  none is recordable under delegated-agent authority, because the recorded
  owner delegation explicitly excludes independent assessment, rights
  clearance and exact-revision publication authorization (2026-12-17).
- Public status site pipeline: `governance/build_status_site.py` generates a
  deterministic HTML/JSON status page derived only from committed artifacts
  (project policy decision, admission readiness record, draft interface
  registry, committed file inventory) with an optional publish-time open-issue
  snapshot; `.github/workflows/publish-status-site.yml` (workflow_dispatch on
  `main`) rebuilds it twice, compares bytes, refuses to publish without the
  honest status declarations, and deploys via GitHub Pages. The site states
  no implemented capability beyond the records and marks every open gate as
  not implemented/NOT RUN (2026-12-17). Covered by
  `tests/test_status_site.py` in the standalone suite (2026-12-17).
- Dedicated regression test for the cross-language observation exchange entry
  point (`tests/test_exchange_observations.py`), covering the entry-point
  result contract, shared-vector agreement between the Python and JavaScript
  admission rules, and both refusal paths (2026-12-17).
- Consolidated CI gates in the standalone review workflow: a `terminology` job
  that verifies the D01 controlled terminology layer against the candidate
  register, and a `Required consolidated verification verdict` job that fails
  when any consolidated verification job does not succeed (2026-12-17).
- Root `CHANGELOG.md`, `SUPPORT.md` and `GOVERNANCE.md` hygiene documents,
  derived strictly from existing authoritative material (2026-12-17).
- Exact-revision literal caller evidence for all 23 shared record types at the
  current downstream mains (`governance/caller_evidence_census.py`,
  `governance/record-type-caller-evidence-2026-12-17.json`,
  `tests/test_record_type_caller_evidence.py`); review input only, no semantic
  or rights clearance inferred (issue #56) (2026-12-17).
- Registry entries, review specifications and semantic-index profiles for the
  already-implemented D03 numeric semantics and D04 observation stream /
  envelope extension contracts
  (`registry/draft-interfaces.json`,
  `specifications/draft-d03-numeric-semantics.md`,
  `specifications/draft-d04-observation-stream.md`,
  `specifications/draft-d04-observation-envelope-extension.md`,
  `metamodel/review-01/coverage.json`,
  `conformance/run_review.py`); all remain DRAFT with rights NOT_RECORDED and
  no normative admission (issue #57) (2026-12-17).
- Complete semantic metamodel mappings for the three registry identities the
  standards wave registered without mapping
  (`metamodel/review-01/contracts.json`,
  `metamodel/review-01/coverage.json`): `draft.oaif.d03-numeric-semantics/1`,
  `draft.oaif.observation-stream/1` and `draft.oaif.observation-envelope-extension/1`
  now carry the full 32-attribute review model, so no draft registry identity
  remains `MAPPING_PENDING`. Each mapping is traced to existing candidate
  requirements and to the contract's own registered specification and fixture
  family; no runtime code, product struct layout or new normative obligation is
  added (`metamodel/review-01/README.md`, issue #57,
  DELEGATED_AGENT_EXECUTED_2026-12-18) (2026-12-18).
- Per-row provenance gate for the review metamodel
  (`metamodel/validate_review.py`, `tests/test_review_metamodel.py`): every
  contract row must record a 40-hex `evidence_commit` and a specification that
  exists in the tree, and the test resolves the claim against Git by requiring
  the revision to be reachable from HEAD and to actually contain the row's
  specification and registered vector file. The series base pin
  `a3ecd16e2a326f6c0c2ed5ca1c0f6b0f8ee3afac` is asserted unchanged so a later
  row can never claim inspection at a revision that did not hold its sources.
  Eight new positive and negative cases take the module from 12 to 20
  (issue #57) (2026-12-18).
- Reviewed successor pins for the two consolidated evidence inputs the mapping
  completion changed (`tests/test_consolidated_evidence.py`):
  `metamodel/review-01/contracts.json` and `tests/test_review_metamodel.py`
  keep their historical pins and now require the exact reviewed successor at
  the index's recorded source revision, following the existing
  `registry/draft-interfaces.json` precedent. Unlisted drift still fails
  (issue #57) (2026-12-18).
- Portable simulation/observation/engineering interoperability profile
  qualification review input
  (`docs/interop-profile-qualification-2026-12-17.md`,
  `tests/test_interop_profile_qualification.py`); qualified as review input
  only, external mappings remain unqualified (issue #59) (2026-12-17).
- Review-only consumption pin manifest with immutable candidate digests at the
  recorded OAIF main and read-only consumer reference observations
  (`governance/build_consumption_pins.py`,
  `governance/consumption-pin-manifest.json`,
  `tests/test_consumption_pin_manifest.py`,
  `docs/draft-consumer-adoption.md`); no release authorization inferred
  (issue #60) (2026-12-17).

- `LICENSING.md` and `REUSE.toml`: the single-record licensing posture —
  executed Apache-2.0 appendix ("Copyright 2024-2026 ZARC Labs"), SPDX
  header policy for hand-written source, REUSE annotations for generated
  JSON data files, the frozen blob-pinned evidence exclusions, the D06
  vendor-neutrality exception and the immutable MIT candidate
  dual-posture exception (PR #147, 2026-12-17).
- SPDX `SPDX-License-Identifier`/`SPDX-FileCopyrightText` headers across
  hand-written Python, Node ESM, C/C++/header, CMake and workflow source;
  generated artifacts carry identifiers plus "Generated from" markers
  (PR #147, 2026-12-17).
- `CODE_OF_CONDUCT.md`: Contributor Covenant 2.1 with enforcement via the
  repository private advisory channel and GitHub abuse reporting.
- `.github/ISSUE_TEMPLATE/spec-comment.yml`: YAML issue form for
  specification comments (spec ID, comment type, normative vs editorial).
- `.gitattributes`: LF normalization (`* text=auto eol=lf`) with binary
  rules; the repository is LF/UTF-8 by contract.
- `.github/dependabot.yml`: weekly pip updates for the hash-pinned
  `tests/requirements.txt` and SHA-pinned GitHub Actions updates.
- `CMakePresets.json` and an explicit `VERSION 0.1.0` on the
  `OAIFReview` project (matching the synthetic review-candidate identity;
  not a release); the `review` and `review-make` presets configure and
  build the standalone review libraries and tests.
- `specifications/README.md` (OAIF-STD-001..020 registry with the
  content-frozen draft map), `docs/spec-template.md` and the RFC 2119/817
  normative-keywords section with the sole-normative-language (English)
  policy in `specifications/draft-common-vocabulary.md` (PR #148,
  2026-12-17).
- `governance/decision-records/2026-12-18-001-release-claim-scoping.md`
  and `governance/decision-records/index.md`: the first record of a new
  decision-record directory, recording the delegated decision (provenance
  `DELEGATED_AGENT_DECISION_2026-12-18`; no reviewer, approver or
  acceptance date is recorded) that the OAIF interface library 1.0.0 is
  an engineering / conformance candidate version and not a claim of
  normative admission, legal or trademark clearance, independent-
  conformance certification or production readiness. The record enumerates
  all eight decisions that `governance/admission-readiness.json` holds
  `NOT RECORDED` (`contract-rights`, `public-namespace`,
  `trademark-clearance`, `license-and-contributor-terms`,
  `semantic-and-compatibility-review`, `independent-conformance`,
  `release-authorization`, `consumer-cutover`) with the named blocking
  scope and the authority that alone can clear each, and reports the
  live published-surface measurement of 2026-12-18: the status site,
  `status.json`, README, SUPPORT, SECURITY, LICENSING and the
  specification drafts make no admission, certification or production
  claim beyond the `NOT RECORDED` state, while
  `governance/production-qualification.md` line 11 asserts a `pre-1.0.0`
  tag that does not exist (measured then: 0 releases and no fetchable release
  tag; re-measured 2026-12-18 the remote carries 11 non-release
  `archive/2026-12-18/**` snapshot refs alongside 0 version tags and 0 GitHub
  Releases, which is why the corrected wording is scoped to *release* tags);
  record 001 left that file alone and reported the false claim to the owner
  instead. The 2026-12-18 governance-reality wave below is the change that
  repaired it. Record 001 decides no admission, creates
  no release tag and authorizes no publication.
  `tests/test_release_claim_scoping.py` gates the record against the
  live admission register, the index row, the naming convention and the
  README status banner (owner delegation of 2026-12-18, 2026-12-18).

- Wave-2 governance, provenance and identity registers, each `REVIEW_ONLY` with
  `normative_admission: false` and its own gate under `tests/`:
  `governance/authority-index.json` (`oaif.governance-authority-index/1`,
  `tests/test_authority_index.py`) states which register governs which question
  across 48 registers and 35 precedence domains, records that no register holds
  `publication_authorization`, and keeps precedence acyclic and mirrored;
  `governance/platform-coverage.json` (`tests/test_platform_coverage.py`) records
  the measured before/after OS posture of the eight consolidated-verdict legs
  (OAIF-B06); `governance/external-standards-register.json` (24 rows,
  `tests/test_external_standards_register.py`) and
  `governance/external-standard-edition-census.json` (16 artifact rows,
  `tests/test_external_standard_edition_census.py`) name the external standards
  and IEEE 754 editions each surface cites, with no `ALIGNED`/`COMPLIANT`
  vocabulary member and unverified clause identifiers left as `NOT VERIFIED`;
  `governance/rfc-keyword-rights-review.json` (`tests/test_rfc_keyword_rights_notice.py`)
  records the IETF-Trust attribution posture for RFC 2119/8179 text;
  `governance/requirement-testcase-traceability.json`
  (`tests/test_requirement_testcase_traceability.py`) measures requirement-to-case
  linkage as a floor-bearing number — at authoring 5 of 90 candidate requirements
  reach a conformance case or vector fixture, 83 reach a repository test module and
  64 carry no conformance-case link, with every trace row `NOT_VERIFIED`;
  `research/source-provenance.json` and
  `requirements/draft-increment-01/source-traceability.json`
  (`tests/test_research_source_provenance.py`,
  `tests/test_source_traceability_coverage.py`) put licence, retrieval-date and
  verification posture on all 47 screened research sources and measure
  requirement-to-source traceability (100% decision-traced, 10% directly
  source-traced) without adding any trace claim;
  `governance/zarc-derivation-register-v1.json` with
  `governance/validate_zarc_derivation.py` pins the ZARC revision the profile
  drafts claim to have been informed by and marks the independent verification of
  that claim `NOT_RECORDED`; `idl/namespace-authority-v1.json` and
  `idl/schema-identity-v1.json` (`tests/test_namespace_authority.py`,
  `tests/test_schema_identity.py`, `node conformance/check_namespace_authority.mjs`)
  declare the namespace root, the reserved/partner/open segments, the
  scoped-uniqueness rule and the `urn:oaif` token's unregistered status;
  `schemas/draft-observation-v2.json` and `schemas/draft-observation-envelope-v2.json`
  are the review-only v2 schema revisions; and
  `governance/specification-corrigenda.json` (`oaif.specification-corrigenda/1`,
  `tests/test_specification_corrigenda.py`) is the register for defects found in
  byte-frozen surfaces, described under Fixed below (Wave-2 integration,
  2026-12-18).

### Changed

- `GOVERNANCE.md` item 3 now names the immutable source of the retracted DCO
  reading instead of pointing at a timestamp: it quotes the `measured_blocker` line of
  `governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md`
  ("`web_commit_signoff_required` true covers web-authored commits"), states that the
  record keeps its wording as authored because decision records are immutable, and
  places the correction here. The same item's sign-off census was refreshed: 4 at
  `ec01cf3d`, 8 at `3f0c8b1`, and 8 at the live `pre-main` tip `49fe37d`, replacing the
  sentence that cited `w3/codeowners` as an unmerged head after it had merged. This
  closes the last documentation residue of the governance re-read; the remaining DCO
  limits (not retroactive, administrator-mergeable while `enforce_admins` is `false`,
  GitHub-side only) are unchanged measurements, not new claims.

- Owner-authorized codename cutover
  (`governance/codename-cutover-decision-2026-12-18.json`, DELEGATED_AGENT
  provenance, owner directive 2026-12-18): the 104 renameable track-codename
  paths of `docs/codename-rename-map.md` section 5 were renamed to their
  semantic names and every in-tree path reference updated in the same commit.
  Deliberately preserved: the 19 immutable `test-vectors/*-v1.json` vectors,
  the 27 published contract/schema IDs (wire-format ID migration stays at the
  1.0.0 boundary — no alias mechanism exists in the tree), GitHub workflow
  job/step names, and the historical entries of this changelog (append-only).
  The three byte-frozen specifications
  (`draft-d03-numeric-semantics.md`, `draft-d04-observation-envelope-extension.md`,
  `draft-d04-observation-stream.md`) were renamed with a content-identical,
  owner-recorded pin refresh in `governance/semantic-release-scope-review.json`
  validated by `tests/test_semantic_release_scope.py`.
- Consolidated duplicated governance code: one shared read-only Git-object
  reader (`git`, `require_commit`, `commit_tree`, `commit_timestamp`,
  `tree_entries`, `read_blobs`, `CommittedSource`, `committed_source`,
  `read_committed`, `committed_bytes`) and one shared SPDX/provenance path
  (`spdx_document`, `spdx_file_entry`, `spdx_relationships`,
  `package_verification_code`, `builder_identity`, `provenance_envelope`) live
  in `governance/build_review_bundle.py`. `validate_census`,
  `release_manifest`, `release_sync_manifest`, `compatibility_matrix`,
  `sbom_generator`, `provenance_recorder`, `publication_checklist` and the
  review bundle builder now use them instead of parallel copies (2026-12-17).
- The offline review-bundle consumer still needs only the two standard-library
  modules `governance/build_review_bundle.py` and
  `governance/verify_review_bundle.py`; generated SBOM, manifest, archive and
  provenance schemas are unchanged (2026-12-17).
- Uniform specification status header blocks (stable OAIF-STD ID,
  version, honest status, contract registration state) retrofitted onto
  the eight non-frozen specification drafts, and clearly normative
  obligations/permissions upgraded to uppercase RFC 2119/8179 keywords
  without meaning change (PR #148, 2026-12-17).

### Fixed

- Release-surface wording that asserted the `v1.0.0` GitHub Release is flagged a
  pre-release. Measured 2026-12-18T22:21Z with
  `gh api repos/zarc-labs/OAIF/releases/488208468`: `draft: false`,
  `prerelease: false`, `published_at: 2026-12-18T16:59:55Z`,
  `updated_at: 2026-12-18T20:51:04Z` — the flag was cleared on the platform after
  records 004 and 005 measured it set, so those records keep their own snapshots
  and carry a dated addendum instead of being rewritten. Corrected in `README.md`,
  this file's preamble, `docs/semantic-release-scope-review.md` and
  `governance/production-qualification.md`, whose exact-blob successor pin moves
  with it. The platform flag is a listing label, not an assurance state: the
  release publishes a candidate only, `normative_admission` stays `false`, all
  eight admission decisions stay `NOT RECORDED`, and qualification stays
  `NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE` (2026-12-18).

- Use `PYTHON` when set and `python3` otherwise instead of a hardcoded
  `python` launcher in the Node D05 gate and participant relay
  (`conformance/check_service_d05.mjs`,
  `conformance/d05-interop/participant_node.mjs`), and use `sys.executable`
  in the publication checklist tests (`tests/test_d09_publication_checklist.py`),
  so the review checks run on hosts that only provide `python3` (2026-12-17).
- Reject unsafe member paths before extracting the `git archive` used by the
  consolidated review runner (`conformance/run_review.py`) (2026-12-17).
- Report a missing or oversized draft profile archive with exit 1 instead of a
  traceback (`governance/verify_draft_profile_bundle.py`) (2026-12-17).
- State the full standalone verification prerequisites (Node.js, C11/C++
  compiler, CMake with CTest, Python launcher) in `README.md` and
  `docs/draft-conformance-guide.md` (2026-12-17).
- Correct documentation drift: CHANGELOG CI trigger description, the D05 track
  report command (`conformance.interop_campaign`), and "registered" instead of
  "approved" check adapters in the draft conformance guide (2026-12-17).
- Raise the standalone review workflow `verify` job timeout to 30 minutes, and
  remove the duplicated committed-file reader in
  `governance/publication_checklist.py` and duplicated Git helper in
  `governance/compatibility_matrix.py` (2026-12-17).
- Correct documentation drift left by the 2026-12-18 codename cutover, and gate
  the class. A sweep of every repository-relative path and Python module path
  cited in `specifications/*.md` against the HEAD tree found nine dangling
  citations across four documents: eight are pre-cutover names that the rename
  retired (`conformance/numeric_vectors_d03.py`,
  `conformance/check-numeric-vectors-d03.mjs`,
  `tests/native/d03_numeric_vectors.c`,
  `tests/native/d03_numeric_vectors.cpp`,
  `tests/test_d03_numeric_vectors.py`, `tests/test_d04_epoch_model.py`,
  `tests/test_d04_provenance_idl.py`,
  `tests/test_d04_observation_extensions.py`), and one is a correctly attributed
  citation into ZARC (`src/engineering/simulation/host_resources.py`), not a
  defect. All eight genuine ones sit in the three byte-frozen specifications
  pinned by `governance/semantic-release-scope-review.json`, where an in-place
  citation repair changes the bytes
  `tests/test_semantic_release_scope.py` pins and therefore needs an
  owner-recorded pin refresh; they are recorded as checked exemptions rather
  than repaired here. `governance/production-qualification.md` told a maintainer
  to preserve a `pre-1.0.0` tag: at that measurement the repository had no
  version tag and no GitHub Release, so the line cites the commit
  `088d70c2e30953c09c46e988a8ce422d35174402`
  instead, states that no version tag is published, and notes that the `1.0.0` tag is an
  owner release action. `tests/test_specification_path_citations.py` is the
  durable fix: it fails on any specification citation that does not resolve,
  admits only the two checked exemption reasons, voids a frozen-document
  exemption the moment its register pin moves, and refuses a stale exemption, a
  stale attribution, or a sweep that matched nothing (2026-12-18).
- `governance/production-qualification.md` told a maintainer to preserve a
  `pre-1.0.0` tag. That tag is gone, so the line cites the commit
  `088d70c2e30953c09c46e988a8ce422d35174402` instead and notes that publishing a
  `1.0.0` tag is an owner release action. Its wording there said the repository has
  no tag at all, which the 2026-12-18 re-measurement disproved: 11 non-version
  `archive/2026-12-18/**` snapshot tags exist
  (`git ls-remote --tags origin | wc -l` → 11), with 0 version tags and 0 GitHub
  Releases. The record now says "no version tag", the claim that actually matters
  (2026-12-18).
- Governance records that contradicted the live repository are re-recorded against
  read-only measurement, with the measuring command written next to each value in
  `governance/decision-records/2026-12-18-002-governance-reality-reconciliation.md`.
  `GOVERNANCE.md` claimed `CODEOWNERS` assigns all paths to `@NewtonRedRing` and
  that the organization has no teams; both were false — the team
  `@zarc-labs/maintainers` exists and holds all 27 rules, and every one of those
  rules reports `Unknown owner`
  (`gh api repos/zarc-labs/OAIF/codeowners/errors` → 27), so the owner string is
  inert and is now stated as such.
  `governance/branch-protection-enforcement.json` kept a pre-enforcement assertion
  that `required_status_checks` was "NOT ENABLED" and that `pre-main` was
  unprotected; a dated `reverification_2026_12_18` block now records the applied
  configuration together with the gaps that remain (`enforce_admins: false`,
  `required_signatures: false`, 27 unresolved owner rules, one-member org), and it
  corrects that record's stale "GOVERNANCE.md is 119 lines" citation (measured 136
  at `ec01cf3d` before this wave). `governance/production-qualification.md` asserted
  empty tag and release lists; re-measured on 2026-12-18 the repository carries 11
  non-version `archive/2026-12-18/**` tags, 0 version tags and 0 releases, and its
  "protected=false / HTTP 403" branch observation now carries the live values and
  the commands that read them. The same absolute census in
  `governance/decision-records/2026-12-18-001-release-claim-scoping.md` ("0 tags")
  is restated as *no version tag and no GitHub Release* with the 11 archive refs
  named; record 001 stays `ACCEPTED` because only its measurement wording was
  stale, not its decision. Both re-recorded blob-pinned files
  (`governance/production-qualification.md`, `governance/maintenance-review-model.json`)
  are paired with their exact successor blobs in
  `tests/test_consolidated_evidence.py`. `SECURITY.md` described OAIF as "a normative
  interface-specification repository", contradicting `README.md` and
  `normative_admission: false`; the wording now says draft and unadmitted, and
  records that private vulnerability reporting is disabled
  (`gh api repos/zarc-labs/OAIF/private-vulnerability-reporting` → `enabled: false`).
  `docs/codename-rename-map.md` prose cited 106 renameable paths and 17 immutable
  vectors where the authoritative cutover record holds 104 and 19
  (`len(d['renames']), len(d['preserved_immutable_vectors'])` → `104 19`; 19
  codename-bearing `test-vectors/*-v1.json` files live, also 19 at the map's own
  revision `5c43591`). `docs/standards/naming-exceptions.json` named
  "OAIF maintainers" as owner on all 38 rows, a label that resolves to nobody; the
  field now names the sole accountable account and says why that is not independent
  review. `docs/README.md` indexes the 20 `docs/track-reports/` files with a
  per-file reader census (4 read, 16 with zero code readers) and their
  informational status; none was deleted, because deletion is an owner decision.
  `governance/consumption-pin-manifest.json` now labels its consumer commits as
  point-in-time sibling-local observations that were never remote-verified and
  records the 2026-12-18 remote re-measurement showing both are stale against each
  consumer's live `main`. `SUPPORT.md` no longer directs reporters to a disabled
  channel or asks for "one independent approval" as though it were obtainable. No
  gate was weakened, no admission decision was recorded, and no GitHub setting was
  changed by this work (2026-12-18).
- The `[1.0.0]` entry below no longer opens with "First product release of the
  frozen interface baseline". Nothing was released: `gh api
  repos/zarc-labs/OAIF/releases` → 0 and no version tag exists. The lead sentence now
  declares the version and states that it is not a release, consistent with
  `governance/decision-records/2026-12-18-001-release-claim-scoping.md`, which
  records `release_performed: false` and calls product 1.0.0 "a possible future
  version, not authorized" (2026-12-18).
- Land the remediation wave green. The consolidated verification verdict on
  `pre-main` was red at `c7e3acd` on ten checks, and none of them were
  advisory: `CMakeLists.txt` used the CMake 3.25+ `math(<var> <expr>)` form
  under `cmake_minimum_required(VERSION 3.20)`, so configure failed with
  `math does not recognize sub-command vector_last` and took the native CTest
  surface with it (`math(EXPR ...)` at all three sites);
  `tests/test_verification_bundle_disposition_review.py` referenced a bare
  `records_in` where the class attribute is `self.records_in`, so a refusal
  gate raised `NameError` instead of asserting; and the disposition ledger was
  missing the rows for `idl/version-domain-v1.json`,
  `metamodel/check_version_domain_parity.mjs` and
  `test-vectors/d08-version-compat-v1.json`, which made
  `governance/draft_admission.py` raise `disposition coverage mismatch` and the
  full-tree audit record disagree with the live tree. The frozen-blob pin
  registers now carry explicit reviewed successors instead of silently
  re-pinning: seventeen test modules cited by
  `requirements/draft-increment-01/review-evidence-index.json` gained the
  verification-bundle disposition marker comments (and
  `tests/test_stateful_profiles.py` the added `CompatibilityClauseTests`),
  `governance/source-audit-019.json` / `-021.json` / `-022.json` and
  `metamodel/storage-ownership-review-01/model.json` gained successor arms for
  `tests/test_observation_profile.py`, `metamodel/communication_review.mjs`
  (whose version-domain constants keep the same accepted bounds) and
  `tests/test_measurement_diagnostic_profiles.py`, and each arm still reproduces
  the audited blob at its own audit commit before requiring the successor. No
  pin was widened, no `NOT RECORDED` decision changed, and every catch-all that
  rejects unlisted drift is intact. `README.md`'s release-status sentence is
  scoped to the candidate that decision record 003 authorizes, and
  `docs/semantic-release-scope-review.md` now states the measured tag census
  rather than an absolute "no tag" (2026-12-18).
- Release-act wording is scoped rather than absolute. `README.md` stated "no
  tag, GitHub Release or release asset exists"; it now says a version
  declaration *by itself* creates none and points at
  `governance/production-qualification.md` for the measured release surface.
  The same README paragraph claimed building the same commit twice yields
  byte-identical output, which the generator already qualifies: commit-derived
  content is byte-identical and the live open-issue snapshot is the single
  unpinned exception. `governance/production-qualification.md` recorded that
  publishing a `1.0.0` tag "is not authorized here"; the owner authorized that
  release act later on 2026-12-18 for an **engineering / conformance
  candidate** only, so the line now carries the authorization and its limits
  instead of a blanket refusal, and states plainly that the eight admission
  decisions remain `NOT RECORDED`. That record gains an `## Amendments`
  section carrying the same corrections, because its dated findings quoted the
  pre-correction README line and asserted "0 tags, 0 releases" at the instant
  before the archive refs were re-published. The `[1.0.0]` entry's quotation of
  "a possible future version, not authorized" is likewise dated to that
  measurement. `tests/test_consolidated_evidence.py` carries the
  reviewed-successor pin for the amended qualification record, and the
  catch-all that rejects unlisted drift is untouched (2026-12-18).

- The frozen numeric-semantics defect is recorded as a corrigendum instead of
  editing the frozen file. `specifications/draft-numeric-semantics.md:34` states
  ``km_to_miles(x)`` as `x * 1.609344`; 1.609344 is kilometres per mile, so the
  frozen line specifies the inverse of the operation its name declares, and the
  frozen `test-vectors/d03-unit-conversion-v1.json` reproduces it (1 km recorded as
  `0x3FF9BFDF7E8038A0` = 1.609344 rather than `0x3FE3E245D6AABF84` =
  0.621371192237334 mi). Both files are digest-pinned, so neither was touched:
  `governance/specification-corrigenda.json` (CORR-2026-12-18-001, finding OAIF-C09)
  names the pinned blob, quotes the defective line at its position, states the
  corrected semantics, and names the successor surfaces that carry them, with
  `tests/test_specification_corrigenda.py` re-deriving every expectation from the
  1959 international mile definition by exact rational arithmetic rather than
  reading it back out of the vector file. The gate also pins two measured subtleties
  the prose would otherwise lose: the operative divisor is binary64(`1.609344`)
  rather than the exact rational, which one `-v2` vector
  (`d03-anchor-hundred-km`) discriminates, and division and
  multiply-by-reciprocal differ by one unit in the last place at seven kilometres
  while the `-v2` family itself does not discriminate the two policies. It reddens if
  the frozen bytes ever change, which would make the corrigendum stale rather than
  the file repaired, and it states that an owner pin refresh is the only route to
  correcting the frozen text. `GOVERNANCE.md`, `docs/track-reports/numeric-semantics-track-report.md`
  and `governance/external-standard-edition-census.json` point at the register; the
  frozen specification itself deliberately does not, because naming it there would
  require editing a pinned surface (Wave-2 integration, 2026-12-18).
- Numeric oracle revisions. Seven semantic `-v2` vector revisions
  (`test-vectors/d03-{fixed-point,integer-edge,precision-boundary,rounding-modes,saturation,unit-conversion}-v2.json`
  and `test-vectors/floating-point-model-v2.json`) now carry the executed
  expectations, each declaring `supersedes`, an `oracle_provenance` block naming how
  every expectation was produced, and the live evaluator paths; the byte-frozen `-v1`
  families stay unmodified as history and `tests/test_numeric_vector_revision_freeze.py`
  holds that split. `conformance/floating_point.py` adds a separately coded Python
  evaluator beside the Node, C11 and C++11 ones, and each vector set states plainly
  that four evaluators authored in one campaign are a cross-language consistency
  check, not four independent oracles. `specifications/draft-floating-point-model.md`
  names the deliberate deviations (ties-away, `OVERFLOW` before rounding) as
  deviations rather than IEEE 754 behaviour, and no IEEE 754 conformance claim is
  made because no licensed copy of the standard was read (Wave-2 integration,
  2026-12-18).
- The two newly gating OS legs were red on their first execution and are now green,
  with each cause attributed from the job logs of run `50360987652` before anything was
  changed. `.github/workflows/standalone-review.yml` declared no shell for
  `platform-windows`, so its first step ran under pwsh and `set -eu` failed before any
  test executed; the shell is now declared once at job level rather than per step, which
  also means a future step cannot inherit pwsh silently. Four tracked C/C++ sources ended
  without a final newline, which clang rejects under `-pedantic -Werror`
  (`-Wnewline-eof`) while GCC stays silent, so only a macOS leg could observe the defect
  at all; the four blob identities appear in no governance register, so the repair needed
  no pin refresh. `tests/test_research_source_provenance.py` passed `newline=` to
  `Path.read_text`, an argument added in Python 3.13 while CI pins 3.12, so the gate could
  not construct its class on any runner and its 10 tests were silently absent (810 executed
  rather than 820). And `governance/specification-corrigenda.json` pinned three
  `COMPLETE` paths under a `git_blob` key, exceeding the pin-label drift ceiling by exactly
  those rows: the ceiling moved 308 → 311 with the per-path reason recorded at the constant
  rather than relabelling executable rows as `CONTROLLED EVIDENCE`, which the sibling gate
  refuses (measured green on all three legs at `pre-main 033bd06c`, run `50364881622`;
  `governance/platform-coverage.json` `execution_verification`; Wave-2 tail, 2026-12-18).

## [1.0.0] - 2026-12-18

**This entry declares a version; the release itself is a separate authorized
act, recorded in `governance/decision-records/2026-12-18-004-release-act-execution.md`.**
When this entry was written, no product release of OAIF existed: `gh api
repos/zarc-labs/OAIF/tags` and `.../releases` were re-read on 2026-12-18 and
showed **0 version tags and 0 GitHub Releases** (the only refs were 11
non-version `archive/2026-12-18/**` WIP snapshot tags). That measurement is
superseded by the release act executed later the same day: re-measured after it,
`.../releases` → **1** (`488208468`, `prerelease: true`, 7 draft assets) and the
release-shaped tag filter resolves **`v1.0.0`** (annotated tag object
`3ddcf0054d429db7dd034725ee8e94c7d607147b`) at
`234a1cda7b0d42c626701588124e78bac6c4bc66`. This entry declares the **OAIF interface library version 1.0.0** as an
engineering / conformance candidate, stated once in this repository at the
`project(OAIFReview VERSION 1.0.0 ...)` declaration in `CMakeLists.txt` and
derived or validated everywhere else. Per
`governance/decision-records/2026-12-18-001-release-claim-scoping.md`, product
1.0.0 was recorded there (2026-12-18, before the release authorization) as "a
possible future version, not authorized"; the owner authorized the release act
for this candidate later the same day, as that record's `## Amendments` section
states; the interface baseline it
names is frozen for review purposes only, and the eight admission decisions
remain `NOT RECORDED`.

### What 1.0.0 is

- The first product version of the OAIF interface library (`OAIFReview` CMake
  package): the reviewed review-only C libraries `numeric`, `counter` and
  `model_metadata`, their installed headers, and the draft interface, IDL,
  schema and test-vector material this tree carries.
- The version whose interface baseline is frozen for this release, i.e. the
  contracts recorded in `registry/draft-interfaces.json` and
  `governance/semantic-release-scope-review.json` at this revision.
- Distinct from the **oaif/1.0.0 specification baseline**: the contract revision
  `1.0.0` in `idl/draft-observation-envelope-v1.json` and the contract version
  identities `...@1.0.0` are normative specification identities. They were already
  `1.0.0` before this bump, were not renumbered by it, and are not the product
  version. `draft-`/`v1`/`v2` series names and `urn:oaif:` schema `$id`s are
  likewise unchanged.
- Also distinct from the review candidate identity `0.1.0-candidate.1`
  (`candidates/0.1.0-candidate.1/`), an immutable byte-pinned artifact name that
  keeps its own identifier and is not a version of the product.

### What 1.0.0 does NOT claim

- **Conformance NOT RUN as a release qualification.** No normative admission:
  `normative_admission` remains `false` throughout, and the recorded conformance
  results are draft/review-scope executions, not a qualification campaign.
- **Interoperability NOT RUN** as an admitted cross-product claim. The recorded
  cross-language exchange and interop campaign outputs are draft review evidence.
- **Independent review not recorded.** All eight release admission decisions in
  `governance/admission-readiness.json` remain `NOT RECORDED`, including
  `independent-conformance`, `semantic-and-compatibility-review`,
  `contract-rights`, `public-namespace`, `trademark-clearance`,
  `license-and-contributor-terms`, `consumer-cutover` and `release-authorization`.
- **No certification, no production qualification and no publication
  authorization.** `governance/production-qualification.md` remains
  `NOT QUALIFIED / NOT AUTHORIZED FOR PRODUCTION RELEASE`, the production
  preflight `governance.release_readiness --require-production` still exits 2,
  and `governance/release_sync_manifest.py` still reports OAIF's version identity
  as `OBSERVED_TARGET_NOT_APPROVED`.
- **The version declaration is not the release.** This declaration created no tag,
  GitHub Release or release asset by itself. The owner-authorized release act of
  2026-12-18 later cut the `v1.0.0` tag and published one prerelease-marked
  GitHub Release with seven unsigned draft artifacts at
  `234a1cda7b0d42c626701588124e78bac6c4bc66`, as measured in
  `governance/decision-records/2026-12-18-004-release-act-execution.md`. That act
  publishes a candidate; it creates no admission, clearance, certification or
  production claim, and no signed or authenticated asset is attached to any
  revision.

Historical entries below are preserved verbatim and are not renumbered.

## Historical milestones (from Git history)

- **2026-12-14** — Project bootstrap (`1c74e05`, "Bootstrap OAIF project scope
  without publishing normative contracts"); approved project policy decision
  recorded; pinned interface candidates inventoried; synthetic exchange review
  candidate `0.1.0-candidate.1` added (`309b821`).
- **2026-12-15** — Owner-approved licensing amendment: Apache-2.0 default for
  eligible new code and specifications
  (`24727ee`, `9cf8ec0`, `governance/licensing-policy-amendment.json`);
  interface discovery increments recorded; Programme D semantic and profile
  review increments developed.
- **2026-12-16** — Programmes D01–D09 and E08 review increments integrated
  (`62eb4d5`, `a5360a2`, PR #137 `f91799e`); D01 normative terminology review
  layer recorded (`requirements/draft-increment-01/normative-terminology-review-2026-12-16.json`).
- **2026-12-17** — CI model consolidated into a single standalone review
  workflow that runs on push and pull request to `main` and `pre-main`
  (`291a647`, `acc5d1a`); community surfaces, counter fixture parity and interop
  campaign naming fixes (`7647534b`, issues #138–#140); portability/encoding
  and compiler-fallback fix waves (`5b58976`, `d42c11b`); Apache-2.0 SPDX
  header added to the standalone review workflow (`4240dbc`).