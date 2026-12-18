# model-metadata packaging increment — IDL, SDK and language bindings (review-only draft)

Draft packaging notes for the model-metadata track (Programme D). Review-only: no
normative admission, no production SDK, no approved ABI, no release
authorization. Everything here is a review proposal for owner gating.

## Scope delivered by model-metadata

- `generators/model_metadata.py`: deterministic generator (revision
  `model-metadata/1`) for the six non-envelope review IDLs
  (`idl/draft-portable-type-model-v1.json`, `...-v2.json`,
  `draft-common-outcome-model-v1.json`, `draft-dependency-model-v1.json`,
  `draft-floating-point-model-v1.json`, `draft-physical-quantity-model-v1.json`).
  It rejects any IDL whose `status` is not `REVIEW_ONLY`, whose `format`
  differs from the declared review format, or whose `normative_admission`
  is not `false`.
- Generated artifacts (new paths only; `bindings/generated/**` and
  `schemas/**` are untouched CONTROLLED/GENERATED evidence):
  - `bindings/model-metadata/generated/model_metadata.json`
  - `bindings/model-metadata/generated/model_metadata.py`
  - `bindings/model-metadata/generated/model_metadata.mjs`
  - `bindings/c/include/oaif/model_metadata/model_metadata.h`
  - `bindings/c/model_metadata.c`
- Language views (hand-written, selected scope):
  - C11 static library target `oaif_model_metadata`
    (installed component `model_metadata`, alias
    `OAIFReview::model_metadata`) with a source-level C11/C++11 API.
  - `bindings/python/oaif_model_metadata.py`: stdlib-only runtime view.
  - `bindings/js/model_metadata.mjs`: ESM runtime view.
- Consumer examples under `sdk/consumer-examples/` (Python, Node ESM, C11),
  each asserting semantic CONTENT agreement with the source IDLs and
  runnable from a copy of the tree outside the checkout.
- CMake additions in the model-metadata-owned root `CMakeLists.txt` and
  `cmake/OAIFReviewConfig.cmake.in`: new static library, installed header
  directory `oaif/model_metadata/`, new package component, and a CTest semantic
  consistency test (`tests/native/model_metadata.c`).

## Regeneration and verification

```sh
python -m generators.model_metadata          # regenerate (byte-stable)
python -m generators.model_metadata --check  # verify committed artifacts
python -m unittest tests.test_model_metadata_generator \
    tests.test_model_metadata_bindings_semantics \
    tests.test_model_metadata_independent_consumption \
    tests.test_model_metadata_cmake_build
cmake --preset review && cmake --build --preset review && ctest --preset review
```

`ctest --preset review` is the Ninja-backed review preset; `--preset review-make`
is the same surface for a host without Ninja (`cmake --preset review-make`,
`cmake --build --preset review-make`, `ctest --preset review-make`). Both name the
Release configuration so a multi-config host generator builds and tests the same
thing the single-config quickstart does.

Determinism: two full generator invocations produce byte-identical artifacts
and match the committed files (asserted in
`tests/test_model_metadata_generator.py`).

Semantic consistency: the generated C/Python/JS outputs are tested for
CONTENT agreement with the source IDLs (type tables and kinds, enum members,
record fields, unit scales, quantity/dimension order, operation and contract
identifiers, floating-point format fields, rounding modes), not merely for
successful compilation.

## CMake package surface

The package has exactly three components, and their names are the `EXPORT_NAME`
values declared in the root `CMakeLists.txt` — nothing else is advertised and no
alias exists for any other spelling:

```cmake
find_package(OAIFReview CONFIG REQUIRED COMPONENTS model_metadata)
target_link_libraries(my_target PRIVATE OAIFReview::model_metadata)
```

All three together, which is what `examples/native/sdk_consumer/` and
`sdk/consumer-examples/` consume:

```cmake
find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric counter model_metadata)
target_link_libraries(my_target PRIVATE
    OAIFReview::numeric OAIFReview::counter OAIFReview::model_metadata)
```

`cmake/OAIFReviewConfig.cmake.in` sets `OAIFReview_<component>_FOUND` from the
imported target and then calls `check_required_components(OAIFReview)`. A
component spelled any other way — including the retired campaign codename prefix
(`d07_…`) that named this track before the 2026-12-18 owner-authorized cutover —
listed as a non-path rename in `docs/codename-rename-map.md` section 6 item 1 and
executed under scope decision A of
`governance/codename-cutover-decision-2026-12-18.json` — is
an unknown component and a `REQUIRED` request for it fails to configure. That
refusal is the intended cutover behaviour, not a bug to paper over with an alias.

