# Unified native SDK review installation

This is an experimental, source-level CMake installation, not an approved
production SDK or ABI. The root package exports both existing implementations:
`OAIFReview::numeric` and `OAIFReview::counter`. The standalone counter
SDK project and numeric public interfaces are retained without changes.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --config Release
cmake --install build --config Release --prefix ./review-install
```

An installed consumer can use
`find_package(OAIFReview CONFIG REQUIRED COMPONENTS numeric counter)`
and link the two targets explicitly. The existing native C11 and C++11
examples exercise both libraries. The numeric library's existing target name
is unchanged; consumers that request no components remain supported.

Run `python -m conformance.check_sdk_install` from the checkout to build,
install, relocate the package, discover it from an isolated consumer, run
both examples and confirm refusal of a required unknown component.

This increment does not modify wire representations, generate a new ABI,
establish production platform support, transfer product contract authority
or grant rights. The existing standalone workflow provides Linux review
evidence; other platforms, independent qualification, normative scope and
production release admission remain outstanding.

Component discovery explicitly resets known component flags before testing target presence and sets unrecognized requested components unavailable. The relocated installation checks cover an optional unknown component (successful package discovery with that component unavailable) and a required unknown component (refusal), including stale caller-side component flags. Full installed SDK verification for this revision remains required.
