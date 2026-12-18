# model-metadata SDK consumer examples — review-only draft

Draft, review-only examples for the model-metadata model-metadata SDK increment. No
normative admission, no approved API/ABI, no release authorization.

These examples consume the generated review model metadata (bindings/c,
bindings/python, bindings/js) that `generators/model_metadata.py` derives
deterministically from the six non-envelope review IDLs under `idl/`. Rust
bindings are not allocated to model-metadata and are out of scope.

## Examples

| Example | Language | Run |
| --- | --- | --- |
| `consume_model_metadata.py` | Python 3 (stdlib only) | `python sdk/consumer-examples/consume_model_metadata.py` |
| `consume_model_metadata.mjs` | Node ESM | `node sdk/consumer-examples/consume_model_metadata.mjs` |
| `model_metadata_consumer.c` | C11 | `cc -std=c11 -I bindings/c/include sdk/consumer-examples/model_metadata_consumer.c bindings/c/model_metadata.c -o consumer && ./consumer` |

`cc` is the first candidate of the same `cc`/`gcc`/`clang` fallback the repository's
native gates use; substitute whichever of those the host provides (on MSVC,
`cl /std:c11`). The examples themselves assert no platform.

Each example asserts concrete semantic CONTENT against the source IDL facts
(unit scales, enum members, record fields, operation/contract identifiers,
binary32 fields, rounding modes, dimension order), asserts the documented
miss convention of its language (C `NULL`, Python `None`, JavaScript `null`) and
exits non-zero on any mismatch. They are independent consumers: they resolve
every input relative to their own location, so they also run unchanged from a
COPY of the tree outside the repository checkout (see
`tests/test_model_metadata_independent_consumption.py`, and the Python/JavaScript
consumption contract in `sdk/packaging-model-metadata.md`).

## CMake consumption

The root CMake project installs the generated metadata library as component
`model_metadata` (target `OAIFReview::model_metadata`, header
`oaif/model_metadata/model_metadata.h`):

```sh
cmake --preset review -DCMAKE_INSTALL_PREFIX=<prefix>
cmake --build --preset review
cmake --install build/review
```

and an installed consumer asks for it by that name:

```cmake
find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric counter model_metadata)
target_link_libraries(my_target PRIVATE
    OAIFReview::numeric OAIFReview::counter OAIFReview::model_metadata)
```

`examples/native/sdk_consumer/` is that consumer, end to end, and
`python -m conformance.check_sdk_install` builds and runs it against a relocated
install prefix. Requesting the component under its retired campaign-codename
spelling is refused by `find_package`; no alias is published for it.

See `sdk/packaging-model-metadata.md` for the package surface, the uniform
value/error contract, the regeneration commands and the verification trace.