`tests/test_model_metadata_bindings_semantics.py::D07CMakeSurfaceTests`
recomputes the component list from the `EXPORT_NAME` properties in
`CMakeLists.txt` and the `_OAIFReview_COMPONENTS` mirror in the config template,
scanning executable text only so explanatory comments are neither counted as
declarations nor banned, and checks that this document,
`sdk/consumer-examples/README.md` and
`examples/native/sdk_consumer/CMakeLists.txt` actually request the same spelling,
so the advertised component cannot drift from the exported target on one side only.
`python -m conformance.check_sdk_install` proves the same thing against a real
relocated install tree: it configures a consumer that requires COMPONENTS
model_metadata, and separately asserts that requiring the retired codename
spelling FAILS to configure.

## Uniform binding value and error contract

One value contract and one error contract, shared by the generated C header,
`bindings/python/oaif_model_metadata.py` and `bindings/js/model_metadata.mjs`.
Each binding states the contract where it is enforced, and
`tests/test_model_metadata_bindings_semantics.py` asserts both the wording and
the behaviour, in all three languages, against the source IDL.

Value contract — unit scale numerator and denominator:

- Wire form (the generated JSON) and the C accessors: exact **decimal strings**
  (`unit_scale_numerator` / `unit_scale_denominator` return `const char *`).
- Python form: a `(numerator, denominator)` tuple of `int`.
- JavaScript form: a two-element `[BigInt, BigInt]` tuple.
- No language routes a scale through `float`/`Number`. Above the IEEE-754
  binary64 exact-integer range (2**53) a `Number` silently drops digits, so
  conversion there is forbidden; consumers who need the wire form use
  `str(...)`/`String(...)`, which round-trips the decimal text exactly.
- Because `int` and `BigInt` are arbitrary-precision, **no scale can overflow**,
  so the C++-side overflow status is not part of this contract at all.
- Every other lookup returns the stored JSON value unchanged.

Error contract — one convention per language, no exceptions for a miss:

- C: a miss returns `NULL` (out-of-range index, unknown or `NULL` key, absent
  optional member); the `*_count()` accessors return `0u` for an unknown model.
  Absence and out-of-range are the same answer, and no error code distinguishes
  them. Caller-owned storage is untouched on any refusal (see
  `api/oaif/review_numeric.h` for the same rule on the numeric surface).
- Python: a miss returns `None` and never raises `KeyError`/`TypeError`; callers
  test `is None`. The module raises only for a broken environment (the generated
  document is not at the documented relative path).
- JavaScript: a miss returns `null` and never throws; `undefined` is not a
  possible answer, and inherited keys (`constructor`, `__proto__`) are misses.
  Callers test `=== null`.

## Native CTest surface

The root `CMakeLists.txt` registers the whole native review surface, so one
`ctest --preset review` covers it instead of a single target:

| Test | Asserts |
| --- | --- |
| `model_metadata_test`, `model_metadata_scales` | generated C metadata content; the `--scales` mode dumps `"<unit-id> <numerator> <denominator>"` for all 46 units so the cross-binding test can diff C against Python and JavaScript |
| `numeric_review_ok_scale` | `scale 1 1 2` prints `OK 1` |
| `numeric_review_refused_denominator` | `scale 1 1 0` prints `INVALID 123456789` |
| `numeric_review_refused_q16_overflow` | `q16 2147483647 131072` prints `OVERFLOW 123456789` |
| `numeric_review_refused_binary32_nonfinite` | `binary32 2139095040` prints `INVALID 123456789` |
| `numeric_semantics_vectors_c` (+ `_cpp`, `review_numeric_api_cpp` where a C++ compiler exists) | the vector evaluators build and consume every flattened `test-vectors/d03-*.json` line |

The sentinel `123456789` in the refusal tests is the documented
destination-untouched-on-refusal behaviour, not an expected result value. The
flattened vector text is produced at configure time from the pinned
`test-vectors/d03-*.json` families using CMake's own JSON reader, with
configure-time probes that fail loudly if the file set, the vector count or the
pinned token spellings do not survive flattening — no interpreter or package
manager is needed to configure the native tests.

These CTest registrations add build coverage and an executable smoke assertion.
They do NOT replace `tests/test_numeric_semantics_vectors.py`, which stays the
authority for cross-language outcome AGREEMENT, and they assert nothing about a
supported platform.

