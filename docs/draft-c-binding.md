# Draft C11/C++ source binding for numeric review profiles

This is a source-level review interface for the numeric scaling and binary32
conversion drafts. Status codes use int32_t, not a compiler-dependent enum.
Inputs and results use exact-width integer types, and refusal preserves a
non-null destination. A null destination returns INVALID. There is no
allocation, host floating-point dependency or product checkout.

Build a C11 translation unit with the header in api/oaif/review_numeric.h
and the implementation in bindings/c/review_numeric.c. The header has C++
linkage guards. The existing native vector executable uses this same
implementation, not a duplicate.

No calling convention, shared-library layout, compiler matrix or stable
binary ABI is approved. Namespace, rights, license and independent review
remain unresolved; this is not a production binding or authorization.

The native vector adapter now checks the full scaling and binary32 fixture sets, including invalid numerical bit patterns and destination preservation. The C++ consumer remains a source-linkage smoke test, not a platform ABI qualification.

## Local review SDK installation

With CMake 3.20 or newer and a C11/C++11 toolchain, run `python -m conformance.check_sdk_install`. This builds the numeric static library, installs the C headers and CMake export into a temporary prefix, then builds and runs separate C and C++ consumers using the installed package only. No network package retrieval is performed. This demonstrates source-level consumption on the executed host, not a released SDK, license grant or stable ABI. No platform beyond recorded CI is qualified.
