# Counter sample SDK review increment 01 — 2026-12-15

Review-only, no normative admission or release authorization. Existing 90 candidate requirements, 13 registered contracts and existing numeric SDK are unchanged. This optional isolated experiment binds only the previous synthetic counter sample binary representation. It is not a general IDL compiler, production SDK or approved ABI.

Four deterministic metadata outputs (C header, JSON, Python and JavaScript) derive from the exact representation model Git blob 3e37404596a2ddeb21686a3fe665e85ec532948f; generator revision counter-metadata/1 is an explicit generation format version, not a release or independent approval. The check driver recomputes the Git blob identifier from source bytes. The generator rejects a changed semantic shape or binary encoding rather than inventing a mapping. Python/JS outputs are metadata, not generated codecs. Rust remains unimplemented pending actual need/toolchain review.

The C11 binding uses caller-owned disjoint buffers, no heap calls, explicit capacity and fixed 9/17 byte representation. It checks size and tag before writing decoded output; refusal preserves destination and written count. A missing value is represented by NULL on encode; decoded absent value is a zero placeholder with available=0. No native struct layout is serialized. Source-level C++11 consumption uses extern C, not a qualified binary ABI. Exact-width integer types and eight-bit bytes required. No measured stack/latency/MCU claim. Source tests use eight shared binary fixtures and explicit refusal preservation. The separate CMake project installs a static review library and headers; it does not change the existing installed review numeric SDK. CI tests target the current Linux toolchain; Windows, Rust, independent implementation, packaging policy and qualification remain outstanding.

Trace: OAIF-REQ-C006, C025, C027, C077, C079, C081. G06 remains open. Run node generators/check_counter_review.mjs --check and python -m unittest discover -s tests -p test_counter_sdk_review.py. No independent review, rights clearance or SRS freeze is claimed.

## Executed local verification

At commit 7462eaa4623240b73a10ec2c73c9f0f8e3ca835f, regenerated all four metadata outputs from the committed model and generator body; exact text matched the retrieved artifacts. Reconstructed the five native build inputs locally and verified their Git blob IDs against the committed tree before building:

| File | Git blob |
| --- | --- |
| CMakeLists.txt | bf45921c8928e3ccd9c7cec9bbc72b2932b67868 |
| consumer.c | 6ed3480e5de88e4d3e54cee8d635642e30a0187d |
| counter_review.c | f8207f254aeb36e8ba2e030012fe6ccc3f3ac736 |
| include/oaif/counter_metadata.h | 11cd9f4bb390156b86614d75c8a00a1ce1c8c7da |
| include/oaif/counter_review.h | 6f8bd79c254f5560c1d65998f73c7884bf64c66d |

Linux x86_64, GCC/G++ 14.2.0, CMake 3.31.6: Release static library build and installation succeeded. C11 and C++11 consumers were compiled with -Wall -Wextra -Werror against the installed headers and archive. Both executed all eight binary fixtures, short-buffer/truncated-record refusal preservation, invalid tag and null-pointer refusal checks successfully (exit 0). This is same-author local review evidence, not independent organizational verification or ABI qualification. The full repository CI, actual Node generator driver and Python unittest wrapper were not executed here. The C fixture table was derived from the prior shared vectors at this increment; automated parity checking of that table against future vector changes is still needed.
