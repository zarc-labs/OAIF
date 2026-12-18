# Programme D — Track D03 track report: numerical and quantity semantics

Status: REVIEW_ONLY draft increment. No normative specification, approval,
certification or release authorization is claimed or granted by this track.
Owner review gate stands; this PR is never merged by the track agent.

- Branch: `prog-d/d03-numeric-semantics`
- Base: `origin/main` `8b700b6` (includes merged PR #126)
- Commits on `prog-d/d03-numeric-semantics` (newest last): `b2c914d`
  (ownership declaration, committed first), `989c34f` (vector protocol +
  evaluators + tests + disposition appends), `50396f1` (this report with Run A
  totals), and the confirmation commit recording the Run B totals below.

## Toolchain versions (verbatim)

- `Python 3.14.10` (host; CI targets CPython 3.12 with hash-pinned
  `tests/requirements.txt`)
- `v26.13.0` (Node.js)
- `gcc.exe (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0`
- `g++.exe (MinGW-W64 x86_64-ucrt-posix-seh, built by Brecht Sanders, r3) 16.2.0`
- `cmake version 4.4.4`, `ninja 1.13.2` (installed; NOT used by D03 — the root
  `CMakeLists.txt` belongs to D07 and was not edited; a CMake target for the
  D03 native harness is an integration item below)
- `gh version 2.106.0 (2026-11-25)` (PR tooling)

Hash-pinned dependency install
(`python -m pip install --require-hashes --only-binary=:all: --no-deps -r
tests/requirements.txt`) FAILS on this host with a wheel hash mismatch under
Python 3.14; the pinned dependencies are nevertheless already present and
importable on the host (`attrs 26.1.0`, `jsonschema 4.26.0`, `referencing`,
`rpds-py`, `typing-extensions`), and no suite check was skipped for a missing
dependency. Recorded honestly per COMMON.md.

## What was delivered

One normative review-only vector set executed by four independent evaluators
with byte-identical asserted agreement:

- `test-vectors/d03-integer-edge-v1.json` (22 vectors) — signed 32-bit integer
  edges: identity, overflow, invalid operands, saturating boundary cases.
- `test-vectors/d03-fixed-point-v1.json` (14) — Q16 and rational fixed-point
  scaling with half-away-from-zero rounding, ties and sub-unit magnitudes.
- `test-vectors/d03-rounding-modes-v1.json` (32) — rounding-mode grid:
  `half_away`, `half_even`, `floor`, `ceil` over tie, near-tie, exact and
  sub-unit rationals, positive and negative.
- `test-vectors/d03-saturation-v1.json` (17) — saturating 32-bit addition and
  multiplication, clamp at either bound, invalid operands.
- `test-vectors/d03-unit-conversion-v1.json` (13) — binary64 quantity
  conversion: Celsius→Fahrenheit (`x * 9.0 / 5.0 + 32.0`) and
  km→miles (`x * 1.609344`), inputs as exact hexadecimal float strings.
  **Corrected by this wave's integration, not by this bullet:** the km→miles
  form stated above and in the frozen `specifications/draft-numeric-semantics.md:34`
  is inverted — 1.609344 is kilometres per mile, so multiplying converts miles
  to kilometres. `test-vectors/d03-unit-conversion-v2.json` supersedes the -v1
  family with the divisor `x / 1.609344` (measured: 1 km → `0x3FE3E245D6AABF84`
  = 0.621371192237334 mi, where -v1 recorded `0x3FF9BFDF7E8038A0` = 1.609344);
  the -v1 file stays byte-frozen at blob `2e31f4a9c0083aeed178ea95eaafe1100cea83f9`
  as history. The defect and its correction are recorded in
  `governance/specification-corrigenda.json` (CORR-2026-12-18-001, finding
  OAIF-C09) and gated by `tests/test_specification_corrigenda.py`, which
  re-derives the expectation from the 1959 international mile definition
  instead of reading it back out of the vector file.
- `test-vectors/d03-precision-boundary-v1.json` (14) — binary64 integer
  exactness at the 2^53 hinge (`f64_exact`, decimal-string arguments so the
  beyond-2^53 values stay exact in every language) and boundary-mantissa
  conversion inputs.
- Evaluators: `conformance/numeric_semantics_vectors.py` (Python reference),
  `conformance/check-numeric-semantics-vectors.mjs` (Node ESM, BigInt integer
  arithmetic, own hexadecimal-float parser), `tests/native/numeric_semantics_vectors.c`
  (C11), `tests/native/numeric_semantics_vectors.cpp` (C++11). The native harnesses
  are compiled directly with gcc/g++ inside `tests/test_numeric_semantics_vectors.py`;
  the root `CMakeLists.txt` was not touched.
- `tests/test_numeric_semantics_vectors.py` (7 tests) — asserts every vector's
  recorded per-language expected outcome in each language, byte-identical
  outcome lines across all available evaluators, and 256-case differential
  agreement of the D03 fixed-point reference with the committed
  `conformance/numeric.py` (`scale`, `q16`) semantics.

Protocol: each vector prints `<id> <STATUS> <value>`; integer operations emit
decimal integers, binary64 operations emit the 16 lowercase hex digits of the
big-endian IEEE 754 bits, null outcomes emit `null`. Statuses: `OK`,
`OVERFLOW`, `INVALID`, `SATURATED`, `NOT_EXACT`. No IEEE-754 conformance claim
is made beyond what these executed vectors prove.

## Audit table (plan §6.3 target → state at base 8b700b6 → implemented → remaining)

| Plan §6.3 target | State at base | Implemented by D03 | Remaining |
| --- | --- | --- | --- |
| Integer semantics | `draft-numeric-v1.json` (28 scale/q16 vectors) executed Python+C via `check_numeric_native` | integer-edge family (22) executed in Python, Node, C, C++ | wider integer domains (i64/u64 semantics), registry integration |
| Fixed-point scaling | `conformance/numeric.py` `scale`/`q16`, Python-only reference + C differential in CI gate | fixed-point family (14) in 4 languages + 256-case differential vs `conformance/numeric.py` | Q-format catalog, metamodel/quantity review integration |
| Floating-point representation | `draft-binary32-v1.json` + `binary32.py`/`binary32.mjs` (binary32 review) | precision-boundary family (14): binary64 exactness hinge, hex-float inputs, 4-language bits agreement | binary16/binary128, rounding-direction metadata, conformance claims (none made) |
| Units and quantity conversion | `draft-physical-quantity-model-v1.json` metamodel only, no executable vectors | unit-conversion family (13): C↔F, km↔mi in binary64 across 4 languages | unit registry, dimension algebra, more conversion families |
| Rounding | half-away-from-zero only (`numeric.py`) | rounding-mode grid (32): half_away/half_even/floor/ceil | half_odd and other modes, float-conversion rounding |
| Saturation | none | saturation family (17): add/mul clamp cases in 4 languages | saturation on float conversions, clamping policy metadata |
| Same vectors across supported bindings | Python + C (CI gate) | Python + Node ESM + C11 + C++11, byte-identical asserted | additional approved bindings (e.g. Rust) when admitted |

## Gate totals (verbatim)

### 1. Baseline full unittest suite (pristine `origin/main` 8b700b6, before any D03 commit)

```
Ran 252 tests in 176.598s
FAILED (errors=1)
```

The single error is `test_installed_native_consumers`
(`test_counter_sdk_review`), `FileNotFoundError: [WinError 2]` — the test
invokes a compiler named `cc`, and no `cc.exe` exists on this host (only
`gcc`/`g++`/`c++`). Standalone re-run per the load-flake rule:

```
Ran 2 tests in 15.212s
FAILED (errors=1)
```

Same error standalone: environmental and pre-existing at the base commit, not
a load flake and not a D03 regression. D03 touches none of those files.

### 2. Post-change full unittest suite

Run A (after implementation commit `989c34f`, before the report commit):

```
Ran 259 tests in 325.609s
FAILED (failures=1, errors=2)
```

All 7 new D03 tests passed inside this run. The three non-green items, each
attributed per the load-flake rule:

1. `ERROR: test_installed_native_consumers (test_counter_sdk_review)` —
   `FileNotFoundError: [WinError 2]` for the `cc` compiler name; identical to
   the baseline error and to a baseline standalone re-run
   (`Ran 2 tests in 15.212s` / `FAILED (errors=1)`). Environmental,
   pre-existing at base commit 8b700b6, outside D03 ownership.
2. `ERROR: test_exact_revision_and_blocked_status (test_draft_admission)` —
   `ValueError("disposition coverage mismatch")`: `governance/draft_admission.py`
   requires ledger entries to equal the tracked file set exactly, and the
   ledger entry for `docs/track-reports/numeric-semantics-track-report.md` existed before that file
   became tracked (run A predates the report commit). Transient by design of
   the append-only ledger rule; resolved by committing this report, then
   re-verified standalone (see Run B).
3. `FAIL: test_complete_tracked_path_coverage
   (test_local_tree_disposition)` — `stale disposition:
   docs/track-reports/numeric-semantics-track-report.md`; the same transient untracked-report state.

Run B (final confirmation after the report commit; items 2 and 3 of Run A were
the transient ledger entries for this report file before it became tracked):

```
Ran 259 tests in 395.108s
FAILED (errors=1)
```

The single error is the pre-existing environmental `test_installed_native_consumers`
(`cc` compiler name missing on this host), identical to the baseline error and
to its standalone re-runs before and after the D03 changes (`Ran 2 tests in
48.209s` / `FAILED (errors=1)` post-change). Both Run A transient items
(`test_draft_admission` disposition coverage and `test_local_tree_disposition`
stale entry) are resolved: standalone re-run after the report commit gave
`Ran 4 tests in 24.454s` / `OK`. All 7 D03 tests passed in Run B. Parity with
baseline: the same single environmental error, plus the 7 new passing D03
tests (252 → 259).

### 3. Common conformance gates (post-change)

```
$ node conformance/check-observations.mjs
JavaScript review vectors passed: 38   (exit 0)
$ node conformance/check-binary32.mjs
Binary32 JavaScript vectors passed: 17   (exit 0)
```

### 4. D03 area gates (post-change)

```
$ python -m conformance.numeric_semantics_vectors
# D03 Python vectors evaluated: 112
# D03 Python vectors verified: 112   (exit 0)
$ node conformance/check-numeric-semantics-vectors.mjs
# D03 JavaScript vectors evaluated: 112
# D03 JavaScript vectors verified: 112   (exit 0)
```

C11 and C++11 evaluators compile warning-free under
`-Wall -Wextra -Werror -pedantic` (gcc/g++ 16.2.0) and evaluate the same 112
flattened vectors:

```
# D03 C vectors evaluated: 112   (exit 0)
# D03 C++ vectors evaluated: 112   (exit 0)
```

All four evaluators produce byte-identical outcome lines for all 112 vectors
(asserted by `tests/test_numeric_semantics_vectors.py`, 7 tests, OK).

### 5. `python -m conformance.check_numeric_native`

Pristine host (no `cc.exe`), baseline and post-change, identical: exit 1,
`FileNotFoundError: [WinError 2]` for `cc` — unchanged from baseline.
With a local, out-of-repo `cc` shim (a copy of gcc.exe plus
`COMPILER_PATH`/`GCC_EXEC_PREFIX`/include environment variables; nothing in
the repo was modified), baseline and post-change both:

```
C11 deterministic differential checks passed: 256
C11 binary32 review vectors passed: 17
C11 numeric review vectors passed: 28   (exit 0)
```

### 6. Governance gates (post-change)

```
$ python -m governance.release_readiness --require-production   → exit 2 (required)
$ python -m governance.draft_admission --require-production     → exit 2 (required)
```

## Honest NOT RUN gaps

- Renode/QEMU/emulators: NOT RUN (not installed; installation prohibited).
- Browser and other JS runtimes beyond Node v26.13.0: NOT RUN.
- CPython 3.12 CI matrix: NOT RUN locally (host is 3.14.10; hash-pinned
  install fails on 3.14 as recorded above; host-installed pinned deps kept the
  suite dependency-complete).
- CMake/ninja build of the D03 native harness: NOT RUN (root `CMakeLists.txt`
  is D07-owned; harness compiled directly with gcc/g++ instead).
- Formal IEEE-754 conformance testing: NOT RUN and NOT CLAIMED — only the
  executed vectors' agreement is asserted.
- Hardware/physical-clock qualification, formal release: deferred, NOT RUN.

## Integration items (recorded, not performed by D03)

1. Root `CMakeLists.txt` (D07-owned): add targets compiling
   `tests/native/numeric_semantics_vectors.c` (`-std=c11`) and
   `tests/native/numeric_semantics_vectors.cpp` (`-std=c++11`) with ctest entries
   analogous to the existing native consumer tests.
2. CI workflows (CONTROLLED): optionally add
   `python -m conformance.numeric_semantics_vectors` and
   `node conformance/check-numeric-semantics-vectors.mjs` as gates; ensure a `cc`
   provider (or gcc-aliased invocation) so `check_numeric_native` and
   `test_installed_native_consumers` run on hosts like this one.
3. Review-bundle/metamodel owners (blob-pinned files): register the
   `draft.oaif.d03-numeric-semantics/1` contract and the six `d03-*` vector
   families if the consolidated review evidence index should carry them.
4. Disposition ledger merge: D03 appended exactly 13 entries at the END of the
   `entries` array (paths `docs/track-reports/D03-*`, `test-vectors/d03-*`,
   `conformance/numeric_semantics_vectors.py`,
   `conformance/check-numeric-semantics-vectors.mjs`,
   `tests/native/d03_numeric_vectors.{c,cpp}`,
   `tests/test_numeric_semantics_vectors.py`); resolve merge conflicts by union of
   entries; no existing entry was modified.
5. `test_installed_native_consumers` baseline failure is environmental
   (missing `cc.exe` on this host class); no D03 file is involved.

## Honesty statement

Every number in this report is verbatim from a real run on this host on
December 2026. No result was fabricated, no gate weakened, no prohibited file
edited, and no background test task was left running at session end.