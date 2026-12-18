# Programme D — Track D09 report: governance, publication and adoption

Status: DRAFT NON-NORMATIVE track report. Nothing here is a normative
specification, a release authorization, a rights clearance, a license grant,
or an adoption decision. Formal approval and independent human review can only
be performed and recorded by authorized people; this track performed and
claimed none of those acts.

- Worktree: `C:\workspace\prog-d-wt\d09`, branch `prog-d/d09-governance-publication`
- Base: `origin/main` `8b700b63491f097409cd7e05661aab4b0918aabe` (PR #126 merged)
- Ownership record: `docs/track-reports/publication-infrastructure-ownership.json` (committed first, `9b2d4be`)
- Implementation commit: `002e34a` (modules, tests, review record, ledger appends)

## 1. Audit table (plan §6.9 target → current state → implemented → remaining)

| §6.9 target | Current state at base | Implemented by D09 | Remaining (owner-gated / other tracks) |
|---|---|---|---|
| Source ownership | Disposition ledger covers 376 paths; no track-level ownership record | `docs/track-reports/publication-infrastructure-ownership.json`; 11 append-only ledger entries (entries[376]..entries[386]) | Owner review of the PR; integrator union-merge of ledger ranges |
| Interface rights review | `rights_clearance: NOT_RECORDED` across inventory/census/readiness records | None claimed; all D09 outputs keep `rights_clearance: NOT_RECORDED` and reference controlled records read-only by digest | Rights holders must actually perform and record rights review; D09 can never do this |
| Licensing consistency | Licensing policy JSONs CONTROLLED; no consistency tooling | `publication_checklist.py` pins `licensing-policy-amendment.json` and `project-policy-decision.json` by SHA-256 read-only; SBOM is NOASSERTION throughout | Actual license-consistency adjudication remains an owner/legal act |
| Versioning policies | No versioning proposal exists | Non-normative versioning proposal in `docs/publication-infrastructure-review.md` (exact-commit identity for review artifacts) | Version approval is an owner act; proposal stays draft |
| Release manifests | `build_review_bundle.py` produces a review-bundle index only | `governance/release_manifest.py`: deterministic whole-tree manifest for an exact commit; build→verify round-trip; tamper/wrong-revision rejection | Signed production manifests remain deferred; `release-sync-*` belongs to E08 |
| Reproducible archives | Review zip is deterministic (1980 timestamps, stored) but manifest-level reproducibility untested | Deterministic manifest/SBOM/provenance bytes (canonical JSON, commit-derived timestamps only); round-trip tests | Signed, qualified release archives remain owner-gated; emulator/hardware qualification NOT RUN |
| SBOMs | Review-only SBOM inside `build_review_bundle.py --review-metadata` | `governance/sbom_generator.py`: standalone deterministic SPDX-2.3-style review SBOM for any exact commit, NOASSERTION licensing, verify subcommand | Third-party/dependency-complete SBOM and package qualification not in scope |
| Provenance | Unsigned review provenance embedded in review bundle metadata | `governance/provenance_recorder.py`: standalone deterministic unsigned provenance (subject digests, committed-tree match, builder identity), verify subcommand | Signing and source authentication remain owner-gated; signature NONE |
| Documentation/spec publication infrastructure | No publication checklist exists | `governance/publication_checklist.py`: draft checklist validator; owner-gated items always NOT_RECORDED; `--require-publication` exits 2 | Formal publication acts remain owner-gated; adoption stays software-scope |

## 2. Gates (verbatim totals)

### 2.1 Baseline full unittest suite (pristine `8b700b6`, separate worktree, before any D09 commit)

```
Ran 252 tests in 221.603s
FAILED (errors=1)
```

The single error is pre-existing and host-environmental, outside all D09 files:
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
raises `FileNotFoundError: [WinError 2]` because the test invokes `cc`/`c++`,
which are not on PATH on this host (only `gcc` exists). Standalone re-run in
the D09 worktree (load-flake attribution rule):

```
Ran 2 tests in 17.486s
FAILED (errors=1)
```

Same error standalone → pre-existing host gap, not a load flake, not a D09
regression. Note: an earlier baseline attempt in the D09 worktree straddled
the first ownership commit and recorded `Ran 252 tests in 183.380s /
FAILED (failures=1, errors=1)`; the extra failure was
`unclassified tracked path: docs/track-reports/publication-infrastructure-ownership.json`, resolved by the
ledger appends in `002e34a`. The pristine-worktree run above is the recorded
baseline.

### 2.2 D09 additions, standalone

```
Ran 25 tests in 42.113s
OK
```

(25 tests across `tests/test_publication_infrastructure_release_manifest.py`,
`tests/test_publication_infrastructure_sbom_generator.py`, `tests/test_publication_infrastructure_provenance_recorder.py`,
`tests/test_publication_infrastructure_publication_checklist.py`.)

### 2.3 Node conformance gates

```
JavaScript review vectors passed: 38
```
exit 0 — `node conformance/check-observations.mjs`

```
Binary32 JavaScript vectors passed: 17
```
exit 0 — `node conformance/check-binary32.mjs`

### 2.4 Rejection gates (must still exit 2)

- `python -m governance.release_readiness --require-production --commit 002e34a…`
  → exit 2 (report status BLOCKED). VERIFIED.
- `python -m governance.draft_admission --require-production --commit 002e34a…`
  → exit 1 "disposition coverage mismatch" at that intermediate commit only,
  because the ledger already classifies `docs/track-reports/publication-infrastructure-track-report.md`
  before that file is committed (stale disposition). This is an intermediate
  branch state, not a weakened gate; resolved by committing the report.
- FINAL STATE at `a54823c07c9dc070a6387493d1c5eb6b0de6fccb`:
  - `python -m governance.draft_admission --require-production --commit a54823c…`
    → exit 2 (status BLOCKED, tracked_paths 387). VERIFIED.
  - `python -m governance.release_readiness --require-production --commit a54823c…`
    → exit 2 (status BLOCKED). VERIFIED.

### 2.5 Area gate: manifest build → verify round-trip deterministic

At `9b2d4be`: two independent `governance.release_manifest build` runs
produced byte-identical 89,521-byte manifests (`cmp` clean);
`verify` passed (377 files, digest
`c3e1444e877c77121e072cacae5f1e340957fc9462109a10384cf13a0a837ad2`).

FINAL STATE at `a54823c…` (all round-trips deterministic, `cmp` clean):
- Release manifest: two builds byte-identical (91,835 bytes); verify passed —
  387 files, digest
  `7de5c4870ad7b6b48b12cae66f05b89b27ff78ffa662c300979ca0db88e101b2`.
- Review SBOM: two builds byte-identical (286,606 bytes); verify passed —
  387 files at `a54823c…`.
- Provenance: two records byte-identical (1,376 bytes); verify passed —
  subject sha256
  `3d392395137c9f9b9b501f0eb99f84a74f21e3f2869017f38fe258669c24fcb9`.
- Rejections (unit-tested): tampered manifest, tampered SBOM, wrong subject,
  wrong revision, and invalid commit are all refused.

### 2.6 Post-change full unittest suite (definitive run at `a54823c`)

```
Ran 277 tests in 349.570s
FAILED (errors=1)
```

The single error is the same pre-existing host-environment failure present in
the pristine baseline (§2.1):
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
(`cc`/`c++` not on PATH). 277 = 252 baseline tests + 25 new D09 tests; all 25
D09 tests pass. No D09 regression.

An earlier intermediate-state run at `002e34a` (before the report commit)
recorded verbatim:

```
Ran 277 tests in 413.691s
FAILED (errors=1)
```

with the same single pre-existing error. The documentation-only commit that
appends these totals to this report changes no code, test, or ledger content,
so the gate results above apply to the final tree.

## 3. Honest NOT RUN gaps

- Formal approval, rights clearance, license grants, trademark clearance,
  release authorization, adoption decisions: NOT PERFORMED — owner-gated acts;
  no authorized people recorded them for D09.
- Independent human review: NOT RUN — can only be performed by authorized
  people; D09 adds infrastructure, never performs the act.
- Signed provenance / source authentication: NOT RUN — recorder output is
  explicitly UNSIGNED, signature NONE, source_authentication NOT VERIFIED.
- Production qualification, production package builds, cutover: NOT RUN —
  `release_readiness`/`draft_admission` still exit 2 (BLOCKED).
- Renode/QEMU/emulators, hardware, physical clock accuracy, physical
  qualification: NOT RUN — not installed / out of scope; never installed.
- Browser checks: NOT RUN — no browser harness in scope.
- `test_counter_sdk_review.test_installed_native_consumers`: fails on this
  host (missing `cc`/`c++` executables; only `gcc` present) both at baseline
  and post-change — pre-existing environment gap, named above, not fixed by
  D09 (test file is outside D09 ownership).
- Third-party dependency-complete SBOM and marketplace/adoption tooling:
  out of scope; adoption stays software-scope.
- `tests/requirements.txt` hash-pinned deps: host Python is 3.14.10; the
  suite was run with stdlib discovery as COMMON.md directs; dep-dependent
  checks that require attrs/jsonschema were not separately exercised by D09
  tooling (D09 modules use stdlib only).

## 4. Integration items

1. Disposition ledger: D09 appended exactly 11 entries at
   `entries[376]..entries[386]` (append-only; no existing entry modified or
   removed). Merge-time conflicts resolve by union of entries.
2. No blob-pinned or CONTROLLED file was edited; all pre-existing governance
   modules are read-only references.
3. E08 boundary respected: no `release-sync-*` or `compatibility-*` files or
   prefixes created; `release_sync_manifest.py` / `compatibility_matrix.py`
   untouched. If E08 lands first, D09's ledger range shifts by E08's appended
   count — union merge handles it.
4. Owner review gate stands: this PR is never merged by the track.
5. Optional follow-up (not requested here): wire `governance.release_manifest`
   / `sbom_generator` into CI as review-only artifacts; keep `--require-*`
   rejection semantics unchanged.

## 5. Boundary statement

Everything added stays draft/review-proposal. No normative admission,
approval, certification, release authorization, rights clearance, license
grant, or adoption is claimed anywhere in this track.