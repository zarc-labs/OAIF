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

Each example asserts concrete semantic CONTENT against the source IDL facts
(unit scales, enum members, record fields, operation/contract identifiers,
binary32 fields, rounding modes, dimension order) and exits non-zero on any
mismatch. They are independent consumers: they resolve every input relative
to their own location, so they also run unchanged from a COPY of the tree
outside the repository checkout (see `tests/test_model_metadata_independent_consumption.py`).

## CMake consumption

The root CMake project installs the generated metadata library as component
`model_metadata` (target `OAIFReview::model_metadata`, header
`oaif/model_metadata/model_metadata.h`):

```sh
cmake -S . -B build -G Ninja -DCMAKE_INSTALL_PREFIX=<prefix>
cmake --build build
cmake --install build
```

See `sdk/packaging-model-metadata.md` for packaging notes and the verification trace.