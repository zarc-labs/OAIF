# Governance

This document summarizes the governance records that already exist in this
repository. It introduces no new policy; the authoritative records are the
files linked below.

## Authority and status

- Project direction is **approved**: `governance/project-policy-decision.json`
  (schema `oaif.project-policy-decision/1`, date 2026-12-14, status
  `APPROVED_PROJECT_DIRECTION`). Name: Open Automotive Interface Framework
  (OAIF); architecture: vendor-neutral implementation-independent
  specifications and conformance.
- The direction is **not** a blanket license grant, trademark clearance,
  normative contract admission, API rename, certification or release approval
  (`README.md`). Execution flags in the policy decision record
  `production_qualified: false`, `publication_authorized_for_specific_revision:
  false`, `normative_admission: false`; current contract authority remains
  `zarc-labs/ZARC`.
- Outstanding gates recorded in the policy decision: trademark/name clearance,
  individual rights and normative contract admission, actual administration
  enforcement, independent semantic and conformance review, production artifact
  scope and qualification, immutable release and consumer compatibility, and
  the exact-revision publication decision. The per-decision state is tracked in
  `governance/admission-readiness.json`.

## Ecosystem roles

Per `README.md`: OAIF is the proposed authority for reviewed, rights-cleared
public interoperability definitions; ZARC is the reference implementation and
runtime platform and retains its present contract authority until an approved
cutover; ZARC-Studio is engineering workbench, simulation orchestration and
digital twin tooling. OAIF must remain independently consumable and testable
without either product checkout. The controlling transition is ZARC #1231,
coordinated through ZARC #1219.

## Licensing

- Default for eligible new code and specifications: Apache-2.0, per the
  2026-12-15 licensing amendment (`governance/licensing-policy-amendment.json`,
  `LICENSE`). Eligibility requires per-artifact rights and provenance
  verification.
- Existing product contracts, licenses (including the MIT-licensed review
  candidate `0.1.0-candidate.1`) and published versions remain unchanged until
  separately cleared and explicitly migrated (`README.md`).

## Contribution and review model

Per `CONTRIBUTING.md` and the policy decision:

- Contributions use the Developer Certificate of Origin (DCO 1.1); a sign-off
  is not an independent rights clearance or cryptographic signature.
- Focused pull requests target `pre-main`; promotion to `main` is by PR.
- Required independent approvals: 1; required workflow: "Standalone review
  verification" (policy `branch_policy`, with `require_current_base`, resolved
  conversations, no force pushes, no deletion, no admin bypass recorded).
- Enforcement was measured directly on 2026-12-18 through the GitHub
  branch-protection REST API. This section previously instructed "do not claim
  enforcement until verified"; that condition is now satisfied, so the
  measured state replaces the instruction rather than contradicting it.
  `main` and `pre-main` are configured
  identically: required status context
  `Required consolidated verification verdict` — the `verdict` job of the
  "Standalone review verification" workflow, not its `verify` job — with
  `strict` current base, one approving review, stale-review dismissal,
  code-owner review required, resolved conversations required, and force
  push and branch deletion prohibited. `require_code_owner_reviews` is
  operative rather than inert because a root `CODEOWNERS` file exists and
  assigns every path to `@zarc-labs/maintainers`.
  `governance/branch-protection-enforcement.json` carries this measured
  record; the `ADMINISTRATION REQUIRED` value still published in
  `governance/admission-readiness.json` is a stale pre-verification
  placeholder that understates it, and refreshing that file is owner-gated
  because it is a blob-pinned release-scope anchor.
- One approved policy element is NOT enforced: `enforce_admins` is `false`
  on both branches, so a repository administrator can still merge without an
  approving review, without the required verification context and without an
  up-to-date base. Non-administrative contributors are fully bound. This is a
  recorded owner decision rather than an oversight — with a single-member
  maintainers team, `enforce_admins: true` alongside one required approving
  review would make every pull request unmergeable. Do not describe the
  protection as absolute.
- A merge does not admit a normative contract or authorize a production
  release.

## Tree-usage census methodology

This tree is **import-wired**: usage is expressed as module and target
identifiers, not as filename tokens. A census that greps for a file's path or
basename therefore reports false negatives here and must not be used as a
deletion signal. A 2026-12-17 path-token census classified 59 of 61 non-test
paths (96.7%) as unreferenced in error.

Before any path in this repository is judged unreferenced, resolve usage through
all three of:

1. **Dotted module imports** — `from conformance.binary32 import convert`
   references `conformance/binary32.py` with no filename token; intra-package
   imports between sibling `governance/` modules are invisible to a path scan.
2. **Module invocations** — `python -m conformance.check_numeric_native`
   (for example `.github/workflows/standalone-review.yml`) omits the `.py`
   extension, so the basename never appears.
3. **Build and test target name lists** — `CMakeLists.txt` names sources and
   CTest cases (`add_library(oaif_review_numeric STATIC bindings/c/review_numeric.c)`,
   `add_test(NAME c_consumer ...)`), and `unittest discover -s tests -p "test_*.py"`
   makes every test module live by construction with no explicit referrer.
   Generated artifacts are additionally named by a computed key rather than a
   literal path.

`governance/local-tree-disposition.json` is **authoritative** over any census
output: it classifies every tracked path with a disposition and purpose, and
`tests/test_local_tree_disposition.py` fails on any path missing from it or any
stale row. Where a census and the ledger disagree, the ledger is correct. Changing
a disposition, removing a path, or amending a dated review register or a reviewed
successor chain is an owner decision requiring re-review, not a census result.

## Ownership

- Repository ownership: `CODEOWNERS` assigns all paths to `@NewtonRedRing`
  (organization has no teams).
- Work-track ownership: the Programme D/E tracks record per-track
  responsibility, branch and owned new paths in
  `docs/track-reports/*-ownership.json` (Programme D and E tracks)
  (schema `oaif.track-ownership/1`), each `REVIEW_ONLY` with
  `normative_admission: false`.

## Versioning and namespaces

- Versioning: SemVer 2.0.0. The single authoritative product-version declaration
  is the `VERSION` in the `project(OAIFReview ...)` call of the top-level
  `CMakeLists.txt`; it declares the OAIF interface library version `1.0.0`, the
  value previously recorded only as a target in
  `governance/project-policy-decision.json` (`target_product_version`, an
  owner-decision record preserved verbatim). Every other product version derives
  from that line or is validated against it by
  `tests/test_semantic_release_scope.py`; no second hand-numbered product version
  site may be added.
- Version namespaces. Three unrelated `1.0.0`-valued identities coexist and must
  be named explicitly rather than renumbered: write the product version as
  **OAIF interface library 1.0.0**; write the specification identity as
  **oaif/1.0.0** (the frozen contract revision in `idl/`, `registry/` and the
  `...@1.0.0` contract version identities, never renumbered by a product bump);
  and keep the review candidate identity **`0.1.0-candidate.1`** verbatim as the
  immutable artifact name it is. Schema `$id`s, `x-oaif-*` keys and `v1`/`v2`
  series names belong to the specification namespace and are out of scope for a
  product release.
- Namespace policy: `oaif_` C prefix, `oaif::` C++, `oaif/` headers; existing
  identifiers are preserved until a reviewed compatible migration — no
  automatic rename (policy decision).

## Publication

Publication occurs only after all applicable qualification, rights, independent
review and release authorization gates pass (policy decision `execution`
block). The production preflight (`python -m governance.release_readiness
--require-production`) and the draft admission matrix
(`python -m governance.draft_admission --require-production`) exit 2 while
production is blocked; the standalone verification workflow asserts these
refusals on every run.