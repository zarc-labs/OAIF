# OAIF decision records — index

This directory holds the release-facing decision records of the
repository in Markdown form with a machine-readable JSON block. It was
created on 2026-12-18 by record 001; earlier decisions live as JSON
records directly under `governance/` (for example
`governance/project-policy-decision.json`,
`governance/codename-cutover-decision-2026-12-18.json`,
`governance/branch-protection-enforcement.json`) and remain the
authoritative originals.

Conventions (enforced by `tests/test_release_claim_scoping.py`):

- File name: `YYYY-MM-DD-NNN-slug.md`, `NNN` zero-padded, monotonic.
- Machine block fields: `schema`, `date`, `status`,
  `normative_admission`, `provenance`. Status vocabulary:
  `ACCEPTED` (in force) or `SUPERSEDED` (replaced by a later record;
  the superseding record is linked in the Notes column).
- **Never** a reviewer, approver, sign-off or acceptance-date field or
  line: delegated records carry the provenance token and cite the owner
  authorisation sentence and date instead (estate standing rule).
- Recording a decision here scopes claims; it admits nothing normative.

| Record | Date | Status | Subject |
| --- | --- | --- | --- |
| [2026-12-18-001-release-claim-scoping.md](2026-12-18-001-release-claim-scoping.md) | 2026-12-18 | ACCEPTED | Scopes the 1.0.0 claim set to an engineering / conformance candidate; enumerates the eight `NOT RECORDED` admission decisions with blocking scope and clearing authority; reports the live published-surface measurement. |
| [2026-12-18-002-governance-reality-reconciliation.md](2026-12-18-002-governance-reality-reconciliation.md) | 2026-12-18 | ACCEPTED | Extends 001: re-records governance prose against read-only live measurement (CODEOWNERS 27 unresolved rules, branch protection actually applied, DCO/sign-off reality, tag census), adds actor class + required evidence + measured blocker for each of the eight gates, lists five `ADMIN_ACTION_REQUIRED` commands (none executed) and stops-and-reports the blob-pinned `admission-readiness.json` conflict. Closes nothing (`gates_closed: 0`). |
| [2026-12-18-003-release-act-authorization.md](2026-12-18-003-release-act-authorization.md) | 2026-12-18 | ACCEPTED | Records the owner's release-act authorization for the 1.0.0 engineering / conformance candidate (one annotated tag, one GitHub Release with the staged draft artifacts, one status-site publish), enumerates what it does not authorize, and re-measures the live release surface (11 archive refs, 0 version tags, 0 releases, CODEOWNERS errors now 0) instead of carrying record 002's wording forward. Performs no release (`release_performed: false`). |
| [2026-12-18-004-release-act-execution.md](2026-12-18-004-release-act-execution.md) | 2026-12-18 | ACCEPTED | Evidence, not authorization, for the three acts record 003 authorized: annotated tag `v1.0.0` (`3ddcf005`) at `234a1cda7b0d42c626701588124e78bac6c4bc66`, GitHub Release `488208468` flagged `prerelease: true` as measured at the act (the platform flag was cleared at 20:51:04Z the same evening; see record 005's dated addendum) with the seven staged draft artifacts, and status-site run `50344382323`. Records the fast-forward promotion proof, the `Required consolidated verification verdict` success at that exact revision (run `50343601355`, job `155302925986`), the unsigned/unauthenticated state, the tag immutability rule and the gates still open. Claims no admission, clearance, certification or production readiness (`does_not_claim`). |
| [2026-12-18-005-post-promotion-release-surface-evidence.md](2026-12-18-005-post-promotion-release-surface-evidence.md) | 2026-12-18 | ACCEPTED | Evidence, not authorization, re-measured after Wave 2 fast-forwarded `main` to `3f0c8b143b5e9932f11e6464c09ee2936f712ba8` (`main` == `pre-main`; compare `137acf3e...3f0c8b14` → `ahead_by 22 / behind_by 0`). Re-reads the published surface as unchanged (tag object `3ddcf005` still peeled to `234a1cda`; Release `488208468` still `prerelease: true` with 7 `uploaded` assets carrying `sha256:` digests — that flag is the measured state at the record's own instant, and its dated addendum of 2026-12-18T22:21Z records `prerelease: false` with `updated_at: 2026-12-18T20:51:04Z`), records the green runs at the new tip (verdict run `50369697624` job `155394692862`, both gating OS legs, 820 tests OK on Linux/macOS/Windows; CodeQL `50369697039`), the status-site republish `50370443737` with the live page now citing one 40-hex token only, and the reproducible 650-file staging set `50370684880` / artifact `17260600229` whose `authorization-context.json` reports `staged_revision_named_in_authorization_records: false`. Quantifies the candidate divergence (80 changed paths, 13 of them normative/interface, `609 → 650` tracked files, `git describe` = `v1.0.0-26-g3f0c8b1`), corrects the branch-protection API-shape reading (`required_pull_request` absent; `enforce_admins` and `required_signatures` both false, so the tip's own green verdict is the control), and leaves the candidate-revision question OPEN for the owner across three measured options — with re-targeting `v1.0.0` excluded and no second tag cut or authorized here. |
