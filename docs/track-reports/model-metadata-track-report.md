# Programme D — Track D07 report: IDL, SDK and language bindings

Draft, review-only track report. No normative admission, approval,
certification or release authorization is claimed. Owner review gate stands;
this track was never merged by its agent.

- Branch: `prog-d/d07-idl-sdk-bindings`, base `origin/main` `8b700b6`
  (full: `8b700b63491f097409cd7e05661aab4b0918aabe`).
- Ownership declaration: `docs/track-reports/model-metadata-ownership.json` (committed first).
- Rust bindings: NOT allocated to D07 — recorded as out of scope, not implemented.

## Audit table (plan §6.7 target → current state → implemented → remaining)

| §6.7 target | State at base 8b700b6 | Implemented by D07 | Remaining / integration |
| --- | --- | --- | --- |
| Machine-readable interface definitions | 7 JSON IDLs under `idl/`; only the envelope IDL consumed by a generator | Unchanged inputs; `generators/model_metadata.py` consumes all six non-envelope IDLs with strict review-format rejection | IDL evolution belongs to other tracks |
| Common IDL model (selected scope) | Envelope-only wired model (`generators/envelope.py`) | Deterministic normalized metadata model for portable-types v1/v2, common-outcomes, dependency, floating-point, physical-quantity (`model-metadata/1`) | Unified cross-model IDL schema is a later increment |
| Metadata generation | `generators/envelope.py` + `generators/counter_review.mjs` only | New deterministic generator emitting JSON/Python/JS/C artifacts under new paths (`bindings/model-metadata/generated/**`, `bindings/c/**`); `--check` mode; byte-stable across invocations | Wiring into `bindings/generated/**` or `sdk/review-counter/metadata.*` is CONTROLLED — integration item |
| Schema generation | `schemas/draft-observation-envelope-v1.json` (+ observation profile) | NOT done: `schemas/**` is CONTROLLED and forbidden to D07 | Registering generated JSON Schemas for non-envelope IDLs is an integration item for the owner/integrator |
| C/C++/Python/JavaScript bindings (selected scope) | Hand-written `bindings/c/review_numeric.c`; generated envelope metadata (forbidden path) | New C11 generated library `bindings/c/model_metadata.c` + header `bindings/c/include/oaif/model_metadata/model_metadata.h` (C11 and source-level C++11 consumable via extern "C"); `bindings/python/oaif_model_metadata.py`; `bindings/js/model_metadata.mjs` | Broader generated codecs remain out of selected scope; Rust NOT allocated |
| SDK packaging | `sdk/review-counter/` isolated review SDK only | Root CMake target `oaif_model_metadata` (component `model_metadata`), installed header dir `oaif/model_metadata/`, updated `cmake/OAIFReviewConfig.cmake.in`; `sdk/packaging-model-metadata.md` | Packaging policy, binary qualification remain owner-gated/NOT RUN |
| Consumer examples | `sdk/review-counter/consumer.c`, `examples/native/` | `sdk/consumer-examples/`: Python, Node ESM and C11 examples asserting semantic CONTENT agreement (25/27/35 checks respectively) | More interface families as IDLs evolve |
| Independent consumption | CI-style outside-checkout verification exists for the counter SDK | `tests/test_model_metadata_independent_consumption.py` runs all three examples plus generator `--check` from a full copy of the tree outside the checkout | Emulator/hardware independent consumption NOT RUN |
| Semantic-consistency testing (track deliverable) | None for non-envelope IDLs | `tests/test_model_metadata_generator.py`, `tests/test_model_metadata_bindings_semantics.py`, `tests/native/model_metadata.c`, `tests/test_model_metadata_cmake_build.py` (15 tests) assert metadata CONTENT agreement with source IDLs (type tables/kinds, enum members, record fields, unit scales, dimensions/quantities, operation/contract ids, binary32 fields, rounding modes), not mere compilation | — |
| Generator determinism (track deliverable) | Envelope generator implicitly deterministic | Two full CLI invocations proven byte-identical and equal to committed artifacts (SHA-256 compared) in `test_generator_determinism_two_invocations` | — |

## Toolchain versions recorded for this run

| Tool | Version |
| --- | --- |
| Python (host) | 3.14.10 |
| Node | v26.13.0 |
| gcc | 16.2.0 (MinGW-W64 x86_64-ucrt-posix-seh, r3) |
| g++ | 16.2.0 (MinGW-W64 x86_64-ucrt-posix-seh, r3) |
| cmake | 4.4.4 |
| ninja | 1.13.2 |
| ctest | 4.4.4 |

