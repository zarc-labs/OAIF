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
  measured **enabled** on this repository (`gh api
  repos/zarc-labs/OAIF/private-vulnerability-reporting` → `{"enabled": true}`,
  re-read 2026-12-18T19:53Z), so the advisories form at
  <https://github.com/zarc-labs/OAIF/security/advisories/new> accepts a report.
  This supersedes the 2026-12-18T15:51Z reading of `{"enabled": false}` in this
  file and in `SECURITY.md`, which was accurate when measured; the repository
  setting changed after it was recorded. Include the affected commit, affected
  specification/schema/conformance tool and sanitized reproduction information
  (`SECURITY.md`).
- **Contributions**: follow `CONTRIBUTING.md` — DCO sign-off, which GitHub checks
  on every pull request because `web_commit_signoff_required` reads `true`
  (re-read 2026-12-18T19:53Z), though history still lags it: 8 of the last 15
  commits on `origin/pre-main` carried a `Signed-off-by:` trailer at `3f0c8b1`, and
  4 of 15 at the earlier `ec01cf3d` reading; re-run the count rather than trusting
  either. There is still no
  signature requirement configured (`required_signatures` → `false` on both
  branches), focused pull requests target
  `pre-main`, and the standalone verification check. Branch protection asks for
  one approving review and a code-owner review, but **an independent approval is
  not obtainable today**: the organization has one human member. Routing is no
  longer the obstacle — `gh api repos/zarc-labs/OAIF/codeowners/errors` reports no
  errors as of 2026-12-18T19:35Z, superseding the 27 `Unknown owner` errors
  measured at 15:47Z — but every resolved rule routes to that same single account,
  so the effective code owner is never independent of the author.
  Do not read a merged pull request as evidence of independent review.

## Reproducing verification locally

Use CPython 3.12 on a platform for which the dependency lock includes
compatible wheels (the lock is CPython-3.12-only; other interpreters cannot
reproduce the hash-pinned install). See the "Standalone verification" section
of `README.md` for the documented invocation and the disconnected-verification
procedure. CI run evidence is authoritative over local reproduction.