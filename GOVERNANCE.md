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
- Actual enforcement depends on repository administrator settings;
  `governance/admission-readiness.json` records branch protection on `main` and
  `pre-main` as `ADMINISTRATION REQUIRED`. Do not claim enforcement until
  verified.
- A merge does not admit a normative contract or authorize a production
  release.

## Ownership

- Repository ownership: `CODEOWNERS` assigns all paths to `@NewtonRedRing`
  (organization has no teams).
- Work-track ownership: the Programme D/E tracks record per-track
  responsibility, branch and owned new paths in
  `docs/prog-d/D0*-ownership.json` and `docs/prog-e/E08-ownership.json`
  (schema `oaif.prog-d-ownership/1`), each `REVIEW_ONLY` with
  `normative_admission: false`.

## Versioning and namespaces

- Versioning: SemVer 2.0.0; target product version `1.0.0` (policy decision).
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