Dependency note: `python -m pip install --require-hashes --only-binary=:all:
--no-deps -r tests/requirements.txt` FAILS on host Python 3.14 (wheel hash
mismatch against the cp312-pinned hashes). The five pinned dependencies
(attrs 26.1.0, jsonschema 4.26.0, referencing, rpds-py, typing-extensions)
are nonetheless already importable in the host environment, so all
dependency-dependent checks were RUN (not skipped); CI remains the
CPython 3.12 hash-pinned authority.

## Gate totals (verbatim)

### 1. Baseline full unittest suite (pristine origin/main worktree, before any D07 commit)

```
Ran 252 tests in 184.916s

FAILED (errors=1)
```

The single baseline error is `test_counter_sdk_review.CounterSDKReviewTests.
test_installed_native_consumers`: `FileNotFoundError: [WinError 2] The system
cannot find the file specified` invoking `cc` (absent on this Windows host;
gcc/c++ exist). Per the load-flake rule it was re-run standalone BEFORE any
D07 change:

```
Ran 1 test in 38.891s

FAILED (errors=1)
```

Identical failure standalone: pre-existing environment limitation outside D07
ownership, not a regression.

### 2. Post-change full unittest suite (run 1: working tree with the D07 implementation present but not yet committed)

```
Ran 267 tests in 362.479s

FAILED (failures=1, errors=4)
```

267 = 252 baseline + 15 new D07 tests. All 15 D07 tests passed in the
combined run. The four non-baseline problems were each attributed by
standalone re-run / inspection and are all caused by the UNCOMMITTED tree
state, not by the D07 content:

- `ERROR test_counter_sdk_review.test_installed_native_consumers` — same
  pre-existing `cc`-absence environment failure as the baseline (verbatim
  combined-run and standalone-re-run recorded in section 1).
- `ERROR test_draft_admission.test_exact_revision_and_blocked_status` —
  `ValueError: disposition coverage mismatch`: build_report reads the
  COMMITTED ledger at HEAD, which at that moment lacked the D07 entries for
  the already-committed ownership file. Resolved by the implementation
  commit (ledger append + files committed together).
- `ERROR test_semantic_index.test_exact_artifact_and_relationship_campaign`
  and `ERROR test_semantic_integration.test_exact_checkout_cross_model_review`
  — standalone re-runs show both node checkers fail on
  `Command failed: git diff --quiet HEAD --` (exit 1) purely because the
  working tree was dirty with uncommitted D07 files. Resolved once the tree
  is committed; verified by the clean-tree run below.
- `FAIL test_local_tree_disposition.test_complete_tracked_path_coverage` —
  the ledger referenced `docs/track-reports/model-metadata-track-report.md` before that file
  was committed (stale disposition) and the new implementation files were
  still untracked. Resolved by the implementation commit.

### 3. Post-change full unittest suite (run 2: clean committed tree at 272a69b — FINAL)

```
Ran 267 tests in 372.673s

FAILED (errors=1)
```

267 = 252 baseline + 15 new D07 tests. All 15 D07 tests passed. The ONLY
error is the pre-existing `test_counter_sdk_review.test_installed_native_consumers`
`cc`-absence environment failure, identical to the pristine baseline (section 1).
The four run-1 problems caused by the uncommitted tree state (draft_admission
disposition coverage, semantic-index, semantic-integration, local-tree-disposition)
all PASS in this clean-tree run, confirming the run-1 attribution:

- `test_local_tree_disposition.LocalTreeDispositionTests.test_complete_tracked_path_coverage ... ok`
- `test_draft_admission.DraftAdmissionTests.test_exact_revision_and_blocked_status ... ok`
- `test_semantic_index.SemanticIndexTests.test_exact_artifact_and_relationship_campaign ... ok`
- `test_semantic_integration.SemanticIntegrationTests.test_exact_checkout_cross_model_review ... ok`

### 4. Other required gates (verbatim)