## Python and JavaScript consumption contract

Neither `bindings/python/oaif_model_metadata.py` nor `bindings/js/model_metadata.mjs`
is an installable distribution. Each resolves the generated document **relative to
its own file location**, so the unit of consumption is a copied subtree, not a
single file and not an installed tree. The contract is exactly this layout,
copied verbatim from the repository root (or from any directory containing it):

```text
bindings/python/oaif_model_metadata.py
bindings/js/model_metadata.mjs
bindings/model-metadata/generated/model_metadata.py
bindings/model-metadata/generated/model_metadata.mjs
bindings/model-metadata/generated/model_metadata.json
sdk/consumer-examples/            # optional: the runnable examples
```

Copy those paths, keep the relative positions shown, and run:

```sh
python sdk/consumer-examples/consume_model_metadata.py
node sdk/consumer-examples/consume_model_metadata.mjs
```

Nothing else is required: stdlib Python 3 and Node ESM only, no `PYTHONPATH`, no
`pip install`, no `npm install`, no site-packages or `node_modules` placement.
The Python view reports the layout by name when the generated module is not
where the contract says it is, instead of raising a bare traceback. Copying the
view without the generated document, or re-flattening the layout (for example
placing `model_metadata.py` next to `oaif_model_metadata.py`), is outside the
contract and fails.

What is NOT established here, and must not be inferred from it:

- Installed-artifact independence for Python and JavaScript is NOT tested. The
  CMake install tree ships the C library and headers only; it installs no Python
  or JavaScript module. `tests/test_installed_sdk_inventory.py` and
  `tests/test_installed_sdk_execution.py` therefore say nothing about these two
  views.
- `pyproject.toml` is a static-analysis configuration, not packaging
  metadata: it declares no `[project]` or `[build-system]` table, so there is no
  wheel, no sdist and no source of distribution to install from.

## Known gaps and integration items

- Schema generation for the non-envelope IDLs is NOT done: `schemas/**` is a
  CONTROLLED path model-metadata may not write. Registering generated JSON Schemas
  there is an integration item for the owner/integrator.
- Rust bindings: NOT allocated to model-metadata; out of scope (not implemented).
- `sdk/review-counter/` generated metadata and pinned sources are untouched;
  wiring the model-metadata metadata into that SDK would require editing CONTROLLED
  paths (integration item).
- Package component `model_metadata` is added to
  `cmake/OAIFReviewConfig.cmake.in`; consumers requiring only
  `numeric`/`counter` are unaffected (verified by
  `python -m conformance.check_sdk_install`, which also proves the positive
  component request above and the retired-codename refusal).
- **OWNER_DECISION_REQUIRED — published distributions.** Publishing a Python
  wheel and an npm package for these two views is an owner release decision and
  is NOT done here. The blocking scope is concrete: a distribution name, a
  version-identity rule that keeps the three coexisting `1.0.0`/`oaif/1.0.0`/
  `0.1.0-candidate.1` identities distinct (GOVERNANCE.md), a `[project]` table
  (which `pyproject.toml` deliberately omits and which
  `tests/test_repository_naming.py` constrains), registry credentials and
  ownership, a digest-pin refresh for the newly shipped artifact inventory, and
  the release-approval boundary itself. Until an owner records those, the tree
  above is the only supported consumption route, and no document here may claim
  an installable package.
- Windows host: `.github/workflows/standalone-review.yml` now has a
  `native-windows` job that CONFIGURES, BUILDS, `ctest`s and installs/consumes
  the review SDK on the version-pinned `windows-2022` image. That is execution
  COVERAGE only: it does
  not qualify Windows, and nothing here states that Windows is a supported
  platform. The cross-language conformance and review-bundle campaign stays on
  the Linux job, because `conformance/run_review.py` and
  `conformance/verification_crosslang_aggregate.py` probe `cc`/`c++` on `PATH`
  (CONTROLLED paths, unchanged) and a Windows runner's default toolchain does not
  provide them; `conformance/check_numeric_native.py` now uses the same
  `cc`/`gcc`/`clang` fallback as `tests/test_counter_sdk_review.py` instead of
  assuming `cc`.
- No emulator, hardware, formal qualification, or independent organizational
  verification was performed; those remain NOT RUN.

Trace: plan §6.7 (machine-readable interface definitions, common IDL model
selected scope, metadata generation, C/C++/Python/JavaScript bindings
selected scope, SDK packaging, consumer examples, independent consumption).
Approval and acceptance boundaries stay owner-gated.