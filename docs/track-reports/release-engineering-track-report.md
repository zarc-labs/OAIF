# E08 track report — Release engineering: synchronized releases

Track: Programme E08 (plan §7.8) in `zarc-labs/OAIF`.
Branch: `prog-e/e08-release-engineering`, base `origin/main`
`8b700b63491f097409cd7e05661aab4b0918aabe` (includes merged PR #126).
Commits: `70c786a` (ownership declaration, committed first),
`7653e6c` (implementation, tests, design doc, disposition appends),
plus the report commit.

Status: **DRAFT / NON-NORMATIVE / NO RELEASE PERFORMED**. This track performs no
release, builds no artifact, signs nothing, publishes nothing and approves
nothing. Release approval remains an owner act and any release-approval statement
must state that **physical qualification is outstanding**.

## 1. Audit — plan §7.8 target → current state → implemented → remaining

| Plan §7.8 target | Current state at base `8b700b6` | Implemented by E08 | Remaining / PENDING prerequisite |
| --- | --- | --- | --- |
| Version identities across OAIF, ZARC and Studio | no cross-repository version record existed; each repository declares its own version | `release_sync_manifest.version_identities`: OAIF `1.0.0` SemVer 2.0.0 target read from `governance/project-policy-decision.json` (`OBSERVED_TARGET_NOT_APPROVED`); sibling declarations read from committed `pyproject.toml` / `package.json` with SHA-256, labelled file observation only | version approval and release authorization are owner acts |
| Immutable artifact identities | only per-file review pins (`interface-inventory.json`, `review-evidence-index.json`) | `immutable_identity_scheme` (SHA-256 primary, Git blob secondary, `IMMUTABLE_ONCE_PUBLISHED`, no-reuse rule, `signing: NOT_PERFORMED`) plus 29 observed registered-contract artifact identities and the review-candidate identities at the exact commit | real artifacts do not exist yet; signing is a D09/owner act |
| Source releases, SDK packages, native binaries, Studio installers | nothing built or qualified; `governance/production-qualification.md` records production as NOT QUALIFIED | recorded as artifact classes with state `NOT_BUILT` / `PENDING_PREREQUISITE`, producer and prerequisite | owner release authorization; approved platform inventory; independent conformance; merged C installer pipeline |
| Documentation | OAIF docs exist but are not a release documentation set | recorded as `OBSERVED_LOCAL_INPUT` with the limitation that observed identities are review inputs | published documentation set awaits an authorized release |
| Dependency manifests | `tests/requirements.txt` is hash-pinned for CI 3.12 | recorded with SHA-256, Git blob and byte length; sibling dependency manifests probed read-only | dependency review and redistribution rights per artifact |
| SBOMs | none | recorded as `PENDING_PREREQUISITE`, producer Programme D track D09 | D09 `governance/sbom_generator.py` merged; never fabricated here |
| Test results | CI runs exist historically | recorded as `NOT_BUILT` with the independent-audit prerequisite | independent full-tree audit and fresh-checkout verification |
| Compatibility matrices | `governance/consumer-adoption-review.json` and `consumer-review-increment.json` hold historical pins only | `compatibility_matrix.py`: two consumer rows, review-candidate contract identities, eight compatibility rules, migration state, rollback state, historical pin presence checks | approved semantic-and-compatibility review; merged B/C increments; consumer-side conformance evidence |
| Known limitations | scattered across policy records | consolidated `known_limitations` plus runtime extension with every unobserved-sibling reason | exhaustive audit remains open |
| Synchronized release group | no group identity existed | `synchronized_release_group` with the one-identity-per-artifact rule and state `NOT_FORMED` plus reason | all prerequisites above |
| Release approval statement | `project-policy-decision.json` and `production-qualification.md` record approval as conditional | every record states `release_approval: NOT_AUTHORIZED`, `performed_by_track: false`, `physical_qualification: OUTSTANDING` and the required statement; `structural_refusals` rejects any violation | owner release-authorization decision |

## 2. Verbatim gate totals

### 2.1 Baseline — pristine `origin/main` `8b700b6`, clean work tree

```
python -m unittest discover -s tests -p "test_*.py"
Ran 252 tests in 232.867s
FAILED (errors=1)
```

The single baseline error is `test_counter_sdk_review.CounterSDKReviewTests.
test_installed_native_consumers`: `FileNotFoundError: [WinError 2] The system
cannot find the file specified` — the test invokes `cc` and `c++`, and this host
has `gcc` but no `cc`/`c++` on PATH. Standalone re-run before attribution (load-
flake rule):

```
python -m unittest tests.test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers
Ran 1 test in 27.999s
FAILED (errors=1)
```

Same error, so it is a pre-existing host-environment failure, not a regression.

### 2.2 Post-change — implementation HEAD `7653e6c189427d2b05ac8f325703f2fda9567ee7`

```
python -m unittest discover -s tests -p "test_*.py"
Ran 277 tests in 378.874s
FAILED (errors=3)
```

277 = 252 baseline + 25 new E08 tests. The three errors:

1. `test_counter_sdk_review...test_installed_native_consumers` — the pre-existing
   `cc`/`c++` environment failure above.
2. `test_semantic_index.SemanticIndexTests.test_exact_artifact_and_relationship_campaign`
3. `test_semantic_integration.SemanticIntegrationTests.test_exact_checkout_cross_model_review`

Errors 2 and 3 are **not** regressions from this track's code. Both node
conformance scripts (`conformance/check-semantic-index.mjs`,
`conformance/check-semantic-integration.mjs`) begin with `git diff --quiet HEAD --`
and therefore require a clean work tree; at the time of that run the work tree
carried two uncommitted trailing-newline edits to `docs/release-engineering-review.md`
and `docs/track-reports/release-engineering-ownership.json`. Direct invocation reproduced it:

```
node conformance/check-semantic-index.mjs
Error: Command failed: git diff --quiet HEAD --   (exit 1)
node conformance/check-semantic-integration.mjs
Error: Command failed: git diff --quiet HEAD --   (exit 1)
```

Standalone re-run with those edits reverted (clean work tree), per the load-flake
and attribution rule:

```
python -m unittest tests.test_semantic_index.SemanticIndexTests.test_exact_artifact_and_relationship_campaign \
                   tests.test_semantic_integration.SemanticIntegrationTests.test_exact_checkout_cross_model_review
Ran 2 tests in 3.726s
OK
```

Both edits were committed with the report commit, so the final HEAD work tree is
clean. The clean-tree full-suite re-run at the final HEAD is:

```
67bf0ff8b0af90ca6a58a6c78e44666ea5cf3352
python -m unittest discover -s tests -p "test_*.py"
Ran 277 tests in 145.418s
FAILED (errors=1)
```

The single error is `test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
— the same pre-existing `cc`/`c++` host-environment failure as the baseline (§2.1).
Errors 2 and 3 from §2.2 disappeared once the work tree was clean, confirming the
dirty-tree attribution. No E08-attributable test failure remains.

Round-trip determinism and verification at the final HEAD (clean work tree):

```
python -m governance.release_sync_manifest build --commit 67bf0ff8... --output final-m1.json
python -m governance.release_sync_manifest build --commit 67bf0ff8... --output final-m2.json
(cmp: byte-identical) MANIFEST_DETERMINISTIC
python -m governance.release_sync_manifest verify --commit 67bf0ff8... --manifest final-m1.json
manifest verify PASS 335f7d67b3ac1b4efe21681b6e20180f59ea1d865028a7ea96c208c5764d31d4
python -m governance.compatibility_matrix build --commit 67bf0ff8... --output final-c1.json
python -m governance.compatibility_matrix build --commit 67bf0ff8... --output final-c2.json
(cmp: byte-identical) MATRIX_DETERMINISTIC
python -m governance.compatibility_matrix verify --commit 67bf0ff8... --manifest final-c1.json
matrix verify PASS 683cd20ccb604d67c215f77af3e008f9d77e3795abd6b1252dbe3c9c6b6f73ec
python -m governance.compatibility_matrix check --commit 67bf0ff8... --consumer zarc-studio \
    --contract draft.oaif.observation/1   -> exit 3 (never 0)
```

The digests differ from those recorded at `7653e6c` (§2.6) because the observed
commit identity is part of each record; build→build byte-identity is the
determinism claim.

Required gates re-run at the final HEAD `2116949d5d2f21acc9080459fc9c1df966cb98ef`
(clean work tree):

```
node conformance/check-observations.mjs        → JavaScript review vectors passed: 38   (exit 0)
node conformance/check-binary32.mjs            → Binary32 JavaScript vectors passed: 17 (exit 0)
node conformance/check-semantic-index.mjs      → status PASS                             (exit 0)
node conformance/check-semantic-integration.mjs → status PASS                            (exit 0)
python -m governance.release_readiness --require-production   → exit 2
python -m governance.draft_admission --require-production     → exit 2 (tracked 383)
python -m unittest tests.test_local_tree_disposition → Ran 3 tests in 0.096s / OK
```

The node conformance scripts are unchanged by this track; the semantic-index and
semantic-integration scripts pass with a clean work tree, confirming the §2.2
dirty-tree attribution.

### 2.3 New E08 tests (standalone)

```
python -m unittest tests.test_e08_release_sync_manifest tests.test_e08_compatibility_matrix
Ran 25 tests in 36.959s
OK
```

### 2.4 Node conformance checks (required, unchanged)

```
node conformance/check-observations.mjs
JavaScript review vectors passed: 38        (exit 0)
node conformance/check-binary32.mjs
Binary32 JavaScript vectors passed: 17      (exit 0)
```

### 2.5 Rejection gates must still refuse

```
python -m governance.release_readiness --require-production --commit 7653e6c189427d2b05ac8f325703f2fda9567ee7
exit 2   (schema oaif.review-release-readiness/1, status BLOCKED,
          normative_admission false, production_publication_authorized false)

python -m governance.draft_admission --require-production --commit 7653e6c189427d2b05ac8f325703f2fda9567ee7
exit 2   (schema oaif.draft-admission-matrix/1, status BLOCKED, scope REVIEW_ONLY,
          summary.tracked_paths 382, summary.draft_contracts 13)
```

`tracked_paths 382` equals the post-append disposition entry count, so ledger
coverage and the tracked tree agree at the implementation HEAD.

### 2.6 Manifest build → verify round-trip (deterministic)

At the implementation HEAD, with the real read-only sibling checkouts
(`C:/workspace/ZARC` at `8101c5bdc7be3fcffa1e932613a773f92b8531fa` and
`C:/workspace/ZARC-Studio` at `e09625bedcd358c5c55899047c224095fc9f0712`,
resolved from the documented defaults):

```
python -m governance.release_sync_manifest build --commit 7653e6c... --output m1.json   (exit 0)
python -m governance.release_sync_manifest build --commit 7653e6c... --output m2.json   (exit 0)
cmp m1.json m2.json                                          → identical
python -m governance.release_sync_manifest verify --commit 7653e6c... --manifest m1.json
  integrity PASS, manifest_sha256 = expected_sha256 =
  dab51f0eb197a1ef8ade459a8b8a68b2ad4d7a7c50177e2c4b48e839ee4d9c35,
  physical_qualification OUTSTANDING, source_authentication NOT VERIFIED

python -m governance.compatibility_matrix build --commit 7653e6c... --output c1.json    (exit 0)
python -m governance.compatibility_matrix build --commit 7653e6c... --output c2.json    (exit 0)
cmp c1.json c2.json                                          → identical
python -m governance.compatibility_matrix verify --commit 7653e6c... --manifest c1.json
  integrity PASS, matrix_sha256 = expected_sha256 =
  69460f100fc140db6cab1fd5f592c5818e08d13e64cd220db79762eaed5bd5ec,
  compatibility_approved false, physical_qualification OUTSTANDING

python -m governance.compatibility_matrix check --commit 7653e6c... \
    --consumer zarc-runtime --contract draft.oaif.observation/1
  exit 3, evaluation NOT_COMPATIBLE_REVIEW_ONLY, compatible false
```

Tamper and boundary refusals are covered by the new tests: a modified
`summary.releases_approved`, a dropped top-level section,
`release_performed: true`, `production_publication_authorized: true`,
`normative_admission: true`, `physical_qualification: "COMPLETE"`,
`release_approval.state: "APPROVED"`, an unknown artifact class, an invalid
artifact state, `compatibility_state: "APPROVED_COMPATIBLE"`, a truncated consumer
set and a wrong schema are all refused (verify `FAIL` / `structural_refusals`
non-empty / CLI exit 1 / `ValueError`).

### 2.7 SKIP-with-reason behaviour

With `ZARC_ROOT` / `STUDIO_ROOT` pointed at absent paths, both siblings are
recorded as `SKIPPED`, the reason names the missing path and the environment
variable, version and dependency sections report `SKIPPED` with the same reason,
`summary.repositories_skipped` is 2, and the reason is appended to
`known_limitations`. The same behaviour is exercised against throwaway sibling
fixtures (a committed `package.json` version and dependency manifest) to cover
the `OBSERVED` path deterministically without depending on any sibling checkout.

### 2.8 Dependency environment

```
python -m pip install --require-hashes --only-binary=:all: --no-deps -r tests/requirements.txt
ERROR: THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE.
  rpds-py==2026.5.1 (cp314 win_amd64 wheel) got cef8ac28..., expected one of the pinned cp312 digests
```

Host Python is 3.14.10 while `tests/requirements.txt` pins CPython 3.12 wheels,
so the hash-pinned install fails on this host. `attrs`, `jsonschema`,
`referencing`, `rpds-py` and `typing-extensions` are nevertheless importable in
the host environment, and both new modules are **stdlib-only**, so no
dep-dependent check in this track is affected. Verification against the pinned
3.12 dependency set remains a CI act and is **NOT RUN** here.

## 3. Honest NOT RUN gaps

- No release, package, installer, binary, SBOM, provenance record or signature is
  built, published or verified: NOT RUN (owner release authorization; D09
  publication infrastructure unmerged).
- Physical qualification, physical clock accuracy and hardware measurement:
  NOT RUN (no emulator, hardware or physical qualification rig available; owner
  act). Renode, QEMU and emulators are not installed and were not installed.
- Independent conformance, fresh-checkout verification and independent legal or
  rights review: NOT RUN (independent reviewers and per-artifact rights clearance).
- Consumer-side test suites in ZARC and ZARC-Studio: NOT RUN (siblings are
  read-only references; no branch, commit, PR or test run was performed there).
- Merged-increment compatibility: NOT RUN — B-track PRs #1347–#1356 and
  #1343/#1344, and C-track PRs #632–#646, are open and unmerged, so migration
  state stays `PENDING_MERGED_CONSUMER_INCREMENT`.
- Hash-pinned CPython 3.12 dependency verification: NOT RUN (see §2.8).
- `cc`/`c++` native consumer compilation: NOT RUN on this host (only `gcc`
  present) — this is the pre-existing baseline error, not an E08 result.
- Live GitHub queries for branch protection, PR state or release assets: NOT RUN
  (recorded PR references are static evidence).

## 4. Integration items (for the integrator and the owner)

1. **D09 dependency**: SBOM, provenance, signature and publication-checklist rows
   stay `PENDING_PREREQUISITE` until D09's `governance/sbom_generator.py`,
   `provenance_recorder.py`, `release_manifest.py` and `publication_checklist.py`
   merge. E08 created and edited no `publication-*`, `sbom-*`, `provenance-*` or
   `release-manifest-*` file.
2. **D-contract approvals**: no contract identity can exceed `REVIEW_CANDIDATE_ONLY`
   until merged D-contract approvals are recorded in a reviewed admission
   transition.
3. **B/C consumer increments**: migration state for both consumers stays
   `PENDING_MERGED_CONSUMER_INCREMENT` until the ZARC B-track and Studio C-track
   PRs merge; the recorded PR ranges in `compatibility_matrix.py` are static
   references and should be refreshed by the integrator when they land.
4. **Owner acts**: release authorization (stating physical qualification
   outstanding), version approval, per-artifact rights/namespace/trademark
   clearance, and the consumer cutover decision.
5. **Disposition ledger**: E08 appended seven entries, `entries[376]..entries[382]`
   (376 pre-existing entries at base), across three commits — `entries[376]`
   `docs/track-reports/release-engineering-ownership.json`; `entries[377]..entries[381]` the two
   governance modules, two test files and `docs/release-engineering-review.md`;
   `entries[382]` this report. Append-only; no existing entry was modified or
   removed. Merge-time conflicts resolve by union of entries.
6. **Concurrent D09 runs on this repo**: if D09 lands `governance/release_manifest.py`
   or a publication checklist that consumes a release-sync manifest, the two tools
   should be reconciled by a reviewed change; E08's manifest schema is
   `oaif.release-sync-manifest/1` and its verification schema is
   `oaif.release-sync-verification/1`.
7. **Host-environment failure to fix outside this track**: `tests/test_counter_sdk_review.py`
   requires `cc` and `c++` on PATH; only `gcc` is present, so that test errors on
   this host at baseline and after this track's changes.

## 5. Files added (all new; only pre-existing file touched is the ledger)

| File | Disposition entry | Role |
| --- | --- | --- |
| `docs/track-reports/release-engineering-ownership.json` | `entries[376]`, RETAIN | owned-file and boundary declaration, committed first |
| `governance/release_sync_manifest.py` | `entries[377]`, RETAIN | synchronized-release manifest build/verify |
| `governance/compatibility_matrix.py` | `entries[378]`, RETAIN | consumer compatibility matrix, migration and rollback state |
| `tests/test_release_engineering_release_sync_manifest.py` | `entries[379]`, RETAIN | manifest determinism, SKIP, tamper and boundary tests |
| `tests/test_release_engineering_compatibility_matrix.py` | `entries[380]`, RETAIN | matrix determinism, candidate, migration and non-approval tests |
| `docs/release-engineering-review.md` | `entries[381]`, RETAIN | design plus executable-now versus PENDING state |
| `docs/track-reports/release-engineering-track-report.md` | `entries[382]`, RETAIN | this report |

`governance/local-tree-disposition.json` is the only pre-existing file changed,
by append-only addition. `git diff --stat 8b700b6..HEAD` shows seven files and no
edit to any controlled, generated or blob-pinned path.

## 6. Boundary statement

No release is performed, packaged, signed, published, merged or approved by this
track. No normative admission, certification, marketplace participation, rights
clearance or consumer acceptance is claimed. The owner review gate stands, and any
release approval must state that physical qualification is outstanding.