```
$ node conformance/check-observations.mjs
JavaScript review vectors passed: 38

$ node conformance/check-binary32.mjs
Binary32 JavaScript vectors passed: 17

$ python -m conformance.check_sdk_install
1/2 Test #1: c_consumer .......................   Passed    1.54 sec
2/2 Test #2: cpp_consumer .....................   Passed    2.51 sec
100% tests passed out of 2
Installed review C and C++ consumer checks passed

$ python -m governance.release_readiness --require-production
exit code 2 (argparse: --commit is required)
$ python -m governance.release_readiness --require-production --commit 8b700b63491f097409cd7e05661aab4b0918aabe
exit code 2
$ python -m governance.draft_admission --require-production
exit code 2 (argparse: --commit is required)
$ python -m governance.draft_admission --require-production --commit 8b700b63491f097409cd7e05661aab4b0918aabe
exit code 2

$ cmake -S . -B /tmp/d07_cmake_gate -G Ninja -DCMAKE_BUILD_TYPE=Release
-- Configuring done (9.0s)
$ cmake --build /tmp/d07_cmake_gate
[8/8] Linking C executable model_metadata_test.exe
$ ctest --test-dir /tmp/d07_cmake_gate --output-on-failure
1/1 Test #1: model_metadata_test ..........   Passed    2.67 sec
100% tests passed out of 1

$ cmake --install /tmp/d07_cmake_gate --prefix /tmp/d07_prefix   (installs include/oaif/model_metadata/model_metadata.h)
$ find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric counter model_metadata)
Generating done — OAIFReview_model_metadata_FOUND true (component discovery verified)

$ python -m unittest tests.test_model_metadata_generator tests.test_d07_bindings_semantics tests.test_d07_independent_consumption tests.test_d07_cmake_build
Ran 15 tests in 59.397s

OK
```

## Honest NOT RUN gaps

- Renode/QEMU/emulators: NOT installed, NOT RUN (per COMMON.md).
- Hardware, physical clock accuracy, formal qualification: NOT RUN, deferred.
- Browser/Node in CI environments other than this host: NOT RUN.
- Hash-pinned `tests/requirements.txt` install on host Python 3.14: FAILED
  (wheel hash mismatch); dependencies were already importable, so dependent
  checks were executed. CI (CPython 3.12) verification NOT RUN here.
- Rust bindings: NOT allocated to D07 — out of scope, not implemented.
- Independent organizational review / rights clearance / SRS freeze: NOT RUN.
- Windows `cc` absence: pre-existing `test_counter_sdk_review` installed-consumer
  test fails on this host because it invokes `cc` (absent; gcc/c++ exist).
  Recorded as a combined-run baseline failure AND a standalone re-run failure
  below; it is an environment limitation outside D07 ownership, not a
  regression. D07 tests resolve `cc`-or-`gcc` and pass.

## Integration items (owner/integrator action; D07 did not touch these)

1. `schemas/**` is CONTROLLED: generated JSON Schemas for the non-envelope
   IDLs are not registered. If wanted, the integrator may add them from
   `bindings/model-metadata/generated/model_metadata.json` content.
2. `bindings/generated/**`, `api/oaif/generated_envelope_metadata.h` and
   `sdk/review-counter/metadata.*` are GENERATED/forbidden: D07 outputs live
   under new paths only; any consolidation into those locations requires an
   owner decision.
3. `cmake/OAIFReviewConfig.cmake.in` and root `CMakeLists.txt` were modified
   within D07-exclusive ownership (new component `model_metadata`, new
   static library, new CTest). `python -m conformance.check_sdk_install`
   still passes (verbatim output recorded above).
4. Disposition ledger: D07 appended 20 entries at the END of the
   `governance/local-tree-disposition.json` entries array (append-only;
   merge-time conflicts resolve by union). Appended path range:
   `docs/track-reports/D07-*`, `generators/model_metadata.py`,
   `bindings/model-metadata/generated/*`, `bindings/c/model_metadata.c`,
   `bindings/c/include/oaif/model_metadata/model_metadata.h`, `bindings/python/*`,
   `bindings/js/*`, `sdk/consumer-examples/*`, `sdk/packaging-model-metadata.md`,
   `tests/test_d07_*.py`, `tests/native/model_metadata.c`.
5. Pre-existing `test_counter_sdk_review.test_installed_native_consumers`
   fails on Windows hosts lacking `cc`; suggest a future track replace `cc`
   with a resolver (file is not D07-owned).
6. `governance/interface-inventory.json` / `governance/current-source-census.json`
   are CONTROLLED registers: new D07 files are not registered there; register
   updates are an owner action if required.

## Deliverables and evidence

- New generator: `generators/model_metadata.py` (revision `model-metadata/1`).
- Generated artifacts (committed, `--check` verified): 5 files under
  `bindings/model-metadata/generated/` and `bindings/c/`.
- Bindings: `bindings/python/oaif_model_metadata.py`, `bindings/js/model_metadata.mjs`.
- SDK: `sdk/consumer-examples/` (3 examples + README), `sdk/packaging-model-metadata.md`.
- CMake: root `CMakeLists.txt` + `cmake/OAIFReviewConfig.cmake.in` (D07-owned).
- Tests: 4 new test modules + 1 native C test (15 test cases, all passing).
- Never merged; owner review gate stands.