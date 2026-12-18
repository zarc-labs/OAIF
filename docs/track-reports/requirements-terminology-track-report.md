# Programme D — Track D01 report (Requirements and specification)

Date: 2026-12-16
Branch: `prog-d/d01-requirements-spec` (base `origin/main` 8b700b63491f097409cd7e05661aab4b0918aabe, includes merged PR #126)
Status: DRAFT, NON-NORMATIVE. No approval, admission, certification, or release authorization is claimed anywhere in this track.

## 1. Mission (plan §6.1) vs current state

Plan §6.1 target: reconcile all 90 existing candidate requirements, complete
the applicable requirements baseline, define consistent normative terminology,
establish profile boundaries, and produce a complete versioned specification,
separating the 55 targeted 1.0.0 requirements from future-profile and external
migration obligations.

| Plan §6.x target | Current state at base 8b700b6 | Implemented by D01 | Remaining (owner/integrator) |
|---|---|---|---|
| Reconcile all 90 candidate requirements | 90 candidates in `candidates.json`, all CANDIDATE / NOT_VERIFIED / PROVISIONAL; index rows pinned REVIEW_ONLY | `candidate-reconciliation-2026-12-16.json/.md`: every candidate classified exactly once (8 boundary classes), cross-referenced to index dispositions and decision-link counts | Owner admission of any reconciliation outcome; dependency analysis (65 NOT_YET_ANALYZED, 25 PROVISIONAL_PARTIAL) remains open |
| Complete applicable requirements baseline | Baseline exists only as draft candidates; no verified baseline | Honest baseline snapshot: 90/90 NOT_VERIFIED confirmed programmatically; 64 rows without explicit case links confirmed in review-trace-reconciliation-029.json; the separate evidence index has 7 rows without related_tests | Verification execution per requirement method remains NOT RUN |
| Consistent normative terminology | Register uses 'shall' exclusively (91 occurrences, all 90 records); no glossary existed | `normative-terminology-review-2026-12-16.json/.md`: 17-term draft glossary with recomputed occurrence sets; modal vocabulary consistency findings | Term admission is owner-gated |
| Profile boundaries | 23 draft families cover 24 of 35 candidate domains; C026 target tension unrecorded | `profile-boundary-map-2026-12-16.json/.md`: family alignment for all 90 candidates, coverage gaps (11 domains without families), C026 tension documented | Family promotion/registration remains owner decision |
| Complete versioned specification | `OAIF-SRS-draft.md` GENERATED, DRAFT_NOT_APPROVED; a track cannot approve a spec | Review layer a versioned spec draft would rest on (reconciliation + terminology + boundary map), all DRAFT_NON_NORMATIVE_REVIEW | Regeneration of `OAIF-SRS-draft.md` via the controlled generator is an integration item |
| Separate 55 targeted 1.0.0 from future/migration | Targets: 1.0.0 = 55, future = 21, pre-freeze = 13, after admission = 1 | `targeted_1_0_0` (55 ids, class breakdown), `future_profile_obligations` (21), `pre_freeze_process_obligations` (13), `external_migration_and_mapping_obligations` (7: C035 + six mapping records) | None — separation is complete and validator-enforced |

## 2. Commits

1. `d88f887` — Programme D (D01): declare track ownership (ownership JSON + its disposition append).
2. `004e6cc` — Programme D (D01): add candidate reconciliation, terminology, and profile boundary review layer (8 new files + 8 disposition appends).
3. (this report commit) — Programme D (D01): track report + disposition append.

## 3. Verbatim gate totals

### Baseline (pristine origin/main state, before any D01 commit)

`python -m unittest discover -s tests -p "test_*.py"`:

```
Ran 252 tests in 203.027s
FAILED (errors=1)
```

The single error is `test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`:
`FileNotFoundError: [WinError 2]` when spawning the `cc` compiler (the test hardcodes `cc`/`c++`,
which do not exist on this Windows MinGW host; gcc 16.2.0 is present). Per the load-flake rule it
was re-run standalone:

```
Ran 2 tests in 14.483s
FAILED (errors=1)
```

Identical failure standalone → pre-existing environment gap at base, not a regression and not
caused by D01. D01 touched none of the files involved. The baseline is therefore NOT fully green;
this is recorded honestly.

### Post-change (after D01 commits)

`python -m unittest discover -s tests -p "test_*.py"`:

```
Ran 265 tests in 214.784s
FAILED (errors=1)
```

265 = baseline 252 + 13 new D01 validator tests. All 13 D01 tests passed in-suite. The single
error is the same pre-existing `test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
`cc`/`c++` environment failure already documented at baseline (combined-run and standalone totals
above); no new failures were introduced by D01.

`node conformance/check-observations.mjs`:

```
JavaScript review vectors passed: 38
(exit 0)
```

`node conformance/check-binary32.mjs`:

```
Binary32 JavaScript vectors passed: 17
(exit 0)
```

`python -m governance.release_readiness --commit <HEAD> --require-production`: exit 2 (BLOCKED; required — production readiness must keep failing).
`python -m governance.draft_admission --commit <HEAD> --require-production`: exit 2 (BLOCKED, `normative_admitted: 0`, `tracked_paths: 385`).

### Area gate (D01 consistency validator)

`python -m unittest tests.test_d01_candidate_reconciliation -v`:

```
Ran 13 tests in 0.332s
OK
```

The validator cross-references every candidate id in `candidates.json` exactly once across the
reconciliation and boundary-map files, recomputes all summary/terminology/family counts from the
controlled sources, and asserts draft/non-normative status and LF endings. Sources are parsed
read-only; the test never writes.

## 4. Honest NOT RUN gaps

- Requirement verification execution: all 90 candidates remain NOT_VERIFIED; no verification method was executed by this track.
- `test_counter_sdk_review.test_installed_native_consumers`: fails at base due to missing `cc`/`c++` executables on this host (environment gap; combined-run and standalone totals above).
- Emulator/browser/hardware checks (Renode, QEMU, browsers, physical devices): NOT RUN — not installed; never installed per COMMON.
- Physical clock accuracy, physical qualification, formal release: deferred / NOT RUN.
- Regeneration of `OAIF-SRS-draft.md`: NOT performed (GENERATED file; owner integration item only).
- Dependency analysis completion for the 65 NOT_YET_ANALYZED / 25 PROVISIONAL_PARTIAL records: NOT RUN (open work).

## 5. Integration items (owner/integrator)

1. `OAIF-SRS-draft.md` is GENERATED by `render_candidate_srs.py`; if the owner admits this review layer, regeneration must go through that generator — never a direct edit.
2. Resolve the C026 boundary tension (record target 1.0.0 vs future-target `candidate.resources` family) in the profile-design review track.
3. Disposition ledger: D01 appended 10 entries in total (1 ownership entry in commit 1, 8 implementation entries in commit 2, 1 report entry in commit 3); the full path list is in `docs/track-reports/requirements-terminology-ownership.json` under `disposition_appends.appended_paths`; merge-time resolution is a union of entries; no existing entry was modified.
4. The pre-existing `cc`/`c++` environment failure in `test_counter_sdk_review.py` is outside D01 ownership; a host-side toolchain alias or a test-side compiler lookup change would be needed (owner decision; not made here).
5. Any candidate status/evidence/priority change requires owner admission; this track changed none.

## 6. Ownership and disposition compliance

- New files only, inside declared ownership (`docs/track-reports/requirements-terminology-ownership.json`, committed first).
- All controlled/blob-pinned files untouched (verified: `git diff --name-only origin/main..HEAD` shows only the D01 new files plus the append-only ledger; 10 new files total including this report, and `governance/local-tree-disposition.json`).
- Disposition ledger appends: 10 entries, append-only, schema fields path/disposition/purpose/consumers/relevance/steward.
- All JSON/MD files written with LF endings and `newline=''` discipline.