# Support

OAIF is a proposed vendor-neutral framework of automotive interface
specifications and independently executable conformance contracts. Its status
is deliberate and load-bearing: **project direction approved; no normative
specification or production release is approved** (`README.md`). Support
expectations follow from that status.

The declared **OAIF interface library version is `1.0.0`** (single product-version
authority: `project(OAIFReview VERSION 1.0.0 ...)` in `CMakeLists.txt`). That
version identifies the code under review; it is not a support entitlement, and it
is not the `oaif/1.0.0` specification baseline in `idl/` and `registry/`.

## What OAIF is not a support channel for

- OAIF has **no product runtime**. Support scope covers interface definitions,
  IDL/schema artifacts, conformance and review tooling, review bundles and
  verification workflows only (`SECURITY.md`).
- Runtime and product questions belong to [ZARC](https://github.com/zarc-labs/ZARC)
  (reference implementation and runtime platform) and
  [ZARC-Studio](https://github.com/zarc-labs/ZARC-Studio) (engineering
  workbench), which retain their present contract authority until an approved
  OAIF cutover (`README.md`).
- No support obligation, warranty, certification or production readiness is
  implied by any OAIF artifact. The synthetic exchange review candidate
  `0.1.0-candidate.1` is a byte-pinned review artifact, not a supported
  release; formal release signatures are still pending (`README.md`).

## Where to get help

- **Usage and review questions**: open a GitHub issue on
  `zarc-labs/OAIF`. Keep product internals, supplier exports, vehicle data and
  restricted third-party material out of public issues (`SECURITY.md`).
- **Suspected vulnerabilities**: use GitHub private vulnerability reporting
  (<https://github.com/zarc-labs/OAIF/security/advisories/new>), including the
  affected commit, affected specification/schema/conformance tool and sanitized
  reproduction information (`SECURITY.md`).
- **Contributions**: follow `CONTRIBUTING.md` — DCO sign-off, focused pull
  requests targeting `pre-main`, one independent approval plus the standalone
  verification check.

## Reproducing verification locally

Use CPython 3.12 on a platform for which the dependency lock includes
compatible wheels (the lock is CPython-3.12-only; other interpreters cannot
reproduce the hash-pinned install). See the "Standalone verification" section
of `README.md` for the documented invocation and the disconnected-verification
procedure. CI run evidence is authoritative over local reproduction.