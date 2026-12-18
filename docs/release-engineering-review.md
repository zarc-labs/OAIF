# E08 — Release engineering: synchronized releases (design and honest state)

Status: **DRAFT / NON-NORMATIVE / NO RELEASE PERFORMED**.

This track prepares the manifest layer of a prospective synchronized release
across `zarc-labs/OAIF`, `zarc-labs/ZARC` and `zarc-labs/ZARC-Studio` (plan
§7.8). It performs no release, builds no artifact, signs nothing, publishes
nothing and approves nothing. Release approval remains an **owner act**, and any
release-approval statement must state that **physical qualification is
outstanding**.

Owner of the files described here: Programme E track E08
(`docs/track-reports/release-engineering-ownership.json`). Gate totals and the audit table are recorded
verbatim in `docs/track-reports/release-engineering-track-report.md`.

## 1. Plan target and what this track can honestly deliver

Plan §7.8 asks for synchronized, versioned artifacts for OAIF, ZARC and Studio:
source releases, SDK packages, supported native binaries, Studio installers,
documentation, dependency manifests, SBOMs, test results, compatibility
matrices, known limitations and immutable artifact identities.

Of those twelve artifact classes, **none can be produced by this track today**:

- the publication infrastructure (SBOM, provenance, signature, publication
  checklist, release manifest) is owned by Programme D track D09 and is not yet
  merged;
- no OAIF contract has an admitted normative approval, so no artifact has an
  approvable identity;
