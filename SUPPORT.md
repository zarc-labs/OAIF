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
- **Suspected vulnerabilities**: GitHub private vulnerability reporting is
  measured **disabled** on this repository (`gh api
  repos/zarc-labs/OAIF/private-vulnerability-reporting` → `{"enabled": false}`,
  2026-12-18T15:51Z), so the advisories form at
  <https://github.com/zarc-labs/OAIF/security/advisories/new> does not currently
  accept a report. Until an administrator enables it, file a regular issue with
  the minimum detail needed to act, or use a private channel the maintainer has
  published, and include the affected commit, affected
  specification/schema/conformance tool and sanitized reproduction information
  (`SECURITY.md`).
- **Contributions**: follow `CONTRIBUTING.md` — DCO sign-off (a convention; only
  4 of the last 15 commits carried a `Signed-off-by:` trailer at `ec01cf3d` on
  2026-12-18, and no DCO bot or
  signature requirement is configured), focused pull requests targeting
  `pre-main`, and the standalone verification check. Branch protection asks for
  one approving review and a code-owner review, but **an independent approval is
  not obtainable today**: the organization has one human member and `CODEOWNERS`
  currently reports 27 `Unknown owner` errors, so no path has an effective owner.
  Do not read a merged pull request as evidence of independent review.

## Reproducing verification locally

Use CPython 3.12 on a platform for which the dependency lock includes
compatible wheels (the lock is CPython-3.12-only; other interpreters cannot
reproduce the hash-pinned install). See the "Standalone verification" section
of `README.md` for the documented invocation and the disconnected-verification
procedure. CI run evidence is authoritative over local reproduction.