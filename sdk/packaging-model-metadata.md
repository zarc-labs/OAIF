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
    tests.test_d07_bindings_semantics \
    tests.test_d07_independent_consumption \
    tests.test_d07_cmake_build
cmake -S . -B build -G Ninja && cmake --build build && ctest --test-dir build -R model_metadata
```

Determinism: two full generator invocations produce byte-identical artifacts
and match the committed files (asserted in
`tests/test_model_metadata_generator.py`).

Semantic consistency: the generated C/Python/JS outputs are tested for
CONTENT agreement with the source IDLs (type tables and kinds, enum members,
record fields, unit scales, quantity/dimension order, operation and contract
identifiers, floating-point format fields, rounding modes), not merely for
successful compilation.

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
  `python -m conformance.check_sdk_install`).
- Windows host: the pre-existing `test_counter_sdk_review` installed-consumer
  test fails because it invokes `cc`, which is absent on this host (gcc/c++
  exist); model-metadata tests use `cc`-or-`gcc` resolution and record the same
  environment limitation.
- No emulator, hardware, formal qualification, or independent organizational
  verification was performed; those remain NOT RUN.

Trace: plan §6.7 (machine-readable interface definitions, common IDL model
selected scope, metadata generation, C/C++/Python/JavaScript bindings
selected scope, SDK packaging, consumer examples, independent consumption).
Approval and acceptance boundaries stay owner-gated.