- the consumer increments in ZARC (B-track PRs #1347–#1356, fixes #1343/#1344)
  and ZARC-Studio (C-track PRs #632–#646) are open and unmerged, so no consumer
  has migrated;
- physical qualification, rights clearance, namespace/trademark clearance and
  release authorization are owner acts.

What **is** executable now, and is implemented and tested here, is the manifest
and compatibility-record layer: version identities, immutable artifact identity
references, dependency-manifest references, known-limitation records,
compatibility rules, migration state and rollback state — all derived from exact
committed Git objects, all deterministic, and all explicitly non-approving.

## 2. `governance/release_sync_manifest.py`

### 2.1 Record shape

Schema `oaif.release-sync-manifest/1`, status `MANIFEST_PREPARED_REVIEW_ONLY`,
scope `REVIEW_ONLY_MANIFEST_PREPARATION`. Top-level sections:

| Section | Content |
| --- | --- |
| `release_approval` | `NOT_AUTHORIZED`, authority `owner act`, `performed_by_track: false`, `physical_qualification: "OUTSTANDING"`, plus the required statement text. |
| `source_revisions` | per repository (`oaif`, `zarc`, `zarc-studio`): role, state `OBSERVED`/`SKIPPED`, exact commit and tree, root reference, where the root reference came from, and the identity basis. |
| `version_identities` | per repository: declared version, the file it was read from, its SHA-256, and an interpretation string. OAIF is `OBSERVED_TARGET_NOT_APPROVED` (1.0.0 SemVer 2.0.0 target from `governance/project-policy-decision.json`); a sibling declaration is a file observation only. |
| `synchronized_release_group` | the group name, the one-identity-per-artifact rule, and `NOT_FORMED` with the reason. |
| `artifact_classes` | the twelve §7.8 classes with producer, state (`OBSERVED_LOCAL_INPUT`, `PENDING_PREREQUISITE`, `NOT_BUILT`), prerequisite and limitation. |
| `immutable_identity_scheme` | SHA-256 of exact artifact bytes as the primary reference, Git blob identity as the secondary reference, `IMMUTABLE_ONCE_PUBLISHED`, the no-reuse replacement rule, and `signing: NOT_PERFORMED`. |
| `observed_identities` | immutable identities of the registered draft contract artifacts (13 registry entries → 29 artifact rows at base `8b700b6`) and of the experimental review candidate, each with SHA-256, Git blob, byte length and a `version_identity` of the form `<contract>@<git blob>`. |
| `dependency_manifests` | per repository: probed dependency-manifest paths with state, SHA-256, Git blob and byte length. OAIF: `tests/requirements.txt`. |
| `known_limitations`, `prerequisites` | the recorded limitation list (extended at runtime with every unobserved sibling reason) and the prerequisite list naming D09, D-contract approvals and the B/C consumer PR ranges. |
| `summary` | row counts only, with `normative_admitted: 0` and `releases_approved: 0`. |

### 2.2 Sibling resolution and SKIP semantics

Sibling checkouts are read-only. `ZARC_ROOT` and `STUDIO_ROOT` override the
defaults `../../ZARC` and `../../ZARC-Studio`, which are resolved against the
OAIF repository root (not the process working directory). A sibling that is
absent, or present but not a readable Git work tree, is recorded as `SKIPPED`
with an explicit reason naming the missing path and the environment variable
that would supply it; version and dependency sections then report `SKIPPED` with
the same reason, and the reason is appended to `known_limitations`. Nothing is
inferred about an unobserved sibling, and no sibling is ever written to.

### 2.3 Reading discipline

All reads go through `CommittedSource`, which lists the committed tree once and
fetches blobs in batches, verifying that each fetched blob's computed Git blob
identity matches the tree entry. Uncommitted worktree copies are never read, and
non-regular (non-`100644`) entries are reported as `expected regular committed
file`. This mirrors the discipline of `governance/validate_census.committed_bytes`
while keeping a build to a handful of Git processes.

### 2.4 CLI and determinism

```
python -m governance.release_sync_manifest build --commit <40-hex> [--output PATH]
python -m governance.release_sync_manifest verify --commit <40-hex> --manifest PATH
```

Output is canonical JSON: UTF-8, two-space indent, sorted keys, LF only, single
trailing newline, no wall-clock timestamp and no absolute local path. Two builds
of the same commit and sibling configuration are therefore byte-identical, and
`verify` re-derives the record and compares canonical bytes. Exit codes: `0`
success or `PASS`; `1` refusal (bad commit, unreadable manifest, integrity
`FAIL`). `verify` reports the specific differing sections and always restates
`physical_qualification: OUTSTANDING` and `source_authentication: NOT VERIFIED`.

`structural_refusals` additionally refuses any record that claims an admission,
a publication authorization, a performed release, an authorized release approval,
a missing physical-qualification statement, an unknown artifact class or an
invalid artifact state.

## 3. `governance/compatibility_matrix.py`

Schema `oaif.consumer-compatibility-matrix/1`, status
`REVIEW_ONLY_NO_APPROVED_COMPATIBILITY`. Consumers are exactly `zarc-runtime`
(`zarc-labs/ZARC`, reference runtime and current contract authority) and
`zarc-studio` (`zarc-labs/ZARC-Studio`, engineering platform).

Each consumer row records: the sibling observation (state, commit, tree, reason,
root reference and source), the OAIF draft contract identities offered as
**review candidates only** (`compatibility: REVIEW_CANDIDATE_ONLY`,
`normative_admission: false`), `compatibility_state: NOT_ESTABLISHED`, the
compatibility basis, migration state `PENDING_MERGED_CONSUMER_INCREMENT` with
the recorded consumer PR range and `consumer_acceptance: NOT_RECORDED`, rollback
state `NOT_DEFINED_PENDING_RELEASE`, and historical evidence rows from
`governance/consumer-adoption-review.json` and
`governance/consumer-review-increment.json` — including whether each recorded
consumer revision is present in the observed sibling repository
(`PRESENT_AS_COMMIT` / `ABSENT_IN_SIBLING` / `NOT_APPLICABLE_OAIF_SIDE`).

Eight compatibility rules are recorded, covering: registration plus an approved
semantic-and-compatibility review before any compatibility claim; draft status
never yielding approved compatibility; ZARC remaining the current contract
authority; one immutable identity per consumer artifact with no reuse; the
requirement for consumer-side conformance evidence; per-artifact rights,
namespace and trademark clearance; the mandatory physical-qualification
statement; and explicit, reviewed rollback with no automatic downgrade.

```
python -m governance.compatibility_matrix build --commit <40-hex> [--output PATH]
python -m governance.compatibility_matrix verify --commit <40-hex> --manifest PATH
python -m governance.compatibility_matrix check --commit <40-hex> \
    --consumer {zarc-runtime|zarc-studio} --contract <id>
```

Exit codes: `0` build or `PASS`; `1` refusal; `3` from `check`, meaning the
pairing was evaluated and is **not** compatible in review terms. There is no
exit code `0` path for `check`, because `0` would assert an approved
compatibility claim that no track may make.

## 4. Executable now versus PENDING

Executable now (implemented, tested, and run in this track):

- deterministic build → verify round-trip for both records, including tamper and
  boundary-refusal detection;
- exact-commit OAIF identity extraction (registry, candidate, dependency
  manifest, policy target version) from committed Git objects;
- read-only sibling observation with SKIP-with-reason when a sibling is absent
  or unreadable, exercised both against the real sibling checkouts and against
  throwaway fixtures;
- review-candidate compatibility recording, rule recording, migration and
  rollback state, and the non-approving `check` evaluation;
- the owner-gated boundary statements (`physical_qualification: OUTSTANDING`,
  `release_approval: NOT_AUTHORIZED`, `normative_admission: false`) enforced by
  structural refusal.

PENDING (named prerequisite, not performed):

| Item | Prerequisite |
| --- | --- |
| SBOM, provenance and signature artifacts | D09 `governance/sbom_generator.py`, `provenance_recorder.py`, `release_manifest.py`, `publication_checklist.py` merged |
| Admitted contract identities | merged D-contract approvals recorded in a reviewed admission transition |
| Consumer migration out of `PENDING_MERGED_CONSUMER_INCREMENT` | merged B increments (ZARC #1347–#1356, #1343/#1344) and merged C increments (Studio #632–#646) |
| Approved compatibility for any contract | approved semantic-and-compatibility review plus consumer-side conformance evidence |
| Source, SDK, native binary, installer, test-result and release-note artifacts | owner release authorization after the applicable gates; independent conformance and fresh-checkout verification |
| Any synchronized release group identity | all of the above; until then the group stays `NOT_FORMED` |
| Physical qualification | owner act; NOT RUN here (no emulator, hardware or physical clock measurement is available or claimed) |

## 5. Boundaries honoured

- No release is performed, packaged, signed, published, merged or approved by
  this track; the owner review gate stands.
- Prefix separation from Programme D track D09 is respected: this track creates
  and edits only `governance/release_sync_manifest.py`,
  `governance/compatibility_matrix.py`, `tests/test_e08_*.py`,
  `docs/release-engineering-review.md` and `docs/track-reports/E08-*`. No
  `publication-*`, `sbom-*`, `provenance-*` or `release-manifest-*` file is
  created or edited.
- No controlled or blob-pinned file is modified. The only pre-existing file
  touched is `governance/local-tree-disposition.json`, by append-only addition of
  entries for this track's own new files (no existing entry modified or removed).
- Sibling repositories are read-only: no branch, commit or PR is created there.
- The rejection gates are untouched and still refuse: `governance.release_readiness
  --require-production` and `governance.draft_admission --require-production`
  both still exit `2`.

## 6. Known limitations and honest gaps

- The manifest is a preparation record, not evidence of qualification; row
  counts are not results.
- Sibling observations are limited to the resolved HEAD revision and the probed
  version/dependency files; no sibling test suite, build or installer is run.
- Recorded consumer PR references are static evidence, not a live GitHub query.
- The host interpreter is CPython 3.14.10 while CI pins CPython 3.12
  hash-pinned dependencies. `python -m pip install --require-hashes --only-binary=:all:
  --no-deps -r tests/requirements.txt` **fails on this host** because the
  `rpds-py==2026.5.1` cp314 Windows wheel digest is not among the pinned digests.
  Both new modules are stdlib-only, so no dep-dependent check in this track is
  affected; the pinned-dependency verification itself remains a CI (3.12) act
  and is NOT RUN here.
- Independent conformance, fresh-checkout verification, emulator/browser/hardware
  checks and physical qualification are NOT RUN; the dependencies are named
  above.
- The known-limitation list is a partial list, not an exhaustive audit.

## 7. Integration items (cross-repo needs, for the integrator and owner)

1. D09 publication infrastructure must land before any SBOM, provenance,
   signature or publication-checklist row can move from `PENDING_PREREQUISITE`.
2. Merged D-contract approvals are required before any contract identity can be
   more than a review candidate.
3. Merged B and C consumer increments are required before migration state can
   leave `PENDING_MERGED_CONSUMER_INCREMENT` for either consumer.
4. The owner must record the release-authorization decision, including the
   statement that physical qualification is outstanding, and must record rights,
   namespace and trademark clearance per artifact.
5. If the synchronized release group is ever formed, the group identity must name
   one immutable SHA-256 per artifact per repository, and the `NOT_FORMED` state
   in `release_sync_manifest.py` must be replaced only by a reviewed change.
6. No file in this track may be edited by another track without a reviewed
   change; the disposition entries appended here are append-only and resolve at
   merge time by union.
