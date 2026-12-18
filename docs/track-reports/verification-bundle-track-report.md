# Programme D — Track D08 report (Conformance and interoperability)

Status: REVIEW_ONLY. Draft/review-proposal work only; no normative
admission, approval, certification or release authorization is claimed.

Branch: `prog-d/d08-conformance-interop` from `origin/main` `8b700b6`
(PR #126 merged). Host: Python 3.14.10, Node v26.13.0, gcc 16.2.0
(MinGW UCRT), c++ 16.2.0; `cc` NOT on PATH; cmake/ninja present;
Renode/QEMU/emulators NOT installed (never installed by this track).

## Commits

1. `633bf71` — ownership manifest committed FIRST (`docs/track-reports/verification-bundle-ownership.json`).
2. `fb4e869` — conformance modules, golden vectors, disposition review,
   tests, append-only disposition ledger entries (16 paths).
3. `4ea6a45` — cross-language aggregator records missing toolchain/dependency
   as NOT_RUN (never PASS/FAIL) + declaration-consistency test.
4. (this report + its disposition ledger entry — final commit)

## Plan §6.8 audit table

| Target | State at base 8b700b6 | Implemented by D08 | Remaining |
| --- | --- | --- | --- |
| Requirement-level test cases | 90/90 index rows `NOT_VERIFIED`; 7 rows lack `related_tests` | `docs/verification-bundle-disposition-review.md` + `conformance/verification_disposition.py`: deliberate disposition for EVERY one of the 90 ids (58 executable-test, 7 analysis, 18 review, 7 external-gate), computed programmatically from read-only inputs; drift-locked by `tests/test_verification_bundle_disposition_review.py` | Executable case linkage for the 7 `RESEARCH_LEAD_ONLY` requirements (C051–C054, C069–C071) — integration item; index update — integration item |
| Shared golden vectors | 18 pinned draft vectors; no shared golden set for new checks | 4 `test-vectors/d08-golden-*.json` files (59 vectors) referencing (never duplicating) the pinned shared vectors; `conformance/verification_golden_runner.py` executes them standalone | Registry wiring of the runner — integration item |
| Positive/negative/boundary tests | Boundary coverage exists per pinned profile but not as a shared golden set | Every d08 golden file declares positive+negative+boundary vectors (enforced by `tests/test_verification_bundle_golden_vectors.py`); version-compatibility probes add revision boundaries | Coverage beyond observation/numeric/binary32/envelope domains |
| Cross-language execution | Dual Python/JS implementations + C11 native checker exist (pinned) | `conformance/verification_crosslang_aggregate.py` aggregates Python/JavaScript/C11 execution over the shared vectors with honest NOT_RUN reporting | C11 NOT RUN on this host (`cc` alias missing); registry check wiring — integration items |
| Version compatibility tests | `draft-stateful-v1.json` compatibility section only | `conformance/verification_version_compat.py`: observation major/minor matrix, envelope exact-revision pinning probes, negotiation probes, fixture revision inventory (31 probes, explicit declared matrix) | Owner decision on future revision policy |
| Offline conformance bundles | `governance/build_review_bundle.py` covers the synthetic candidate only | `conformance/verification_bundle.py`: deterministic builder + outside-checkout verifier for the conformance asset set; two independent builds byte-identical | CI/registry wiring; signed provenance out of scope (review-only) |
| Independent implementation guidance | C029 indexed `EXTERNAL_OR_APPROVAL_GATE` | Disposition document keeps C029 owner-gated and cites the d08 offline bundle as the review artifact an independent implementer can verify | Owner-led independent review — external gate, NOT RUN by this track |

## Gate totals (verbatim)

### 1. Baseline full unittest suite

Pristine detached worktree at `8b700b6` (before any D08 commit):

```
Ran 252 tests in 237.912s
FAILED (errors=1)
EXIT=1
```

The single error is PRE-EXISTING and outside D08 ownership:
`test_counter_sdk_review.CounterSDKReviewTests.test_installed_native_consumers`
(compiler subprocess `FileNotFoundError`/link failure in the counter SDK
review). Standalone re-run per the load-flake rule:

```
Ran 2 tests in 31.157s
FAILED (errors=1)
EXIT=1
```

It reproduces standalone, so it is a real pre-existing environment failure,
not a load flake and not a D08 regression. Named here per COMMON.md.

Transparency note: an earlier baseline attempt ran after the mandatory
ownership commit and showed `Ran 252 tests in 209.545s / FAILED
(failures=1, errors=2)`; the extra failure/error were the disposition-
ledger and draft-admission coverage checks reacting to the ownership file
not yet being classified. Both were resolved by the append-only ledger
entries in `fb4e869` and do not reflect base-branch health.

### 2. Post-change full unittest suite (HEAD `4ea6a45`, clean worktree)

```
Ran 291 tests in 337.781s
FAILED (errors=1)
EXIT=1
```

The only error is the same pre-existing
`test_counter_sdk_review.test_installed_native_consumers`. All 39 new D08
tests (291 − 252) pass: golden vectors 6, cross-language aggregator 10,
bundle 8, version-compatibility 6, disposition review 9.

### 3. Node gates

```
$ node conformance/check-observations.mjs
JavaScript review vectors passed: 38
$ node conformance/check-binary32.mjs
Binary32 JavaScript vectors passed: 17
```

### 4. D08 area gates

Golden-vector runner (all vectors):

```
test-vectors/d08-golden-binary32-v1.json: 14/14 golden vectors passed (d08.golden.binary32/1)
test-vectors/d08-golden-envelope-v1.json: 15/15 golden vectors passed (d08.golden.envelope/1)
test-vectors/d08-golden-numeric-v1.json: 15/15 golden vectors passed (d08.golden.numeric/1)
test-vectors/d08-golden-observation-v1.json: 15/15 golden vectors passed (d08.golden.observation/1)
D08 golden vectors passed: 59 of 59
```

Two independent offline bundle builds at commit `4ea6a45` (byte-comparable):

```
build one sha256: 51de38184ca2d81419942328c3423fc9396bdfebcffb6f09892ac64b63696fdb
build two sha256: 51de38184ca2d81419942328c3423fc9396bdfebcffb6f09892ac64b63696fdb
BYTE-IDENTICAL
verify: members 78, mismatched [], status_summary PASS (source_commit 4ea6a45314f4d9c06f5d40fa77fc185034612b84)
```

(An earlier pair at `fb4e869` was likewise byte-identical:
`cd352c7590ff818cf7ffb38e0d9023c52e894888cd6c2af61e8e9238b7bf407e`.)

Version-compatibility harness:

```
D08 version-compatibility probes: 31/31 match the declared support matrix (PASS)
```

Cross-language execution aggregator (full run):

```
d08-golden: PASS
js-binary32: PASS
js-envelope: PASS
js-observation: PASS
js-stateful: PASS
native-numeric: NOT_RUN (toolchain unavailable: cc not on PATH)
py-binary32: PASS
py-envelope: PASS
py-numeric: PASS
py-observation: NOT_RUN (missing dependency in clean review environment: jsonschema)
D08 cross-language aggregation: INCOMPLETE
EXIT=2
```

`python -m conformance.run_review` unchanged (baseline at `633bf71` vs
post-change at `4ea6a45`, both clean worktrees, identical shape):

```
status: FAIL | dirty: False | EXIT=1
results: js-binary32 PASS, js-envelope PASS, js-observation PASS,
         js-stateful PASS, native-numeric FAIL, py-binary32 PASS,
         py-envelope PASS, py-envelope-json PASS, py-generated-envelope FAIL,
         py-governed-service PASS, py-measurement-diagnostic PASS,
         py-negotiated-admission PASS, py-numeric PASS, py-observation FAIL,
         py-stateful PASS
tools: node PASS (v26.13.0), cc NOT_COMPLETED (WinError 2 file not found),
       c++ PASS (16.2.0)
```

Attribution (honest): run_review does NOT pass on this host even unchanged,
because (a) the `cc` alias is not on PATH (native-numeric + cc tool row) and
(b) `py-observation` / `py-generated-envelope` import `jsonschema`, which is
only in the user site-packages while run_review executes with
`PYTHONNOUSERSITE=1`. Both checks pass standalone with the user site
enabled (`Ran 1 test ... OK` / `Ran 2 tests ... OK`). D08 changes do not
touch run_review, the registry, or any pinned file; behavior is identical
before and after.

### 5. Governance gates (must still exit 2)

```
$ python -m governance.release_readiness --require-production
EXIT=2
$ python -m governance.draft_admission --require-production
EXIT=2
```

Both also exit 2 with `--commit <HEAD>` (blocked status preserved). No
validator, approval gate or rejection behavior was weakened.

## Honest NOT RUN gaps

- C11 native numeric/binary32 execution: NOT RUN — `cc` not on PATH (gcc
  16.2.0 and c++ 16.2.0 are present; `conformance/check_numeric_native.py`
  hardcodes `cc`). Aggregator and run_review report it honestly.
- `py-observation` (and registry check `py-generated-envelope`) under the
  clean review environment: NOT RUN — `jsonschema` unavailable under
  `PYTHONNOUSERSITE=1`; `python -m pip install --require-hashes
  --only-binary=:all: --no-deps -r tests/requirements.txt` FAILS on host
  Python 3.14 (wheel hash mismatch). CI targets CPython 3.12 with the same
  lock; verifying the pinned install on 3.12 is an integration item.
- Renode/QEMU/emulators: NOT installed, never installed by this track —
  all emulator-based checks NOT RUN.
- Browser/hardware checks: NOT RUN (no browser/hardware targets in this
  track).
- Physical clock accuracy, physical qualification, formal release:
  deferred/NOT RUN.
- Independent implementation review (OAIF-REQ-C029): external owner gate,
  NOT RUN by this track.

## Integration items (files forbidden/pinned to D08)

1. Registry wiring: register the D08 checks (golden runner, cross-language
   aggregator, version-compatibility harness, bundle verify) in
   `governance/draft_registry.py`, `registry/draft-interfaces.json` and
   `conformance/run_review.py` — all pinned/forbidden; the D08 runners work
   standalone today.
2. Evidence index: update the 90 `NOT_VERIFIED` rows in
   `requirements/draft-increment-01/review-evidence-index.json` according to
   `docs/verification-bundle-disposition-review.md` (index is forbidden; the
   disposition document is the review proposal for that update).
3. Dependency lock: hash-pinned `tests/requirements.txt` wheels fail to
   install on host Python 3.14; confirm `jsonschema`/`attrs` availability
   on CI CPython 3.12 so `py-observation`/`py-generated-envelope` can run
   under `PYTHONNOUSERSITE=1`.
4. Toolchain: provide a `cc` alias (or adjust `check_numeric_native.py`,
   pinned) so the C11 checks execute in review runs.
5. Pre-existing base failure:
   `test_counter_sdk_review.test_installed_native_consumers` errors at
   `8b700b6` standalone — outside D08 ownership; needs its own track.
6. Disposition ledger merge: D08 appended entries occupy the tail of
   `entries` in `governance/local-tree-disposition.json` (16 entries at
   `fb4e869` + this report's entry at the final commit; base array length
   376). Resolve merge conflicts by union of entries; no existing entry was
   modified or removed (diff vs base: 0 deletions).

## Ownership compliance

- New files only inside the declared ownership globs, plus the mandatory
  append-only disposition ledger. `git diff --name-only 8b700b6` lists 17+1
  paths, none of which carries a `git_blob` pin in the evidence index
  (programmatically checked: pinned overlap = []).
- `candidates.json`, `review-evidence-index.json`, registry files, schemas,
  candidates, generated bindings and all workflows untouched.
- Never merged; owner review gate stands.